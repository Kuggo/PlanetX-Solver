import math
import time
from typing import Literal

from clingo import Control

from board import BoardState, Planet, get_all_board_states


Quantifier = Literal["forall", "exists"]
Theory = tuple[int, Planet]
SectorStats = dict[int, dict[Planet, float]]


# Playing actions and information types

class Action:
    PLANET_COUNTS = {
        Planet.EMPTY: 5,
        Planet.DWARF: 4,
        Planet.CLOUD: 2,
        Planet.ASTEROID: 4,
        Planet.COMET: 2,
        Planet.PLANETX: 1,
    }

    def __init__(self):
        return

    def encode_in_clingo(self) -> str:
        return ""

    def is_valid_state(self, state: BoardState):
        return True

    def cost(self):
        return 1


class Target(Action):
    def __init__(self, sector: int, planet: Planet):
        super().__init__()
        self.sector = sector
        self.planet = planet
        return

    def is_valid_state(self, state: BoardState):
        return state.sectors[self.sector - 1].appears_as(self.planet)

    def encode_in_clingo(self) -> str:
        return f"target({self.sector}, {self.planet})."

    def cost(self):
        return 4


class Survey(Action):
    def __init__(self, start_sector: int, end_sector: int, planet: Planet, occurrences: int):
        super().__init__()
        self.start_sector = start_sector
        self.end_sector = end_sector
        self.planet = planet
        self.occurrences = occurrences
        return

    def encode_in_clingo(self) -> str:
        return f"survey({self.start_sector}, {self.end_sector}, {self.planet}, {self.occurrences})."

    def is_valid_state(self, state: BoardState):
        # iterate from start_sector to end_sector (inclusive) over circular board
        count = 0
        i = self.start_sector
        # normalize to 1..18
        while True:
            if state.sectors[i-1].appears_as(self.planet):
                count += 1
            if i == self.end_sector:
                break
            i = (i % 18) + 1
            # small early exit if count already exceeds occurrences
            if count > self.occurrences:
                break
        return count == self.occurrences

    def cost(self):
        return 2


class TheoryReveal(Action):
    def __init__(self, sector: int, planet: Planet, correct: bool):
        super().__init__()
        self.sector = sector
        self.planet = planet
        self.correct = correct
        return

    def encode_in_clingo(self) -> str:
        if self.correct:
            return f"at({self.sector}, {self.planet})."
        else:
            return f"not at({self.sector}, {self.planet})."

    def is_valid_state(self, state: BoardState):
        return (state.sectors[self.sector - 1].appears_as(self.planet)) ^ (not self.correct)

    def cost(self):
        return 0


class TheoryPhase(Action):
    def __init__(self, own_theories: list[Theory], others_guessed_sectors: list[int]):
        super().__init__()
        self.own_theories = own_theories
        self.others_guessed_sectors = others_guessed_sectors
        return

    def cost(self):
        return 0


class GuessPlanetX(Action):
    def __init__(self, sector: int, before: Planet, after: Planet, correct=True):
        super().__init__()
        self.sector = sector
        self.before = before
        self.after = after
        self.correct = correct
        return

    def encode_in_clingo(self) -> str:
        if self.correct:
            return f":- not win_guess({self.sector}, {self.before}, {self.after})."
        else:
            return f":- win_guess({self.sector}, {self.before}, {self.after})."

    def is_valid_state(self, state: BoardState):
        return state.sectors[self.sector - 1] == Planet.PLANETX

    def cost(self):
        return 5


class Conference(Action):
    def __init__(self, info: Action):
        super().__init__()
        self.info = info
        return

    def cost(self):
        return 0


