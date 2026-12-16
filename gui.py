"""Tk desktop interface. The board and the search code do not depend on Tk."""

import tkinter as tk
from tkinter import font

from ai import LEVELS, METHODS, choose_move
from game import DRAW, EMPTY, START, next_player, play, result, winning_line

BG, TILE, HOVER, EDGE = "#0f1726", "#1e2b40", "#2a3a53", "#304057"
TEXT, MUTED, MINT, PEACH = "#f3f6fc", "#a6b6ce", "#65e4c5", "#ffab84"
INK = "#0b2c2a"
WIDTH, HEIGHT = 900, 650


class GameWindow:
    def __init__(self, root):
        self.root = root
        root.title("Tic-Tac-Toe")
        root.configure(bg=BG)
        available = set(font.families(root))
        self.face = next((f for f in ("Segoe UI", "Helvetica Neue", "DejaVu Sans")
                          if f in available), "TkDefaultFont")
        scale = min(1.0, (root.winfo_screenwidth() - 36) / WIDTH,
                    (root.winfo_screenheight() - 96) / HEIGHT)
        root.geometry(f"{int(WIDTH * scale)}x{int(HEIGHT * scale)}")
        root.minsize(min(630, int(WIDTH * scale)), min(455, int(HEIGHT * scale)))
        self.canvas = tk.Canvas(root, bg=BG, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.scale, self.ox, self.oy = scale, 0, 0
        self.human, self.level = "X", "Hard"
        self.scores = {"You": 0, "Draws": 0, "CPU": 0}
        self.pending = self.hover = None
        self.targets = {}
        self.canvas.bind("<Configure>", self.resize)
        self.canvas.bind("<Motion>", self.motion)
        self.canvas.bind("<Leave>", lambda _: self.set_hover(None))
        self.canvas.bind("<Button-1>", self.click)
        root.bind("<KeyPress>", self.key)
        self.new_round()

    def new_round(self, human=None, level=None):
        if self.pending is not None:
            self.root.after_cancel(self.pending)
            self.pending = None
        self.human = human or self.human
        self.level = level or self.level
        self.board = START
        self.stats = self.last_cpu = self.hover = None
        self.canvas.configure(cursor="")
        self.advance()

    def advance(self):
        outcome = result(self.board)
        if outcome is not None:
            key = "Draws" if outcome == DRAW else "You" if outcome == self.human else "CPU"
            self.scores[key] += 1
        elif next_player(self.board) != self.human:
            self.pending = self.root.after(320, self.cpu_move)
        self.draw()

    def cpu_move(self):
        self.pending = None
        self.stats = choose_move(self.board, self.level)
        self.last_cpu = self.stats.move
        self.board = play(self.board, self.last_cpu)
        self.advance()

    def human_move(self, i):
        if self.pending is not None or result(self.board) or self.board[i] != EMPTY:
            return
        self.board = play(self.board, i)
        self.hover = self.last_cpu = None
        self.canvas.configure(cursor="")
        self.advance()

    def key(self, event):
        key = event.keysym.lower()
        if key == "r":
            self.new_round()
        elif key in ("x", "o"):
            self.new_round(human=key.upper())
        elif key in ("e", "m", "h"):
            self.new_round(level={"e": "Easy", "m": "Medium", "h": "Hard"}[key])
        elif key in tuple("123456789"):
            self.human_move(int(key) - 1)

    def resize(self, event):
        self.scale = min(event.width / WIDTH, event.height / HEIGHT)
        self.ox = (event.width - WIDTH * self.scale) / 2
        self.oy = (event.height - HEIGHT * self.scale) / 2
        self.draw()

    def target(self, event):
        x, y = (event.x - self.ox) / self.scale, (event.y - self.oy) / self.scale
        for name, (left, top, w, h) in self.targets.items():
            if left <= x <= left + w and top <= y <= top + h:
                return name
        return None

    def motion(self, event):
        self.set_hover(self.target(event))

    def set_hover(self, target):
        if target != self.hover:
            self.hover = target
            self.canvas.configure(cursor="hand2" if target is not None else "")
            self.draw()

    def click(self, event):
        item = self.target(event)
        if isinstance(item, int):
            self.human_move(item)
        elif item == "new":
            self.new_round()
        elif item in ("X", "O") and item != self.human:
            self.new_round(human=item)
        elif item in LEVELS and item != self.level:
            self.new_round(level=item)

    def point(self, x, y):
        return self.ox + x * self.scale, self.oy + y * self.scale

    def label(self, x, y, value, size=16, color=TEXT, bold=False, anchor="w"):
        self.canvas.create_text(*self.point(x, y), text=value, fill=color, anchor=anchor,
                                font=(self.face, -round(size * self.scale),
                                      "bold" if bold else "normal"))

    def line(self, x, y, a, b, color=EDGE, width=1):
        self.canvas.create_line(*self.point(x, y), *self.point(a, b), fill=color,
                                width=max(1, self.scale * width), capstyle="round")

    def box(self, x, y, w, h, fill, radius=12):
        # A thick round join puts an exact radius on each corner.
        r = radius
        self.canvas.create_polygon(*self.point(x+r, y+r), *self.point(x+w-r, y+r),
                                   *self.point(x+w-r, y+h-r), *self.point(x+r, y+h-r),
                                   fill=fill, outline=fill, width=2*r*self.scale,
                                   joinstyle="round")

    def mark(self, x, y, symbol, r, stroke, color=None):
        if symbol == "X":
            color = color or MINT
            self.line(x-r, y-r, x+r, y+r, color, stroke)
            self.line(x-r, y+r, x+r, y-r, color, stroke)
        else:
            self.canvas.create_oval(*self.point(x-r, y-r), *self.point(x+r, y+r),
                                    outline=color or PEACH, width=stroke * self.scale)

    def draw(self):
        self.canvas.delete("all")
        self.targets.clear()
        self.draw_header()
        self.draw_board()
        self.draw_settings()
        self.draw_stats()

    def draw_header(self):
        for i, symbol in enumerate("XOOX"):
            self.mark(44 + i % 2 * 21, 33 + i // 2 * 21, symbol, 6, 3)
        self.label(90, 43, "Tic-Tac-Toe", 29, bold=True)
        for i, (name, number) in enumerate(self.scores.items()):
            x = 527 + 120 * i
            color = MINT if self.human == "X" else PEACH
            if name == "CPU":
                color = PEACH if self.human == "X" else MINT
            if i:
                self.line(x-16, 33, x-16, 55)
            self.label(x, 44, name, 16, MUTED)
            self.label(x+87, 43, str(number), 24, TEXT if i == 1 else color, True, "e")
        self.line(36, 85, 864, 85)

    def draw_board(self):
        outcome = result(self.board)
        won = winning_line(self.board)
        if outcome == DRAW:
            status = "It's a draw"
        elif won:
            status = "You win!" if outcome == self.human else "CPU wins"
        else:
            status = "CPU thinking…" if self.pending is not None else "Your turn"
        self.label(36, 122, status, 25, bold=True)
        self.label(488, 124, "R   New round" if outcome else "Keys  1 – 9", 14, MUTED, anchor="e")
        for i, cell in enumerate(self.board):
            x, y = 36 + (i % 3) * 154, 158 + (i // 3) * 154
            free = cell == EMPTY and not outcome and self.pending is None
            if free:
                self.targets[i] = (x, y, 144, 144)
            color = HOVER if free and self.hover == i else TILE
            if won and i in won:
                color = "#1a4846" if cell == "X" else "#533939"
            self.box(x, y, 144, 144, color, 16)
            if cell != EMPTY:
                self.mark(x+72, y+72, cell, 32 if cell == "X" else 36, 12)
            elif free and self.hover == i:
                self.mark(x+72, y+72, self.human, 29, 8, "#71819b")
            if self.last_cpu == i:
                self.box(x+123, y+13, 8, 8, PEACH if cell == "O" else MINT, 3)
        self.label(262, 630, "Numbered left to right, top to bottom", 13, MUTED, anchor="center")

    def draw_settings(self):
        self.label(532, 123, "Play as", 17, bold=True)
        for i, side in enumerate(("X", "O")):
            x = 532 + i * 172
            self.targets[side] = (x, 154, 160, 52)
            selected = side == self.human
            self.box(x, 154, 160, 52, (MINT if side == "X" else PEACH) if selected else EDGE)
            self.box(x+2, 156, 156, 48, HOVER if self.hover == side else TILE, 10)
            self.mark(x+33, 180, side, 8, 3)
            self.label(x+56, 180, "First" if i == 0 else "Second", 16,
                       TEXT if selected else MUTED, selected)
        self.label(532, 242, "Difficulty", 17, bold=True)
        self.box(532, 269, 332, 52, TILE)
        for i, level in enumerate(LEVELS):
            x = 536 + i * 108
            self.targets[level] = (x, 273, 108, 44)
            active = level == self.level
            if active or self.hover == level:
                self.box(x, 273, 108, 44, "#344964" if active else HOVER, 9)
            self.label(x+54, 295, level, 16, TEXT if active else MUTED, active, "center")
        self.targets["new"] = (532, 346, 332, 54)
        self.box(532, 346, 332, 54, "#93f5dc" if self.hover == "new" else MINT)
        self.label(698, 373, "New round", 18, INK, True, "center")
        self.label(838, 373, "R", 14, INK, True, "center")

    def draw_stats(self):
        self.line(532, 434, 864, 434)
        self.label(532, 464, "Last CPU move", 17, bold=True)
        self.label(864, 465, METHODS[self.level], 14, MINT, anchor="e")
        stats = self.stats
        values = ("—", "—", "—")
        if stats:
            values = (f"{stats.nodes:,}", f"{stats.cutoffs:,}", f"{stats.elapsed_ms:.3f} ms")
        for i, (name, value) in enumerate(zip(("Nodes visited", "Cutoffs", "Search time"), values)):
            y = 509 + 40 * i
            self.label(532, y, name, 16, MUTED)
            self.label(864, y, value, 17, TEXT, True, "e")
