"""Reproduce the benchmark table and charts with python benchmark.py."""

import argparse
import csv
from pathlib import Path
from statistics import median

from ai import solve
from game import START, play

ROOT = Path(__file__).resolve().parent


def positions():
    """Six successive positions from one legal game, starting before X moves."""
    board = START
    yield board
    for move in (4, 0, 2, 6, 3):
        board = play(board, move)
        yield board


def measure(board, repeats):
    # Warm up each implementation once. Timed runs alternate who goes first.
    plain, fast = solve(board, prune=False), solve(board)
    if (plain.move, plain.score) != (fast.move, fast.score):
        raise RuntimeError(f"Solvers disagree on {board}")
    samples = {False: [], True: []}
    for run in range(repeats):
        order = (True, False) if run % 2 else (False, True)
        for prune in order:
            samples[prune].append(solve(board, prune=prune).elapsed_ms)
    base_ms, pruned_ms = median(samples[False]), median(samples[True])
    return {
        "board": board,
        "empty_cells": board.count("."),
        "best_cell_1_to_9": plain.move + 1,
        "score": plain.score,
        "minimax_nodes": plain.nodes,
        "alpha_beta_nodes": fast.nodes,
        "cutoffs": fast.cutoffs,
        "node_reduction_pct": round(100 * (1 - fast.nodes / plain.nodes), 2),
        "repeats": repeats,
        "minimax_median_ms": round(base_ms, 6),
        "alpha_beta_median_ms": round(pruned_ms, 6),
        "speedup": round(base_ms / pruned_ms, 2),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=9)
    parser.add_argument("--csv-only", action="store_true", help="Skip the Pillow charts")
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    if not args.csv_only:
        from charts import plot_results

    rows = []
    for board in positions():
        row = measure(board, args.repeats)
        rows.append(row)
        print(f"{board}  {row['node_reduction_pct']:6.2f}% fewer nodes   "
              f"{row['speedup']:.2f}x speedup")
    output = ROOT / "results" / "benchmark_results.csv"
    output.parent.mkdir(exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    if not args.csv_only:
        plot_results(rows, ROOT / "images")


if __name__ == "__main__":
    main()
