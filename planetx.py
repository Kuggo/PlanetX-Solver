import math

from clingo import Control
import time

from board_generator import WinGuess, BoardState

SectorStats = dict[int, dict[str, float]]


def possible_models(facts) -> list[BoardState] | None:
    start = time.time()
    ctl = Control()
    ctl.configuration.solve.models = 0
    ctl.load("planetx.lp")
    ctl.add(facts)
    ctl.ground()

    with ctl.solve(yield_=True) as handle:
        models = [
            BoardState(model.symbols(shown=True))
            for model in handle
        ]

    print(f"{len(models)} models found in {time.time() - start:.2f} seconds.")

    if len(models) == 0:
        return None
    return models


def calculate_stats(states: list[BoardState]) -> SectorStats:
    sectors = {
        i: {
            "planetx": 0,
            "dwarf": 0,
            "empty": 0,
            "asteroid": 0,
            "commet": 0,
            "cloud": 0
        }
        for i in range(1, 18 + 1)
    }

    for state in states:
        for sec_n, planet in state.iter_sectors():
            sectors[sec_n][planet] += 1

    for n, sector in sectors.items():
        for planet, freq in sector.items():
            sector[planet] = freq / len(states)

    best_per_sector = {
        sec_n: max(sec, key=sec.get, default='')
        for sec_n, sec in sectors.items()
    }
    return sectors


def best_final_guesses(states: list[BoardState]):
    win_guesses = [
        state.win_guess
        for state in states
    ]
    d = {}
    for g in win_guesses:
        if g not in d:
            d[g] = 0
        d[g] += 1

    for pair, count in d.items():
        d[pair] = round(d[pair] / len(win_guesses), ndigits=2)

    sorted_win_guesses = sorted(d.items(), key=lambda x: x[1], reverse=True)
    return sorted_win_guesses


def best_target_sectors(sectors: SectorStats, sectors_revealed):
    targets = {}
    for sec_n, sector in sectors.items():
        if sec_n in sectors_revealed:
            continue

        freqs = sector.copy()
        freqs["empty"] += freqs["planetx"]
        del freqs["planetx"]

        entropy = -sum(
            freq * math.log2(freq)
            for planet, freq in freqs.items() if freq > 0
        )
        targets[sec_n] = entropy

    sorted_targets = sorted(targets.items(), key=lambda x: x[1], reverse=True)
    return sorted_targets


def best_theory_guesses(sectors, sectors_revealed, sectors_with_theory_before, turn_cost=2):
    # suggest the best theories (not chance, but expected value based on reward, 1st and with penalty cost too)
    rewards = {
        "dwarf": 2,
        "asteroid": 2,
        "commet": 3,
        "cloud": 4
    }

    theories = {}
    for sec_n, sec in sectors.items():
        if sec_n in sectors_revealed:
            continue
        for planet, prob in sec.items():
            if planet not in rewards:
                continue
            reward = rewards[planet] + (0 if sec_n in sectors_with_theory_before else 1 )
            cost = prob * reward - (1 - prob) * turn_cost
            theories[(sec_n, planet)] = round(cost, ndigits=2)

    sorted_theories = sorted(theories.items(), key=lambda x: x[1], reverse=True)
    return sorted_theories


def main(facts, sectors_revealed, sectors_with_theory_before):
    ### Generating all possible board states
    states = possible_models(facts)
    if states is None:
        return

    ### Calculating stats
    start = time.time()
    sectors = calculate_stats(states)
    sorted_guesses = best_final_guesses(states)
    sorted_theories = best_theory_guesses(sectors, sectors_revealed, sectors_with_theory_before)
    best_targets = best_target_sectors(sectors, sectors_revealed)
    print(f"Statistics collected in {time.time() - start:.2f} seconds.\n")

    ### Displaying

    import pandas as pd
    df = round(pd.DataFrame(sectors)*100, ndigits=2)
    print(df.to_string(), "\n")

    TOP_N = 10

    print("Best Theories:")
    for (sec_n, planet), entropy in sorted_theories[:TOP_N]:
        print(f"  Sector {str(sec_n).zfill(2)}: {planet} -> {entropy} utility ({sectors[sec_n][planet] * 100:.2f}%)")
        if entropy <= 0:
            if len(sorted_theories) <= TOP_N: print("  ...")
            break
    if len(sorted_theories) > TOP_N: print("  ...")
    print()

    print("Best Target Sectors:")
    for sec_n, entropy in best_targets[:TOP_N]:
        print(f"  Sector {str(sec_n).zfill(2)}: {entropy:.2f} bits")
    if len(sorted_guesses) > TOP_N: print("  ...")
    print()

    print("Best final guesses:")
    for g, prob in sorted_guesses[:TOP_N]:
        print(f"  {g} ({100*prob:.2f}%)")
    if len(sorted_guesses) > TOP_N: print("  ...")
    return


sectors_revealed = []
sectors_with_theory_before = []

# HOW TO ENCODE IN CLINGO
# These two can be facts: sweep(S1, S2, PLANET, NUMBER) target(SECTOR, PLANET)
#
# The rest needs to be encoded in constraints:
# - :-      predicate(<args>) -> for all <args>: predicate(<args>) = false
# - :- not  predicate(<args>) -> for all <args>: predicate(<args>) = true

facts = """
% all asteroids are in consecutive sectors
:- not asteroids_together.

target(7, commet).

:- opposite(cloud, commet).

:- within_n(asteroid, dwarf, 4).

:- not adjacent(commet, dwarf).

%sweep(1, 7, dwarf, 3).

%target(8, dwarf).

%:- within_n(cloud, cloud, 5).

%:- within_n(planetx, asteroid, 2).

%within(planetx, cloud, 2).

%:- not within_n(cloud, asteroid, 3).

"""

if __name__ == '__main__':
    main(facts, sectors_revealed, sectors_with_theory_before)