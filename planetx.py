from clingo import *
import time


class WinGuess:
    def __init__(self, sector, before, after):
        self.sector = sector
        self.before = before
        self.after = after
        self.before_sec = sector-1 if sector > 1  else 18
        self.after_sec =  sector+1 if sector < 18 else 1
        return

    def __eq__(self, other):
        return self.sector == other.sector and self.before == other.before and self.after == other.after

    def __hash__(self):
        return hash((self.sector, self.before, self.after))

    @staticmethod
    def from_symbol(sym):
        return WinGuess(sym.arguments[0].number, sym.arguments[1].string, sym.arguments[2].string)

    def __repr__(self):
        return (f"S{str(self.before_sec).zfill(2)}:{self.before}, "
                f"S{str(self.sector).zfill(2)}:planetx, "
                f"S{str(self.after_sec).zfill(2)}:{self.after}")


def possible_models(facts):
    start = time.time()
    ctl = Control()
    ctl.configuration.solve.models = 0
    ctl.load("planetx.lp")
    ctl.add(facts)
    ctl.ground()

    models = []
    with ctl.solve(yield_=True) as handle:
        for model in handle:
            models.append(model.symbols(shown=True))

    print(f"{len(models)} models found in {time.time() - start:.2f} seconds.")

    if len(models) == 0:
        return None
    return models


def calculate_stats(models):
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
    win_guesses = []
    for model in models:
        for sym in model:
            if sym.name == "at":
                sector = sectors[sym.arguments[0].number]
                sector[sym.arguments[1].string] += 1
            elif sym.name == "win_guess":
                win_guesses.append(WinGuess.from_symbol(sym))

    for n, sector in sectors.items():
        for planet, freq in sector.items():
            sector[planet] = freq / len(models)

    best_per_sector = {
        sec_n: max(sec, key=sec.get, default='')
        for sec_n, sec in sectors.items()
    }
    return sectors, win_guesses


def best_final_guesses(win_guesses):
    d = {}
    for g in win_guesses:
        if g not in d:
            d[g] = 0
        d[g] += 1

    for pair, count in d.items():
        d[pair] = round(d[pair] / len(win_guesses), ndigits=2)

    sorted_win_guesses = sorted(d.items(), key=lambda x: x[1], reverse=True)
    return sorted_win_guesses


def best_target_sector(sectors):
    # suggest the sector for the target with the most expected information gain
    return


def best_theory_guesses(sectors, turn_cost=2):
    # suggest the best theories (not chance, but expected value based on reward, 1st and with penalty cost too)
    rewards = {
        "dwarf": 2,
        "asteroid": 2,
        "commet": 3,
        "cloud": 4
    }

    theories = {}
    for sec_n, sec in sectors.items():
        for planet, prob in sec.items():
            if planet not in rewards:
                continue
            reward = rewards[planet] + 0    # TODO add the first guess bonus
            cost = prob * reward - (1 - prob) * turn_cost
            theories[(sec_n, planet)] = round(cost, ndigits=2)

    sorted_theories = sorted(theories.items(), key=lambda x: x[1], reverse=True)
    return sorted_theories, theories


def main(facts):
    ### Generating all possible board states
    models = possible_models(facts)

    ### Calculating stats
    start = time.time()
    sectors, win_guesses = calculate_stats(models)
    sorted_guesses = best_final_guesses(win_guesses)
    sorted_theories, theory_values = best_theory_guesses(sectors)
    print(f"Statistics collected in {time.time() - start:.2f} seconds.\n")

    ### Displaying

    #for sec_n in range(1, 18+1):
    #    print(sec_n, sectors[sec_n])
    import pandas as pd
    df = round(pd.DataFrame(sectors)*100, ndigits=2)
    print(df.to_string(), "\n")

    #print("Best Theory per sector:")
    #for sec_n, planet in best_per_sector.items():
    #    print(f"  {sec_n}: {planet} ({sectors[sec_n][planet]:.2f}%)")
    print("Best Theories:")
    for (sec_n, planet), cost in sorted_theories[:10]:
        print(f"  {sec_n}: {planet} -> {cost} utility ({sectors[sec_n][planet]*100:.2f}%)")
    print()

    print("Best final guesses:")
    for g, prob in sorted_guesses[:5]:
        print(f"  {g} ({100*prob:.2f}%)")
    if len(sorted_guesses) > 5: print("  ...")
    return


facts = """
target(7, dwarf).

:- not opposite(asteroid, asteroid).

sweep(6, 12, dwarf, 4).

:- opposite(planetx, dwarf).

:- not within_n(cloud, cloud, 5).

sweep(11, 17, cloud, 0).

:- not adjacent(commet, dwarf).

sweep(13, 1, asteroid, 2).

at(12, dwarf).
at(11, dwarf).
at(8, dwarf).
at(7, dwarf).

%target(15, empty).

%at(13, commet).

%:- within_n(planetx, asteroid, 2).

%:- adjacent(commet, cloud).
"""

if __name__ == '__main__':
    main(facts)