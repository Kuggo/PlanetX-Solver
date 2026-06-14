import random
import time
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
        return WinGuess(sym.arguments[0].number, sym.arguments[1].string, sym.arguments[2].string)

    def __repr__(self):
        return (f"S{str(self.before_sec).zfill(2)}:{self.before}, "
                f"S{str(self.sector).zfill(2)}:planetx, "
                f"S{str(self.after_sec).zfill(2)}:{self.after}")


class BoardState:
    def __init__(self, sectors, win_guess):
        self.sectors = sectors
        self.win_guess = win_guess
        return

    @staticmethod
    def from_symbols(symbols):
        sectors = [""] * 18
        win_guess = None
        for sym in symbols:
            name = sym.name
            if name == "at":
                args = sym.arguments
                sectors[args[0].number - 1] = args[1].string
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
        return "\n".join(f"S{str(sec_n).zfill(2)}: {planet}" for sec_n, planet in self.iter_sectors())

    def iter_sectors(self):
        return enumerate(self.sectors, start=1)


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


def filter_boards(boards, condition):
    return [board for board in boards if condition(board)]


def get_all_board_states():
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

    start = time.time()
    b = get_all_board_states()
    # start = time.time()
    # b = filter_boards(b, lambda board: board.sectors[0]=="cloud")
    print(len(b))
    print(f"All boards in {time.time() - start:.2f} seconds.")
    return


if __name__ == '__main__':
    main()