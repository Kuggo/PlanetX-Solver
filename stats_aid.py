import math
from board import BoardState, Planet


SectorStats = dict[int, dict[Planet, float]]


def calculate_stats(states: list[BoardState]) -> SectorStats:
    # inner dict keyed by Planet enum for efficiency and compactness
    sectors = {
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

    for state in states:
        for sec_n, planet in state.iter_sectors():
            sectors[sec_n][planet] += 1

    for n, sector in sectors.items():
        for planet, freq in list(sector.items()):
            sector[planet] = freq / len(states)

    return sectors


def best_final_guesses(states: list[BoardState]):
    win_guesses = [state.win_guess for state in states]
    d = {}
    for g in win_guesses:
        d[g] = d.get(g, 0) + 1

    for pair in list(d.keys()):
        d[pair] = round(d[pair] / len(win_guesses), ndigits=2)

    sorted_win_guesses = sorted(d.items(), key=lambda x: x[1], reverse=True)
    return sorted_win_guesses


def best_target_sectors(sectors: SectorStats, sectors_revealed):
    targets = {}
    for sec_n, sector in sectors.items():
        if sec_n in sectors_revealed:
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


def best_theory_guesses(sectors, sectors_revealed, sectors_with_theory_before, turn_cost=2):
    # suggest the best theories (expected value based on reward and turn cost)
    rewards = {
        Planet.DWARF: 2,
        Planet.ASTEROID: 2,
        Planet.COMET: 3,
        Planet.CLOUD: 4,
    }

    theories = {}
    for sec_n, sec in sectors.items():
        if sec_n in sectors_revealed:
            continue
        for planet, prob in sec.items():
            if planet not in rewards:
                continue
            reward = rewards[planet] + (0 if sec_n in sectors_with_theory_before else 1)
            cost = prob * reward - (1 - prob) * turn_cost
            theories[(sec_n, planet)] = round(cost, ndigits=2)

    sorted_theories = sorted(theories.items(), key=lambda x: x[1], reverse=True)
    return sorted_theories