class AllInBandOf(Action):
    """A band is an unbroken group of consecutive sectors.
    When objects are said to be “in a band” of a certain size or less, it means the number of consecutive sectors
    that contains them is that number or fewer.
    For example, sectors 7, 8, 9, and 10 make up a “band of 4 sectors.”

    Let’s say you know two asteroids are in sectors 5 and 6.
    Then you research a topic that reveals, “All asteroids are in a band of 5 sectors or less.”
    This means the other two asteroids must be in one of these ranges: 2-3, 3-4, 4-7, 7-8, or 8-9."""
    def __init__(self, planet: Planet, band_size: int, negate=False):
        super().__init__()
        self.planet = planet
        self.band_size = band_size
        self.negate = negate
        return

    def encode_in_clingo(self) -> str:
        if self.negate:
            return f":- not not_all_within_n({self.planet}, {self.planet}, {self.band_size})."
        else:
            return f":- not_all_within_n({self.planet}, {self.planet}, {self.band_size})."

    def is_valid_state(self, state: BoardState):
        sectors_with_planet = [sec_n for sec_n, planet in state.iter_sectors() if planet.appears_as(self.planet)]

        for start_sec, end_sec in zip(sectors_with_planet, sectors_with_planet[1:]+[sectors_with_planet[0]]):
            band_size = (end_sec - start_sec) % 18 + 1
            if band_size <= self.band_size:
                return True
        return False


class WithinN(Action):
    """When an object is said to be “within N sectors” of another object,
    that means it could be in any of the sectors up to that number of sectors away from the other object.

    For example, there are four sectors “within 2 sectors” of sector 5: sectors 3, 4, 6, and 7.
    Let’s say you know the comets are in sectors 5 and 7.
    Then you research a topic that reveals, “The dwarf planet is within two sectors of a comet.”
    This means the dwarf planet must be in one of these sectors: 3, 4, 6, 8, or 9."""
    def __init__(self, planet1: Planet, n: int, planet2: Planet, quantifier: Quantifier="exists", negate=False):
        super().__init__()
        self.quantifier = quantifier
        self.planet1 = planet1
        self.n = n
        self.planet2 = planet2
        self.negate = negate
        return

    def encode_in_clingo(self) -> str:
        if self.quantifier == "exists":
            if self.negate:
                return f":- within_n({self.planet1}, {self.planet2}, {self.n})."
            else:
                return f":- not within_n({self.planet1}, {self.planet2}, {self.n})."
        elif self.quantifier == "forall":
            if self.negate:
                return f"\n:- not not_all_within_n({self.planet1}, {self.planet2}, {self.n})."
            else:
                return f"\n:- not_all_within_n({self.planet1}, {self.planet2}, {self.n})."
        assert False

    def is_valid_state(self, state: BoardState):
        if self.quantifier == "exists":
            for sec_n, planet in state.iter_sectors():
                if planet == self.planet1:
                    for i in range(1, self.n+1):
                        next_sec = (sec_n - 1 + i) % 18 + 1
                        prev_sec = (sec_n - 1 - i) % 18 + 1
                        if state.sectors[next_sec-1] == self.planet2 or state.sectors[prev_sec-1] == self.planet2:
                            return not self.negate
            return self.negate

        if self.quantifier == "forall":
            for sec_n, planet in state.iter_sectors():
                if planet == self.planet1:
                    for i in range(1, self.n + 1):
                        next_sec = (sec_n - 1 + i) % 18 + 1
                        prev_sec = (sec_n - 1 - i) % 18 + 1
                        if state.sectors[next_sec - 1] == self.planet2 or state.sectors[prev_sec - 1] == self.planet2:
                            break
                    else:
                        return self.negate
            return not self.negate
        assert False


