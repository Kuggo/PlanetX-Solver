import random
import time

from clingo import Control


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


class BoardState:
    def __init__(self, symbols):
        self.sectors = [""] * 19
        for sym in symbols:
            if sym.name == "at":
                self.sectors[sym.arguments[0].number] = sym.arguments[1].string
            elif sym.name == "win_guess":
                self.win_guess = WinGuess.from_symbol(sym)
        return

    def rotate_n_sectors_cw(self, n):
        print(self.sectors)
        sectors = self.sectors
        self.sectors = [""] + [sectors[(i % 18) + 1] for i in range(n, n+18)]
        print(self.sectors)
        return

    def __repr__(self):
        return "\n".join(f"S{str(sec_n).zfill(2)}: {planet}" for sec_n, planet in self.iter_sectors())

    def iter_sectors(self):
        return enumerate(self.sectors[1:], start=1)


def generate_board(seed=None) -> BoardState:
    """Seed has to be between [1, 1_192_752]"""
    N_MODELS = 66264
    if seed is None:
        seed = random.randrange(1, N_MODELS*18)

    rotation = seed // N_MODELS
    model_n = seed % N_MODELS
    print()

    ctl = Control()
    ctl.configuration.solve.models = N_MODELS
    ctl.load("planetx.lp")
    ctl.add("at(1, planetx).")
    ctl.ground()

    with ctl.solve(yield_=True) as handle:
        for i, model in enumerate(handle, start=1):
            if i == model_n:
                state = BoardState(model.symbols(shown=True))
                state.rotate_n_sectors_cw(rotation)
                return state

    raise ValueError("No solution found")


if __name__ == '__main__':
    start = time.time()
    b = generate_board()
    print(b)
    print(f"Board generated in {time.time() - start:.2f} seconds.")
