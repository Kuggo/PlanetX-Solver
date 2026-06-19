"""
Simple runner for PlanetX analysis. Edit the `actions` list below to try different information
and re-run.
"""
import time
from planetx import (GameState, pretty_print_stats, Target, Survey, TheoryReveal, TheoryPhase, AllInBandOf, WithinN,
                     Opposite, InConsecutiveSectors, AdjacentTo)
from board import Planet



# Edit this list to provide new information and re-run.
actions = [
    Target(3, Planet.CLOUD),
    InConsecutiveSectors(Planet.ASTEROID),
]



if __name__ == '__main__':
    game = GameState(actions, print_time=True)
    pretty_print_stats(game, top_n=8)

