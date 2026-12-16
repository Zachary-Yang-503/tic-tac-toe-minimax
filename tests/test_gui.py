"""Exercise real Tk buttons and timers where a display is available."""

import unittest

try:
    import tkinter as tk
except ImportError:
    tk = None

from ai import solve
from game import START, result


@unittest.skipIf(tk is None, "Tk not installed")
class InterfaceTests(unittest.TestCase):
    def setUp(self):
        from gui import GameWindow

        try:
            self.root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(str(error))
        self.addCleanup(self.root.destroy)
        self.root.withdraw()
        self.ui = GameWindow(self.root)

    def click(self, name):
        from types import SimpleNamespace

        x, y, width, height = self.ui.targets[name]
        px, py = self.ui.point(x + width / 2, y + height / 2)
        self.ui.click(SimpleNamespace(x=px, y=py))

    def answer(self):
        self.assertIsNotNone(self.ui.pending)
        self.root.after_cancel(self.ui.pending)
        self.ui.cpu_move()

    def test_settings_and_cancel_pending_move(self):
        self.click("Easy")
        self.click("O")
        self.assertEqual(self.ui.level, "Easy")
        timer = self.ui.pending
        self.assertIsNotNone(timer)
        self.click("Medium")
        self.assertNotIn(timer, self.root.tk.call("after", "info"))
        self.answer()
        self.assertEqual(self.ui.board.count("X"), 1)
        self.assertEqual(self.ui.stats.nodes, 82)
        self.click("Hard")
        self.click("X")
        self.assertEqual(self.ui.board, START)
        self.assertIsNone(self.ui.pending)

    def test_game_and_restart(self):
        self.click(4)
        self.ui.human_move(3)  # Ignore extra input while waiting for the CPU.
        self.assertEqual(self.ui.board, "....X....")
        self.answer()
        self.assertNotIn(4, self.ui.targets)
        # Play optimally against whichever corner the computer picked.
        while result(self.ui.board) is None:
            self.click(solve(self.ui.board).move)
            if self.ui.pending is not None:
                self.answer()
        self.assertEqual(result(self.ui.board), "draw")
        self.assertEqual(self.ui.scores["Draws"], 1)
        self.click("new")
        self.assertEqual(self.ui.board, START)
        self.assertIsNone(self.ui.stats)
        self.assertEqual(self.ui.scores["Draws"], 1)
