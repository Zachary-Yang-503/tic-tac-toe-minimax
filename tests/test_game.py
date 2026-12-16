import unittest

from game import DRAW, LINES, START, next_player, play, result, validate, winning_line


class GameTests(unittest.TestCase):
    def test_alternating_turns_leave_previous_board_intact(self):
        after_x = play(START, 4)
        self.assertEqual(next_player(after_x), "O")
        self.assertEqual(play(after_x, 0), "O...X....")
        self.assertEqual(after_x, "....X....")
        self.assertEqual(START, ".........")
        self.assertIsNone(result(after_x))

    def test_every_winning_line(self):
        self.assertEqual(len(set(LINES)), 8)
        for line in LINES:
            for player in "XO":
                board = "".join(player if i in line else "." for i in range(9))
                self.assertEqual(winning_line(board), line)
                self.assertEqual(result(board), player)

    def test_final_cell_can_win_or_draw(self):
        self.assertEqual(result(play("XOXOXOOX.", 8)), "X")
        self.assertEqual(result(play("XOXXOOOX.", 8)), DRAW)

    def test_illegal_boards_and_moves(self):
        for board in ("", "X O......", "XX.......", "O........", "XXXOOO...", "XXXOO.O.."):
            with self.subTest(board=board), self.assertRaises(ValueError):
                validate(board)
        for board, cell in ((START, -1), (START, 9), ("X........", 0),
                            ("XXXOO....", 5), ("XOXXOOOXX", 2)):
            with self.subTest(board=board, cell=cell), self.assertRaises(ValueError):
                play(board, cell)
