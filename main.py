"""Launch the desktop game with python main.py."""

import tkinter as tk

from gui import GameWindow


def main():
    root = tk.Tk()
    GameWindow(root)
    root.mainloop()


if __name__ == "__main__":
    main()
