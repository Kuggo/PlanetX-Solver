"""
Simple runner for PlanetX analysis. Edit the `actions` list below to try different information
and re-run.
"""
from planetx import (GameState, pretty_print_stats, Target, Survey, TheoryReveal, TheoryPhase, AllInBandOf, WithinN,
                     Opposite, InConsecutiveSectors, AdjacentTo, GuessPlanetX, Conference)
from board import Planet

asteroid = Planet.ASTEROID
gas_cloud = Planet.CLOUD
comet = Planet.COMET
dwarf_planet = Planet.DWARF
planetx = Planet.PLANETX
empty_sector = Planet.EMPTY


# After turn 7,16 planetx conference
# Edit this list to provide new information and re-run.
actions = [
    AllInBandOf(comet, 7),
    Survey(1, 9, dwarf_planet, 4),

    TheoryPhase([
        (4, dwarf_planet),
        (6, dwarf_planet)
    ], []),

    Opposite(gas_cloud, dwarf_planet, quantifier="exists", negate=True),
    Survey(3, 11, empty_sector, 2),

    TheoryPhase([
        (8, dwarf_planet),
        (3, dwarf_planet)
    ], []),

    WithinN(comet, 4, gas_cloud, quantifier="forall"),

    Conference(AdjacentTo(planetx, gas_cloud, quantifier="exists", negate=True)),

    Survey(8, 14, asteroid, 2),

    TheoryPhase([
        (16, asteroid),
        (10, asteroid)
    ], []),
    TheoryReveal(4, dwarf_planet, correct=True),
    TheoryReveal(6, dwarf_planet, correct=True),

    Opposite(asteroid, dwarf_planet, quantifier="exists"),
    Survey(11, 17, asteroid, 1),

    TheoryPhase([
        (18, asteroid),
        (14, gas_cloud)
    ], []),
    TheoryReveal(8, dwarf_planet, correct=False),
    TheoryReveal(3, dwarf_planet, correct=False),

    AdjacentTo(dwarf_planet, comet, quantifier="exists"),
    Target(1, dwarf_planet),

    TheoryPhase([
        (7, gas_cloud),
        (5, comet)
    ], []),
    TheoryReveal(16, asteroid, correct=False),
    TheoryReveal(10, asteroid, correct=True),

    Conference(WithinN(planetx, 4, dwarf_planet, quantifier="exists", negate=True)),

    Opposite(gas_cloud, asteroid, quantifier="exists", negate=True),


]
# W5C4


if __name__ == '__main__':
    game = GameState(actions, print_time=True)
    pretty_print_stats(game, top_n=5)

