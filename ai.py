"""Minimax in negamax form, with optional alpha-beta pruning."""

from dataclasses import dataclass
from random import choice
from time import perf_counter_ns

from game import DRAW, EMPTY, LINES, next_player, play, result, validate

LEVELS = ("Easy", "Medium", "Hard")
METHODS = {
    "Easy": "Random move",
    "Medium": "Minimax · 2 plies",
    "Hard": "Alpha-beta pruning",
}


@dataclass(frozen=True)
class SearchResult:
    move: int | None
    score: float | None
    nodes: int
    cutoffs: int
    elapsed_ms: float


def _estimate(board: list[str], player: str) -> float:
    """Reward open lines. Even eight two-in-a-rows score below a win."""
    opponent = "O" if player == "X" else "X"
    weights = (0, 1, 5)
    score = 0
    for a, b, c in LINES:
        cells = (board[a], board[b], board[c])
        if opponent not in cells:
            score += weights[cells.count(player)]
        if player not in cells:
            score -= weights[cells.count(opponent)]
    return score / 100


def solve(board: str, *, prune: bool = True, depth: int | None = None) -> SearchResult:
    """Score from the current player's perspective. Count the root as one node.

    Both algorithms use the same move order and no cache. A full search
    returns +1 for a forced win, 0 for a draw and -1 for a forced loss.
    """
    validate(board)
    if depth is not None and depth < 1:
        raise ValueError("Search depth must be at least one ply.")
    start = perf_counter_ns()
    cells = list(board)
    nodes = cutoffs = 0

    def visit(player: str, remaining: int, alpha: float, beta: float):
        nonlocal nodes, cutoffs
        nodes += 1
        outcome = result(cells)
        if outcome is not None:
            # If someone won, it was the player who just moved.
            return (0 if outcome == DRAW else -1), None
        if remaining == 0:
            return _estimate(cells, player), None

        other = "O" if player == "X" else "X"
        best, best_move = -2, None
        for i, cell in enumerate(cells):
            if cell != EMPTY:
                continue
            cells[i] = player
            reply, _ = visit(other, remaining - 1, -beta, -alpha)
            cells[i] = EMPTY

            # Negation converts the opponent's score to our perspective.
            if -reply > best:
                best, best_move = -reply, i
            if prune:
                alpha = max(alpha, best)
                if alpha >= beta:
                    if EMPTY in cells[i + 1:]:
                        cutoffs += 1
                    break
        return best, best_move

    limit = board.count(EMPTY) if depth is None else depth
    score, move = visit(next_player(board), limit, -2, 2)
    elapsed = (perf_counter_ns() - start) / 1_000_000
    return SearchResult(move, score, nodes, cutoffs, elapsed)


def _hard_move(board: str) -> SearchResult:
    """Randomize only among moves with the same exact minimax value."""
    start = perf_counter_ns()
    nodes, cutoffs = 1, 0  # Include the current board once.
    best = -2
    candidates = []
    for i, cell in enumerate(board):
        if cell != EMPTY:
            continue
        # Start a fresh alpha-beta window for each reply. A cutoff bound
        # from a different root move could otherwise look like a tie.
        reply = solve(play(board, i))
        nodes += reply.nodes
        cutoffs += reply.cutoffs
        score = -reply.score
        if score > best:
            best, candidates = score, [i]
        elif score == best:
            candidates.append(i)

    move = choice(candidates)
    elapsed = (perf_counter_ns() - start) / 1_000_000
    return SearchResult(move, best, nodes, cutoffs, elapsed)


def choose_move(board: str, level: str) -> SearchResult:
    """Select an action for one of the three playable difficulty levels."""
    validate(board)
    if result(board) is not None:
        raise ValueError("Cannot choose a move after the game has ended.")
    if level == "Easy":
        start = perf_counter_ns()
        move = choice([i for i, cell in enumerate(board) if cell == EMPTY])
        return SearchResult(move, None, 0, 0, (perf_counter_ns() - start) / 1_000_000)
    if level == "Medium":
        return solve(board, prune=False, depth=2)
    if level == "Hard":
        return _hard_move(board)
    raise ValueError(f"Unknown difficulty: {level}")
