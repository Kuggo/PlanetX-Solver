
# PlanetX helper

Small toolkit to enumerate and analyze legal PlanetX board states using Clingo and Python.

## Quick start

1. Install requirements: clingo and Python packages (pandas if you want the pretty table).
2. Edit run_game.py -> actions to reflect the information you have.
3. Run: `python3 run_game.py`

## Notes

During the early game, without much information the solver might be very slow (around a minute).
To have insight into the game in acceptable time, only run after one or two actions (e.g. research, with target/survey), 
which should be around the time for the first theory phase. 

## The search for Planet X

Learn more about the deduction based game "The Search for Planet X", and its rules [here](https://www.ggnf.de/spielanleitungen/planetx/planetx.pdf).
