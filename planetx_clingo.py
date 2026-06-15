from clingo import Control
import time

from board import Planet
from stats_aid import BoardState, calculate_stats, best_final_guesses, best_target_sectors, best_theory_guesses


def possible_models(facts) -> list[BoardState] | None:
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


def main(top_n = 10):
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

target(7, comet).

:- opposite(cloud, comet).

:- within_n(asteroid, dwarf, 4).

:- not adjacent(comet, dwarf).

%sweep(1, 7, dwarf, 3).

%target(8, dwarf).

%:- within_n(cloud, cloud, 5).

%:- within_n(planetx, asteroid, 2).

%within(planetx, cloud, 2).

%:- not within_n(cloud, asteroid, 3).

"""

if __name__ == '__main__':
    main()