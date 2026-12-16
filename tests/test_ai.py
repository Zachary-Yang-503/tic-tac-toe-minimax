"""Check both solvers against a separate, X-oriented reference implementation."""

from functools import cache
import unittest
from unittest.mock import patch

from ai import LEVELS, choose_move, solve
from game import START, next_player, play, result


# Use immutable strings and a different win check from the engine.
def reference_result(s):
    lines = [s[:3], s[3:6], s[6:], s[::3], s[1::3], s[2::3], s[::4], s[2:7:2]]
    if "XXX" in lines:
        return 1
    if "OOO" in lines:
        return -1
    return 0 if "." not in s else None


def children(s):
    mark = "X" if s.count(".") % 2 else "O"
    for i, cell in enumerate(s):
        if cell == ".":
            yield s[:i] + mark + s[i + 1:]


@cache
def reference_score(s):
    outcome = reference_result(s)
    if outcome is not None:
        return outcome
    select = max if s.count(".") % 2 else min
    return select(reference_score(child) for child in children(s))


def reachable():
    seen = set()
    pending = [START]
    while pending:
        board = pending.pop()
        if board in seen:
            continue
        seen.add(board)
        if reference_result(board) is None:
            pending.extend(children(board))
    return seen


class SearchTests(unittest.TestCase):
    def test_win_and_block(self):
        for level in ("Medium", "Hard"):
            self.assertEqual(choose_move("XX.OO....", level).move, 2)
            self.assertEqual(choose_move("XX..O....", level).move, 2)
        self.assertIn(choose_move("X...O...X", "Hard").move, (1, 3, 5, 7))

    def test_hard_offers_exactly_the_optimal_moves(self):
        # Inspect the whole pool instead of relying on lucky random samples.
        with patch("ai.choice", side_effect=lambda moves: moves[-1]) as pick:
            for board in reachable():
                if reference_result(board) is not None:
                    continue
                optimal = [
                    i for i, cell in enumerate(board)
                    if cell == "." and reference_score(play(board, i)) == reference_score(board)
                ]
                pick.reset_mock()
                analysis = choose_move(board, "Hard")
                pick.assert_called_once_with(optimal)
                self.assertEqual(analysis.move, optimal[-1], board)
                sign = 1 if next_player(board) == "X" else -1
                self.assertEqual(analysis.score, sign * reference_score(board), board)

    def test_random_agent_and_invalid_requests(self):
        self.assertEqual(choose_move("XOXXOOOX.", "Easy").move, 8)
        for level in LEVELS:
            with self.assertRaises(ValueError):
                choose_move("XXXOO....", level)
        with self.assertRaises(ValueError):
            choose_move(START, "Expert")
        with self.assertRaises(ValueError):
            solve(START, depth=0)

    def test_search_counts_and_depth_limit(self):
        full = solve(START, prune=False)
        fast = solve(START)
        self.assertEqual((full.nodes, full.cutoffs), (549946, 0))
        self.assertEqual(fast.nodes, 18297)
        self.assertGreater(fast.cutoffs, 0)
        self.assertEqual(choose_move(START, "Medium").nodes, 1 + 9 + 9 * 8)

    def test_all_reachable_positions(self):
        boards = reachable()
        self.assertEqual(len(boards), 5478)
        ongoing = 0
        for board in sorted(boards):
            end = reference_result(board)
            self.assertEqual(result(board), {1: "X", -1: "O", 0: "draw", None: None}[end])
            expected = reference_score(board)
            sign = 1 if board.count(".") % 2 else -1
            plain = solve(board, prune=False)
            fast = solve(board)
            self.assertLessEqual(fast.nodes, plain.nodes, board)
            for analysis in (plain, fast):
                self.assertEqual(analysis.score, sign * expected, board)
                if end is not None:
                    self.assertIsNone(analysis.move)
                else:
                    child = play(board, analysis.move)
                    self.assertEqual(reference_score(child), expected, board)
            if end is None:
                ongoing += 1
                self.assertEqual(fast.move, plain.move, board)
        self.assertEqual(ongoing, 4520)

    def test_hard_never_loses_as_either_side(self):
        @cache
        def explore(board, computer):
            end = reference_result(board)
            if end is not None:
                self.assertNotEqual(end, -1 if computer == "X" else 1, board)
            elif next_player(board) == computer:
                with patch("ai.choice", side_effect=lambda moves: moves[0]) as pick:
                    choose_move(board, "Hard")
                for move in pick.call_args.args[0]:
                    explore(play(board, move), computer)
            else:
                for reply in children(board):
                    explore(reply, computer)

        for side in "XO":
            explore(START, side)

    def test_perfect_self_play_is_a_draw(self):
        board = START
        while result(board) is None:
            board = play(board, choose_move(board, "Hard").move)
        self.assertEqual(result(board), "draw")
