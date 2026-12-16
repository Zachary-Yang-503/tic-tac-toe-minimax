"""Rules for a 3x3 board. Cells are numbered 0 to 8 in reading order."""

from collections.abc import Sequence

EMPTY = "."
START = EMPTY * 9
DRAW = "draw"
LINES = (
    (0, 1, 2), (3, 4, 5), (6, 7, 8),
    (0, 3, 6), (1, 4, 7), (2, 5, 8),
    (0, 4, 8), (2, 4, 6),
)


def winning_line(board: Sequence[str]) -> tuple[int, int, int] | None:
    for line in LINES:
        a, b, c = line
        if board[a] != EMPTY and board[a] == board[b] == board[c]:
            return line
    return None


def result(board: Sequence[str]) -> str | None:
    """Return X, O, draw, or None if another move is possible."""
    line = winning_line(board)
    if line:
        return board[line[0]]
    return DRAW if EMPTY not in board else None


def validate(board: str) -> None:
    """Check external board strings before starting a search or a move."""
    if len(board) != 9 or set(board) - set("XO."):
        raise ValueError("Expected nine cells containing X, O or .")
    diff = board.count("X") - board.count("O")
    if diff not in (0, 1):
        raise ValueError("X starts, then the players alternate.")
    for a, b, c in LINES:
        if board[a] != EMPTY and board[a] == board[b] == board[c]:
            if board[a] != ("X" if diff else "O"):
                raise ValueError("Moves after a win are not allowed.")


def next_player(board: str) -> str:
    """The caller checks that the game is still in progress."""
    return "X" if board.count("X") == board.count("O") else "O"


def play(board: str, index: int) -> str:
    """Apply a legal move, leaving the original board unchanged."""
    validate(board)
    if result(board) is not None:
        raise ValueError("The game has ended.")
    if index not in range(9) or board[index] != EMPTY:
        raise ValueError("Choose an empty cell between 0 and 8.")
    return board[:index] + next_player(board) + board[index + 1:]