class Opposite(Action):
    """Each sector has one sector that is “directly opposite” it,
    the one sector halfway around the board or 180° away from it.
    For example, in Standard Mode, sector 4 is “directly opposite” sector 10.

    In Standard Mode, let’s say you know the comets are in sectors 3 and 5.
    Then a conference reveals, “Planet X is not directly opposite a comet.”
    This means Planet X is not in sectors 9 or 11."""
    def __init__(self, planet1: Planet, planet2: Planet, quantifier: Quantifier = "exists", negate=False):
        super().__init__()
        self.quantifier = quantifier
        self.planet1 = planet1
        self.planet2 = planet2
        self.negate = negate
        return

    def encode_in_clingo(self) -> str:
        if self.quantifier == "exists":
            if self.negate:
                return f":- opposite({self.planet1}, {self.planet2})."
            else:
                return f":- not opposite({self.planet1}, {self.planet2})."  # kill all models where they are not opposite
        elif self.quantifier == "forall":
            s = f"not_all_opposite({self.planet1}, {self.planet2}) :- opposite({self.planet1}, P), P != {self.planet2}."
            if self.negate:
                return s + f"\n:- not not_all_opposite({self.planet1}, {self.planet2})."
            else:
                return s + f"\n:- not_all_opposite({self.planet1}, {self.planet2})."
        assert False

    def is_valid_state(self, state: BoardState):
        if self.quantifier == "exists":
            for sec_n, planet in state.iter_sectors():
                if planet == self.planet1:
                    opposite_sec = BoardState.opposite_sector(sec_n)
                    opposite_planet = state.sectors[opposite_sec-1]
                    if opposite_planet == self.planet2:
                        return True
            return False
        elif self.quantifier == "forall":
            for sec_n, planet in state.iter_sectors():
                if planet == self.planet1:
                    opposite_sec = BoardState.opposite_sector(sec_n)
                    opposite_planet = state.sectors[opposite_sec-1]
                    if opposite_planet != self.planet2:
                        return False
            return True
        assert False


class InConsecutiveSectors(Action):
    """When a number of objects of one type are said to be in “consecutive sectors,”
    that means they are in an unbroken group of sectors without any other objects between them.

    You know there are asteroids in sectors 9 and 12.
    Then you research a topic that reveals, “All asteroids are in consecutive sectors.”
    This means the other asteroids must be in sectors 10 and 11."""
    def __init__(self, planet: Planet, n=None, negate=False):
        super().__init__()
        self.planet = planet
        self.negate = negate
        self.n = self.PLANET_COUNTS[planet] if n is None else n
        return

    def encode_in_clingo(self) -> str:
        if self.negate:
            return f":- consecutive({self.planet}, {self.n}, _)."
        else:
            return f":- not consecutive({self.planet}, {self.n}, _)."

    def is_valid_state(self, state: BoardState):
        # Build a binary array indicating where the planet appears (actual placement)
        arr = [1 if planet == self.planet else 0 for _, planet in state.iter_sectors()]
        total = sum(arr)
        expected = self.PLANET_COUNTS[self.planet]

        # If the total number of this planet on the board doesn't match expectation,
        # the state cannot satisfy the "all in consecutive sectors" claim.
        if total != expected:
            return self.negate

        # Count groups of consecutive 1s in the circular array.
        groups = 0
        i = 0
        visited = 0
        while visited < 18:
            if arr[i] == 1:
                # start of a group
                groups += 1
                # advance through group
                while arr[i] == 1 and visited < 18:
                    i = (i + 1) % 18
                    visited += 1
            else:
                i = (i + 1) % 18
                visited += 1

        # All are consecutive if there's exactly one group of 1s.
        result = (groups == 1)
        return (not result) if self.negate else result


class AdjacentTo(Action):
    """When an object is said to be “adjacent to” another object,
    that means it is located one sector to the left or to the right of the sector containing the other object.
    For example, there are two sectors “adjacent to” sector 8: sectors 7 and 9.

    Let’s say you know the dwarf planet is in sector 8.
    Then you research a topic that reveals, “At least one gas cloud is adjacent to the dwarf planet.”
    This means one of the gas clouds must be in either sector 7 or sector 9."""
    def __init__(self, planet1: Planet, planet2: Planet, quantifier: Quantifier = "exists", negate=False):
        super().__init__()
        self.quantifier = quantifier
        self.planet1 = planet1
        self.planet2 = planet2
        self.negate = negate
        return

    def encode_in_clingo(self) -> str:
        if self.quantifier == "exists":
            if self.negate:
                return f":- adjacent({self.planet1}, {self.planet2})."
            else:
                return f":- not adjacent({self.planet1}, {self.planet2})."
        elif self.quantifier == "forall":
            s = (f"not_all_adjacent({self.planet1}, {self.planet2}) :- "
                 f"at(S1, {self.planet1}), at(S2, O2), at(S3, O3), O2 != {self.planet2}, O3 != {self.planet2}, "
                 f"adjacent_sector(S1, S2), adjacent_sector(S1, S3), S2 != S3.")
            if self.negate:
                return s + f"\n:- not not_all_adjacent({self.planet1}, {self.planet2})."
            else:
                return s + f"\n:- not_all_adjacent({self.planet1}, {self.planet2})."
        assert False


    def is_valid_state(self, state: BoardState):
        if self.quantifier == "exists":
            for sec_n, planet in state.iter_sectors():
                if planet == self.planet1:
                    next_sec = (sec_n - 1 + 1) % 18 + 1
                    prev_sec = (sec_n - 1 - 1) % 18 + 1
                    if state.sectors[next_sec-1] == self.planet2 or state.sectors[prev_sec-1] == self.planet2:
                        return True
            return False
        elif self.quantifier == "forall":
            for sec_n, planet in state.iter_sectors():
                if planet == self.planet1:
                    next_sec = (sec_n - 1 + 1) % 18 + 1
                    prev_sec = (sec_n - 1 - 1) % 18 + 1
                    if state.sectors[next_sec-1] != self.planet2 and state.sectors[prev_sec-1] != self.planet2:
                        return False
            return True
        assert False



