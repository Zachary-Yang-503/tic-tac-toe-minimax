"use strict";

// Run from the project root with node --test tests/web.test.js.
const test = require("node:test");
const assert = require("node:assert/strict");
const { START, DRAW, Match, result, play, chooseMove, solve } = require("../docs/game.js");

test("Hard only randomizes among exact optimal moves on every reachable board", () => {
  const boards = new Set([START]);
  let ongoing = 0;
  for (const board of boards) {
    if (result(board)) continue;
    ongoing++;
    const plain = solve(board, { prune: false });
    const fast = solve(board);
    assert.equal(fast.score, plain.score, board);
    assert.equal(fast.move, plain.move, board);
    assert.ok(fast.nodes <= plain.nodes, board);

    const optimal = [];
    const legal = [];
    for (let i = 0; i < 9; i++) {
      if (board[i] !== ".") continue;
      const child = play(board, i);
      boards.add(child);
      legal.push(i);
      if (-solve(child, { prune: false }).score === plain.score) optimal.push(i);
    }
    const hard = chooseMove(board, "Hard", moves => {
      assert.deepEqual(moves, optimal, board);
      return moves.at(-1);
    });
    assert.equal(hard.move, optimal.at(-1), board);
    assert.equal(hard.score, plain.score, board);
    assert.ok(legal.includes(chooseMove(board, "Medium").move), board);
    assert.ok(legal.includes(chooseMove(board, "Easy").move), board);
  }
  assert.equal(boards.size, 5478);
  assert.equal(ongoing, 4520);
});

test("Opening counts distinguish a benchmark from a search for all ties", () => {
  assert.equal(solve(START, { prune: false }).nodes, 549946);
  assert.equal(solve(START).nodes, 18297);
  assert.equal(chooseMove(START, "Medium").nodes, 82);
  assert.equal(chooseMove(START, "Easy").nodes, 0);
  const opening = chooseMove(START, "Hard", moves => {
    assert.deepEqual(moves, [0, 1, 2, 3, 4, 5, 6, 7, 8]);
    return moves[8];
  });
  assert.equal(opening.nodes, 30710);
  assert.equal(opening.move, 8);
});

test("Reject invalid moves, duplicate input and out-of-turn clicks", () => {
  const game = new Match();
  for (const bad of [-1, 9, 0.5, "1", undefined]) assert.equal(game.humanMove(bad), false);
  assert.equal(game.cpuMove(), false);
  assert.ok(game.humanMove(4));
  assert.equal(game.humanMove(5), false);
  assert.equal(game.board, "....X....");
  assert.ok(game.cpuMove());
  assert.equal(game.humanMove(4), false);
  assert.equal(game.humanMove(game.analysis.move), false);
  assert.throws(() => play("XXXOO....", 5));
  assert.throws(() => chooseMove(START, "Expert"));
});

test("Changing sides aborts a round without scoring and clears the last analysis", () => {
  const game = new Match("O", "Medium");
  assert.ok(game.cpuMove());
  assert.ok(game.analysis);
  assert.ok(game.humanMove(0));
  game.newRound("X", "Hard");
  assert.equal(game.cpuMove(), false);
  assert.equal(game.board, START);
  assert.equal(game.analysis, null);
  assert.equal(game.round, 1);
});

test("A finished round scores once even after more clicks and restarts", () => {
  const game = new Match("X", "Medium");
  for (const i of [4, 7, 6]) {
    assert.ok(game.humanMove(i));
    assert.ok(game.cpuMove());
  }
  assert.equal(game.outcome, "O");
  assert.equal(game.humanMove(3), false);
  assert.equal(game.cpuMove(), false);
  game.newRound();
  game.newRound();
  assert.equal(game.round, 2);
  assert.deepEqual(game.scores, { you: 0, draws: 0, cpu: 1 });
  for (const i of [0, 1, 6, 5, 8]) {
    assert.ok(game.humanMove(i));
    if (!game.outcome) assert.ok(game.cpuMove());
  }
  assert.equal(game.outcome, DRAW);
  assert.deepEqual(game.scores, { you: 0, draws: 1, cpu: 1 });
});

test("The last square can complete two lines and still earns just one win", () => {
  const game = new Match();
  game.board = "XOXO.OXOX";
  assert.ok(game.humanMove(4));
  assert.equal(game.outcome, "X");
  assert.deepEqual(game.scores, { you: 1, draws: 0, cpu: 0 });
});
