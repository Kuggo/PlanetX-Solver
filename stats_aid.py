import math
from board import BoardState


SectorStats = dict[int, dict[str, float]]


def calculate_stats(states: list[BoardState]) -> SectorStats:
    sectors = {
        i: {
            "planetx": 0.0,
            "dwarf": 0.0,
            "empty": 0.0,
            "asteroid": 0.0,
            "comet": 0.0,
            "cloud": 0.0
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
        "comet": 3,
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