# class that monitors and provides insight into the current game state.

class GameState:
    def __init__(self, actions: list[Action], print_time=False):
        self.boards = get_all_board_states()
        self.information: list[Action] = []
        self.dont_guess_sectors = []
        self.sectors_no_1st_bonus = set()
        self.sectors: SectorStats = {}
        self.player_sector = 1
        self.available_theory_tokens = {}
        self.targets_available = 2

        self.process_information(actions)
        #self.update_possible_board_states()
        self.compute_all_boards(print_time)
        return

    def process_information(self, actions: list[Action]):
        self.available_theory_tokens = {
            Planet.DWARF: 4,
            Planet.ASTEROID: 4,
            Planet.COMET: 2,
            Planet.CLOUD: 2,
        }

        own_theories = set()
        for action in actions:
            self.player_sector += action.cost()
            if isinstance(action, TheoryReveal):
                if action.correct:
                    self.dont_guess_sectors.append(action.sector)
                elif (action.sector, action.planet) in own_theories:    # wrong theories advance player pawn
                    self.player_sector += 1
            elif isinstance(action, TheoryPhase):
                guessed_sectors = [sector for sector, p in action.own_theories]
                own_theories.update(action.own_theories)
                for sector, planet in action.own_theories:
                    self.available_theory_tokens[planet] -= 1

                self.dont_guess_sectors.extend(guessed_sectors)
                self.sectors_no_1st_bonus.update(
                    sector for sector in action.others_guessed_sectors
                    if sector not in guessed_sectors
                )
                continue
            elif isinstance(action, Target):
                self.targets_available -= 1
            elif isinstance(action, Conference):
                action = action.info
            self.information.append(action)
        self.player_sector = (self.player_sector - 1) % 18 + 1
        return

    def new_information(self, info: Action):
        self.information.append(info)
        #self.update_possible_board_states(info)
        self.compute_all_boards()
        return

    def compute_all_boards(self, print_time=False):
        start = time.time()
        ctl = Control()
        ctl.configuration.solve.models = 0
        ctl.load("planetx.lp")
        facts = "\n".join( info.encode_in_clingo() for info in self.information )
        #print(facts)
        ctl.add(facts)
        ctl.ground()

        with ctl.solve(yield_=True) as handle:
            self.boards = [
                BoardState.from_symbols(model.symbols(shown=True))
                for model in handle
            ]

        if print_time:
            print(f"{len(self.boards)} possible board configurations found in {time.time() - start:.2f} seconds.")
        if len(self.boards) == 0:
            raise ValueError("No possible board configurations found. Check the information provided for contradictions.")
        return self.boards

    def update_possible_board_states(self, new_info: Action = None):
        # TODO the pure version of python does not produce the same results as clingo...
        if new_info is None:
            self.boards = [
                board for board in self.boards
                if all(info.is_valid_state(board) for info in self.information)
            ]
        else:
            self.boards = [
                board for board in self.boards
                if new_info.is_valid_state(board)
            ]

        return self.boards

    def calculate_stats(self) -> SectorStats:
        # inner dict keyed by Planet enum for efficiency and compactness
        self.sectors = {
            i: {
                Planet.PLANETX: 0.0,
                Planet.DWARF: 0.0,
                Planet.EMPTY: 0.0,
                Planet.ASTEROID: 0.0,
                Planet.COMET: 0.0,
                Planet.CLOUD: 0.0,
            }
            for i in range(1, 18 + 1)
        }

        for state in self.boards:
            for sec_n, planet in state.iter_sectors():
                self.sectors[sec_n][planet] += 1

        for n, sector in self.sectors.items():
            for planet, freq in list(sector.items()):
                sector[planet] = freq / len(self.boards)

        return self.sectors

    def best_final_guesses(self):
        win_guesses = [state.win_guess for state in self.boards]
        d = {}
        for g in win_guesses:
            d[g] = d.get(g, 0) + 1

        for pair in list(d.keys()):
            d[pair] = d[pair] / len(win_guesses)

        sorted_win_guesses = sorted(d.items(), key=lambda x: x[1], reverse=True)
        return sorted_win_guesses

    def best_target_sectors(self):
        if self.targets_available == 0:
            return []
        targets = {}
        for sec_n, sector in self.sectors.items():
            if sec_n in self.dont_guess_sectors:
                continue

            freqs = sector.copy()
            # treat planetx as empty for targeting
            freqs[Planet.EMPTY] = freqs.get(Planet.EMPTY, 0) + freqs.get(Planet.PLANETX, 0)
            if Planet.PLANETX in freqs:
                del freqs[Planet.PLANETX]

            entropy = -sum(
                freq * math.log2(freq)
                for planet, freq in freqs.items() if freq > 0
            )
            targets[sec_n] = entropy

        sorted_targets = sorted(targets.items(), key=lambda x: x[1], reverse=True)
        return sorted_targets

    def best_survey_sectors(self):
        # TODO maybe consider smaller surveys with higher cost but with higher entropy
        best_surveys = {}
        for planet in [Planet.DWARF, Planet.ASTEROID, Planet.CLOUD, Planet.EMPTY]:
            for s in range(0, 3):
                start = (self.player_sector-1 + s) % 18 + 1
                for e in range(start+7-1, self.player_sector+9):
                    end = (e-1) % 18 + 1
                    best_surveys[(start, end, planet)] = self._survey_entropy(start, end, planet)

        comet_spots = [2,3,5,7,11,13,17]
        for s in range(0, 3):
            start = (self.player_sector-1 + s) % 18 + 1
            if start not in comet_spots:
                continue
            for e in range(start + 7 - 1, self.player_sector+9):
                end = (e-1) % 18 + 1
                if end not in comet_spots:
                    continue
                best_surveys[(start, end, planet)] = self._survey_entropy(start, end, planet)

        return sorted(best_surveys.items(), key=lambda x: x[1], reverse=True)

    def _survey_entropy(self, start, end, planet):
        counts = {}
        for state in self.boards:
            count = 0
            for i in range(start - 1, end):
                sec_n = i % 18
                if state.sectors[sec_n].appears_as(planet):
                    count += 1
            counts[count] = counts.get(count, 0) + 1

        total = sum(counts.values())
        probs = {count: freq / total for count, freq in counts.items()}

        # calculate the entropy of this distribution
        entropy = -sum(p * math.log2(p) for p in probs.values() if p > 0)
        return entropy

    def best_theory_guesses(self, turn_cost=2):
        # suggest the best theories (expected value based on reward and turn cost)
        rewards = {
            Planet.DWARF: 2,
            Planet.ASTEROID: 2,
            Planet.COMET: 3,
            Planet.CLOUD: 4,
        }

        theories = {}
        for sec_n, sec in self.sectors.items():
            if sec_n in self.dont_guess_sectors:
                continue
            for planet, prob in sec.items():
                if planet not in rewards or self.available_theory_tokens[planet] == 0:
                    continue
                reward = rewards[planet] + (0 if sec_n in self.sectors_no_1st_bonus else 1)
                cost = prob * reward - (1 - prob) * turn_cost
                theories[(sec_n, planet)] = cost

        sorted_theories = sorted(theories.items(), key=lambda x: x[1], reverse=True)
        return sorted_theories



