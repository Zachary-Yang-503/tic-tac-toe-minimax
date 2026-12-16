# Tic-Tac-Toe AI

**[Play in your browser](https://zachary-yang-503.github.io/tic-tac-toe-minimax/)** · No installation required

How much of a game tree can a computer skip without changing its move? On the empty board, alpha-beta pruning cut the search from **549,946 to 18,297 nodes**. Both solvers chose the same move in all **4,520** reachable positions where the game was still in progress.

![The Tk game in Hard mode. X is to move after O blocks the middle row. The right panel shows 33 nodes and 6 cutoffs.](images/game_demo.png)

## Play

For offline play, download the repository and open `docs/index.html` in a browser. The [JavaScript game](docs/game.js) runs entirely on your device.

For the desktop version, run the following command in the project folder with Python 3.10 or newer and Tkinter. The game needs no pip packages.

```bash
python main.py
```

Pick **X** to go first or **O** to go second. Click a square or press **1–9**, starting at the top left and moving across each row. The small dot marks the computer's latest move. Press **R** for a new round. Changing sides or difficulty starts a fresh board and keeps the session scores.

| Level | How the computer moves |
| --- | --- |
| Easy | Chooses a random empty square. |
| Medium | Searches its own move and one reply, then scores unblocked lines. |
| Hard | Uses alpha-beta pruning and picks randomly among all equally optimal moves. Perfect play on both sides ends in a draw. |

To try different openings, select **Hard**, play as **O** and press **R** between rounds. All nine opening squares lead to a draw under perfect play, so the computer can start anywhere. A square can repeat by chance.

Keyboard shortcuts also work for sides (`X`, `O`) and difficulty (`E`, `M`, `H`). If the window does not open, try `python -m tkinter` to check that Tk and a desktop display are available.

## What the search does

[The solver](ai.py) implements Minimax in negamax form. Each player wants the highest score from their own perspective, so the opponent's score changes sign after each move. A forced win scores +1, a draw 0 and a forced loss -1.

The benchmark breaks ties in reading order. To see why that matters, select **Second** and **Hard** in the browser. The CPU checks **30,710 nodes** on its first turn. It searches each opening with a fresh alpha-beta window to get an exact score for every candidate, then picks randomly among the best moves. The benchmark can stop sooner because it only needs one best move.

The two full searches share the same code and move order. With pruning on, a player can stop exploring a branch once the opponent already has an alternative at least as good. A cutoff counts only when the search actually skips another legal move. Neither timed solver uses a cache or board symmetries.

## Checking the result

```bash
python -m unittest discover -v
```

[The search tests](tests/test_ai.py) generate legal boards from the empty board, stopping at every win or draw. An independent solver maximizes for X and minimizes for O, using its own win check. It verifies both the score and the value of the selected move.

- **5,478** distinct reachable boards, including **958** finished games.
- **4,520** positions with a decision to make. Both benchmark solvers agree on every move. The tests also compare the entire pool of Hard moves with the independent solver on every position.
- **Zero losses** for Hard against every legal sequence of human replies, as either X or O.

The suite also checks illegal moves, forced blocks, wins, draws, side changes and restarting during a pending computer turn. Interface tests skip automatically if Tk or a display is unavailable.

To check the [browser game](tests/web.test.js), use Node.js 20 or newer. No package installation is needed. The tests compare Hard's full set of optimal moves with unpruned Minimax on all 4,520 playable boards and check turn order, restarts and scoring.

```bash
node --test tests/web.test.js
```

## Benchmark

The [CSV results](results/benchmark_results.csv) cover six consecutive positions, starting with an empty board and then playing squares 5, 1, 3, 7 and 4. Each node is a call to the search function, including the root. Different move sequences can reach the same board, which is why the node count exceeds the number of distinct boards.

![Nodes visited for six positions. With nine empty squares the searches visit 549,946 and 18,297 nodes. With four empty squares they visit 51 and 33.](images/nodes_comparison.png)

On this Windows machine running Python 3.12.16, the median opening search took **492.519 ms** with plain Minimax and **19.114 ms** with pruning. With four squares left, the difference fell below 0.02 ms. The opening speedup of **25.77×** is specific to this run and move order.

![Median search time over nine runs per method and position. Speedup ranges from 25.77 times on the empty board to 1.35 times with four empty squares.](images/runtime_comparison.png)

[The benchmark](benchmark.py) warms up each method, alternates which runs first and records the median of nine timed searches per position. It excludes drawing and the game's short pause before a computer move. Timings vary with hardware and system load, particularly near the end of a game. These six boards illustrate one game, not an average over all positions.

To regenerate the CSV and both plots, run the following commands. Pillow is used only for drawing the plots.

```bash
python -m pip install -r requirements.txt
python benchmark.py
```

For a standard-library-only run, use `python benchmark.py --csv-only`. Add `--repeats 15` to change the number of timed searches.

## Project background

This project grew out of the optional Tic-Tac-Toe exercise in Hofstra University's CSC 015 recursion assignment. The original exercise involved completing part of a recursive move evaluator. This Python 3 rewrite adds a separate [rules module](game.py), a [Tkinter interface](gui.py), alpha-beta pruning, difficulty settings, exhaustive tests and reproducible benchmarks. The original course handout and starter files are not included.
