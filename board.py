import json
import os
import random
import time
from enum import IntEnum
from clingo import Control


class WinGuess:
    def __init__(self, sector, before, after):
        self.sector = sector
        self.before = before
        self.after = after
        self.set_sector(sector)
        return

    def set_sector(self, sector):
        self.sector = sector
        self.before_sec = sector-1 if sector > 1 else 18
        self.after_sec = sector+1 if sector < 18 else 1
        return

    def copy(self):
        return WinGuess(self.sector, self.before, self.after)

    def __eq__(self, other):
        return self.sector == other.sector and self.before == other.before and self.after == other.after

    def __hash__(self):
        return hash((self.sector, self.before, self.after))

    @staticmethod
    def from_symbol(sym):
        # symbols from clingo carry strings for planet names
        return WinGuess(sym.arguments[0].number, Planet.from_str(sym.arguments[1].string), Planet.from_str(sym.arguments[2].string))

    def to_dict(self):
        return [self.sector, int(self.before), int(self.after)]

    @staticmethod
    def from_dict(d):
        if d is None:
            return None
        # support old format where before/after might be strings
        sector, before, after = d
        before = Planet(before)
        after = Planet(after)
        return WinGuess(sector, before, after)

    def __repr__(self):
        return (f"S{str(self.before_sec).zfill(2)}:{str(self.before)}, "
                f"S{str(self.sector).zfill(2)}:planetx, "
                f"S{str(self.after_sec).zfill(2)}:{str(self.after)}")


class BoardState:
    def __init__(self, sectors, win_guess):
        self.sectors = sectors
        self.win_guess = win_guess
        return

    def __eq__(self, other):
        return self.sectors == other.sectors and self.win_guess == other.win_guess

    def __hash__(self):
        return hash((self.sectors, self.win_guess))

    @staticmethod
    def opposite_sector(sector):
        return (sector-1 + 9) % 18 + 1

    def to_dict(self):
        return {
            "sectors": [int(p) for p in self.sectors],
            "win_guess": self.win_guess.to_dict() if self.win_guess else None
        }

    def to_json(self):
        return json.dumps(self.to_dict(), sort_keys=True, indent=4)

    @staticmethod
    def from_dict(d):
        sectors = tuple(Planet(e) for e in d["sectors"])
        win_guess = WinGuess.from_dict(d.get("win_guess")) if d.get("win_guess") is not None else None
        return BoardState(sectors, win_guess)

    @staticmethod
    def from_symbols(symbols):
        sectors = [Planet.EMPTY] * 18
        win_guess = None
        for sym in symbols:
            name = sym.name
            if name == "at":
                args = sym.arguments
                sectors[args[0].number - 1] = Planet.from_str(args[1].string)
            elif name == "win_guess":
                win_guess = WinGuess.from_symbol(sym)
        return BoardState(tuple(sectors), win_guess)

    def get_sector(self, s):
        return self.sectors[s-1]

    def rotate_n_sectors_cw(self, n):
        sectors = self.sectors[n:] + self.sectors[:n]
        win_guess = self.win_guess.copy()
        win_guess.set_sector( (self.win_guess.sector - 1 + n) % 18 + 1 )
        return BoardState(sectors, win_guess)

    def __repr__(self):
        return "\n".join(f"S{str(sec_n).zfill(2)}: {str(planet)}" for sec_n, planet in self.iter_sectors())

    def iter_sectors(self):
        return enumerate(self.sectors, start=1)


class Planet(IntEnum):
    EMPTY = 0
    DWARF = 1
    CLOUD = 2
    ASTEROID = 3
    COMET = 4
    PLANETX = 5

    def appears_as(self, other):
        """Planet X is seen as empty"""
        if self == Planet.PLANETX:
            return other == Planet.EMPTY
        return self == other

    @staticmethod
    def from_str(s):
        STR_TO_PLANET = {
            "empty": Planet.EMPTY,
            "dwarf": Planet.DWARF,
            "cloud": Planet.CLOUD,
            "asteroid": Planet.ASTEROID,
            "comet": Planet.COMET,
            "planetx": Planet.PLANETX,
        }
        s = s.lower()
        if s in STR_TO_PLANET:
            return STR_TO_PLANET[s]
        raise ValueError(f"Unknown planet string: {s}")

    def __str__(self):
        return self.name.lower()


def generate_board(seed=None) -> BoardState:
    """Seed has to be between [1, 1_192_752]"""
    N_MODELS = 66264
    if seed is None:
        seed = random.randrange(1, N_MODELS*18)

    rotation = seed // N_MODELS
    model_n = seed % N_MODELS

    ctl = Control()
    ctl.configuration.solve.models = N_MODELS
    ctl.load("planetx.lp")
    ctl.add("at(1, planetx).")
    ctl.ground()

    with ctl.solve(yield_=True) as handle:
        for i, model in enumerate(handle, start=1):
            if i == model_n:
                state = BoardState.from_symbols(model.symbols(shown=True))
                state.rotate_n_sectors_cw(rotation)
                return state

    raise ValueError("No solution found")


def get_all_board_states(file_name="board_states.json"):
    if os.path.exists(file_name):
        with open(file_name) as f:
            data = json.load(f)
        # convert dicts back to BoardState objects
        models = [BoardState.from_dict(d) for d in data]
    else:
        ctl = Control()
        ctl.configuration.solve.models = 0
        ctl.load("planetx.lp")
        ctl.add("at(1, planetx).")
        ctl.ground()

        with ctl.solve(yield_=True) as handle:
            models = [
                BoardState.from_symbols(model.symbols(shown=True))
                for model in handle
            ]
        # write a single JSON array containing all board dicts
        with open(file_name, "w") as f:
            json.dump([m.to_dict() for m in models], f, sort_keys=True, indent=4)

    # expand the models for all rotations
    models = [
        model.rotate_n_sectors_cw(i)
        for model in models
        for i in range(18)
    ]
    return models



def main():
    start = time.time()
    b = generate_board()
    print(b)
    print(f"Board generated in {time.time() - start:.2f} seconds.")
    return


if __name__ == '__main__':
    main()