def validate_models(models: list[BoardState]):
    out = []
    for m in models:
        ctl = Control()
        ctl.configuration.solve.models = 1
        ctl.load("planetx.lp")
        s = "\n".join(f"at({s}, {planet})." for s, planet in m.iter_sectors())
        ctl.add(s)
        ctl.ground()

        if ctl.solve().satisfiable:
            out.append(m)
    return out


def possible_models_from_str(facts: str) -> list[BoardState] | None:
    start = time.time()
    ctl = Control()
    ctl.configuration.solve.models = 0
    ctl.load("planetx.lp")
    ctl.add(facts)
    ctl.ground()

    with ctl.solve(yield_=True) as handle:
        models = [
            BoardState.from_symbols(model.symbols(shown=True))
            for model in handle
        ]

    print(f"{len(models)} models found in {time.time() - start:.2f} seconds.")

    if len(models) == 0:
        return None
    return models


def test():
    start = time.time()
    game = GameState([
        Target(1, Planet.EMPTY),
        Target(2, Planet.EMPTY),
        Target(3, Planet.EMPTY),
        Target(4, Planet.EMPTY),
        Target(5, Planet.COMET),

        Target(7, Planet.COMET),
        InConsecutiveSectors(Planet.ASTEROID),
    ])
    #game.new_information( InConsecutiveSectors(Planet.ASTEROID) )

    correct = set(possible_models_from_str("""
        :- not consecutive(asteroid).

    target(7, comet).

    target(1, empty).
    target(2, empty).
    target(3, empty).
    target(4, empty).
    target(5, comet)."""))

    print(len(game.boards), len(correct)) # should be 63328 (not 23269)

    print(f"Done in {time.time() - start:.2f} seconds.")
    return


