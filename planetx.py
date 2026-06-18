import time
from typing import Literal

from clingo import Control

from board import BoardState, Planet, get_all_board_states
from stats_aid import calculate_stats, best_final_guesses, best_theory_guesses, best_target_sectors

Quantifier = Literal["forall", "exists"]
Theory = tuple[int, Planet]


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


class Target(Action):
    def __init__(self, sector: int, planet: Planet):
        super().__init__()
        self.sector = sector
        self.planet = planet
        return

    def encode_in_clingo(self) -> str:
        return f"target({self.sector}, {self.planet})."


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


class TheoryPhase(Action):
    def __init__(self, own_theories: list[Theory], others_guessed_sectors: list[int]):
        super().__init__()
        self.own_theories = own_theories
        self.others_guessed_sectors = others_guessed_sectors
        return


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
            return f":- not not_in_band_of({self.planet}, {self.band_size})."
        else:
            return f":- not_in_band_of({self.planet}, {self.band_size})."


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
                return f":- within_n({self.planet1}, {self.n}, {self.planet2})."
            else:
                return f":- not within_n({self.planet1}, {self.n}, {self.planet2})."
        elif self.quantifier == "forall":
            s = (f"not_all_within_n({self.planet1}, {self.n}, {self.planet2}) :- "
                 f"within_n({self.planet1}, S, {self.planet2}), S > {self.n}.")
            if self.negate:
                return s + f"\n:- not not_all_within_n({self.planet1}, {self.n}, {self.planet2})."
            else:
                return s + f"\n:- not_all_within_n({self.planet1}, {self.n}, {self.planet2})."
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


class InConsecutiveSectors(Action):
    """When a number of objects of one type are said to be in “consecutive sectors,”
    that means they are in an unbroken group of sectors without any other objects between them.

    You know there are asteroids in sectors 9 and 12.
    Then you research a topic that reveals, “All asteroids are in consecutive sectors.”
    This means the other asteroids must be in sectors 10 and 11."""
    def __init__(self, planet: Planet, negate=False):
        super().__init__()
        self.planet = planet
        self.negate = negate
        return

    def encode_in_clingo(self) -> str:
        if self.negate:
            return f":- consecutive({self.planet})."
        else:
            return f":- not consecutive({self.planet})."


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


class GameState:
    def __init__(self, actions: list[Action]):
        self.boards = get_all_board_states()
        self.information: list[Action] = []
        self.dont_guess_sectors = []
        self.sectors_no_1st_bonus = []

        self.process_information(actions)
        self.update_possible_board_states()
        return

    def process_information(self, actions: list[Action]):
        # register which theories are still valid to guess, etc (from the list of information)
        for action in actions:
            if isinstance(action, TheoryReveal):
                if action.correct:
                    self.dont_guess_sectors.append(action.sector)
            elif isinstance(action, TheoryPhase):
                guessed_sectors = [sector for sector, p in action.own_theories]
                self.dont_guess_sectors.extend(guessed_sectors)
                self.sectors_no_1st_bonus.extend(
                    sector for sector in action.others_guessed_sectors
                    if sector not in guessed_sectors
                )
                continue
            self.information.append(action)
        return

    def new_information(self, info: Action):
        self.information.append(info)
        self.update_possible_board_states(info)
        return

    def compute_all_boards(self):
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

        #print(f"{len(self.boards)} models found in {time.time() - start:.2f} seconds.")
        return self.boards

    def update_possible_board_states(self, new_info: Action = None):
        return self.compute_all_boards()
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

    from planetx_clingo import possible_models_from_str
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


def main(top_n = 10):
    game = GameState(actions)
    ### Generating all possible board states
    states = game.boards
    if states is None:
        return

    ### Calculating stats
    start = time.time()
    sectors = calculate_stats(states)
    sorted_guesses = best_final_guesses(states)
    sorted_theories = best_theory_guesses(sectors, game.dont_guess_sectors, game.sectors_no_1st_bonus)
    best_targets = best_target_sectors(sectors, game.dont_guess_sectors)
    print(f"Statistics collected in {time.time() - start:.2f} seconds.\n")

    ### Displaying

    import pandas as pd
    df = round(pd.DataFrame(sectors)*100, ndigits=2)
    df = df.rename(index={ p: str(p) for p in Planet })
    print(df.to_string(), "\n")

    print("Best Theories:")
    for (sec_n, planet), entropy in sorted_theories[:top_n]:
        print(f"  Sector {str(sec_n).zfill(2)}: {planet} -> {entropy} utility ({sectors[sec_n][planet] * 100:.2f}%)")
        if entropy <= 0:
            if len(sorted_theories) <= top_n: print("  ...")
            break
    if len(sorted_theories) > top_n: print("  ...")
    print()

    print("Best Target Sectors:")
    for sec_n, entropy in best_targets[:top_n]:
        print(f"  Sector {str(sec_n).zfill(2)}: {entropy:.2f} bits")
    if len(sorted_guesses) > top_n: print("  ...")
    print()

    print("Best final guesses:")
    for g, prob in sorted_guesses[:top_n]:
        print(f"  {g} ({100*prob:.2f}%)")
    if len(sorted_guesses) > top_n: print("  ...")
    return


actions = [
    Target(1, Planet.EMPTY),
    Target(2, Planet.EMPTY),
    Target(3, Planet.EMPTY),
    Target(4, Planet.EMPTY),
    Target(5, Planet.COMET),

    Target(7, Planet.COMET),
    InConsecutiveSectors(Planet.ASTEROID),
]

if __name__ == '__main__':
    main()