# pretty printing

def pretty_print_stats(game: GameState, top_n=10):
    start = time.time()
    sectors = game.calculate_stats()
    sorted_guesses = game.best_final_guesses()
    sorted_theories = game.best_theory_guesses()
    best_targets = game.best_target_sectors()
    best_surveys = game.best_survey_sectors()

    print(f"Statistics collected in {time.time() - start:.2f}s")
    #print(f"Possible board configurations: {len(game.boards)}\n")

    print(f"Player is in sector {game.player_sector}\n")

    print("Top theory suggestions:")
    for (sec_n, planet), utility in sorted_theories[:top_n]:
        print(f"  S{sec_n:02d}: {planet} -> {utility:.3f} (prob {sectors[sec_n][planet]*100:.2f}%)")
        if utility <= 0:
            if len(sorted_theories) <= top_n: print("  ...")
            break
    if len(sorted_theories) > top_n:
        print("  ...")
    print()

    print("Top target sectors:")
    for sec_n, entropy in best_targets[:top_n]:
        print(f"  S{sec_n:02d}: {entropy:.3f} bits (cost=4)")
    print()

    print("Top survey suggestions:")
    for (start, end, planet), entropy in best_surveys[:top_n]:
        print(f"  S{start:02d}-S{end:02d}: {planet} -> {entropy:.3f} bits (cost=2)")
    print()

    print("Best final guesses:")
    for (g, prob) in sorted_guesses[:top_n]:
        print(f"  {g} ({prob*100:.2f}%)")
    if len(sorted_guesses) > top_n:
        print("  ...")

    return


def main():
    start = time.time()
    actions = [
        Target(1, Planet.EMPTY),
        Target(2, Planet.EMPTY),
        Target(3, Planet.EMPTY),
        Target(4, Planet.EMPTY),
        Target(5, Planet.COMET),
        Target(7, Planet.COMET),
        InConsecutiveSectors(Planet.ASTEROID),
    ]

    game = GameState(actions)
    pretty_print_stats(game, top_n=10)

    print(f"\nDone in {time.time() - start:.2f}s")
    return

if __name__ == '__main__':
    test()
