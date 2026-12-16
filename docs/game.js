"use strict";

// Same representation as game.py. X starts, and squares go from 0 to 8 in reading order.
const EMPTY = ".";
const START = EMPTY.repeat(9);
const DRAW = "draw";
const LINES = [
  [0, 1, 2], [3, 4, 5], [6, 7, 8],
  [0, 3, 6], [1, 4, 7], [2, 5, 8],
  [0, 4, 8], [2, 4, 6],
];

function other(mark) {
  return mark === "X" ? "O" : "X";
}

function winningLine(board) {
  for (const line of LINES) {
    const [a, b, c] = line;
    if (board[a] !== EMPTY && board[a] === board[b] && board[a] === board[c]) {
      return line;
    }
  }
  return null;
}

function result(board) {
  const line = winningLine(board);
  if (line) return board[line[0]];
  return board.includes(EMPTY) ? null : DRAW;
}

function nextPlayer(board) {
  if (typeof board !== "string" || board.length !== 9 || /[^XO.]/.test(board)) {
    throw new TypeError("Expected nine cells containing X, O or .");
  }
  let diff = 0;
  for (const cell of board) {
    if (cell === "X") diff++;
    if (cell === "O") diff--;
  }
  if (diff !== 0 && diff !== 1) throw new Error("X starts, then the players alternate.");
  const next = diff === 0 ? "X" : "O";
  for (const [a, b, c] of LINES) {
    if (board[a] === next && board[b] === next && board[c] === next) {
      throw new Error("Moves after a win are not allowed.");
    }
  }
  return next;
}

function play(board, index) {
  const mark = nextPlayer(board);
  if (result(board)) throw new Error("The game has ended.");
  if (!Number.isInteger(index) || board[index] !== EMPTY) {
    throw new RangeError("Choose an empty cell between 0 and 8.");
  }
  return board.slice(0, index) + mark + board.slice(index + 1);
}

// Medium counts unblocked lines at the depth limit. A win always outweighs the estimate.
function estimate(cells, player) {
  const weights = [0, 1, 5];
  let score = 0;
  for (const line of LINES) {
    let own = 0, opponent = 0;
    for (const index of line) {
      if (cells[index] === player) own++;
      else if (cells[index] !== EMPTY) opponent++;
    }
    if (!opponent) score += weights[own];
    if (!own) score -= weights[opponent];
  }
  return score / 100;
}

// Deterministic benchmark solver. Negamax scores each position for the side to move.
function solve(board, { prune = true, depth = null } = {}) {
  const turn = nextPlayer(board);
  if (depth !== null && (!Number.isInteger(depth) || depth < 1)) {
    throw new RangeError("Search depth must be at least one ply.");
  }
  const start = performance.now();
  const cells = [...board];
  const limit = depth ?? cells.filter(cell => cell === EMPTY).length;
  let nodes = 0, cutoffs = 0, move = null;

  function visit(player, remaining, alpha, beta) {
    nodes++;
    const outcome = result(cells);
    if (outcome) return outcome === DRAW ? 0 : -1;
    if (remaining === 0) return estimate(cells, player);

    let best = -2;
    for (let i = 0; i < cells.length; i++) {
      if (cells[i] !== EMPTY) continue;
      cells[i] = player;
      const score = -visit(other(player), remaining - 1, -beta, -alpha);
      cells[i] = EMPTY;
      if (score > best) {
        best = score;
        if (remaining === limit) move = i;
      }
      if (prune) {
        alpha = Math.max(alpha, best);
        if (alpha >= beta) {
          // Count a cutoff only if at least one legal move was skipped.
          if (cells.includes(EMPTY, i + 1)) cutoffs++;
          break;
        }
      }
    }
    return best;
  }

  const score = visit(turn, limit, -2, 2);
  return { move, score: score === 0 ? 0 : score, nodes, cutoffs, elapsedMs: performance.now() - start };
}

function pick(options) {
  return options[Math.floor(Math.random() * options.length)];
}

// Injecting a selector lets tests check every tie without relying on random samples.
function chooseMove(board, level, select = pick) {
  nextPlayer(board);
  if (result(board)) throw new Error("Cannot choose a move after the game has ended.");
  if (level === "Medium") return solve(board, { prune: false, depth: 2 });
  const start = performance.now();
  const legal = [];
  for (let i = 0; i < board.length; i++) {
    if (board[i] === EMPTY) legal.push(i);
  }
  if (level === "Easy") {
    const move = select(legal);
    return { move, score: null, nodes: 0, cutoffs: 0, elapsedMs: performance.now() - start };
  }
  if (level !== "Hard") throw new RangeError("Unknown difficulty.");

  // A fresh window for each reply gives exact scores, so a bound can never pass for a tie.
  let best = -2, nodes = 1, cutoffs = 0;
  const candidates = [];
  for (const index of legal) {
    const reply = solve(play(board, index));
    nodes += reply.nodes;
    cutoffs += reply.cutoffs;
    const score = -reply.score;
    if (score > best) {
      best = score;
      candidates.length = 0;
    }
    if (score === best) candidates.push(index);
  }
  const move = select(candidates);
  return { move, score: best === 0 ? 0 : best, nodes, cutoffs, elapsedMs: performance.now() - start };
}

// A session keeps the score across rounds. Only a legal move can finish a round.
class Match {
  constructor(human = "X", level = "Hard") {
    this.scores = { you: 0, draws: 0, cpu: 0 };
    this.newRound(human, level);
  }

  newRound(human = this.human, level = this.level) {
    this.human = human;
    this.level = level;
    this.board = START;
    this.outcome = null;
    this.analysis = null;
    this.round = 1 + this.scores.you + this.scores.draws + this.scores.cpu;
  }

  get humanTurn() {
    return !this.outcome && nextPlayer(this.board) === this.human;
  }

  humanMove(index) {
    if (!this.humanTurn || !Number.isInteger(index) || this.board[index] !== EMPTY) return false;
    this.place(index);
    return true;
  }

  cpuMove() {
    if (this.outcome || this.humanTurn) return false;
    this.analysis = chooseMove(this.board, this.level);
    this.place(this.analysis.move);
    return true;
  }

  place(index) {
    this.board = play(this.board, index);
    this.outcome = result(this.board);
    if (this.outcome === DRAW) this.scores.draws++;
    else if (this.outcome === this.human) this.scores.you++;
    else if (this.outcome) this.scores.cpu++;
  }
}

function initGame() {
  const id = name => document.getElementById(name);
  const selected = name => document.querySelector('input[name="' + name + '"]:checked').value;
  const game = new Match(selected("side"), selected("level"));
  const methods = { Easy: "Random", Medium: "Minimax · 2 plies", Hard: "Alpha-beta pruning" };
  const about = id("about");
  const board = id("board");
  let pending = null;

  // Keep the nine buttons in place so keyboard focus survives a move.
  const tiles = [...START].map((_, index) => {
    const tile = document.createElement("button");
    tile.type = "button";
    tile.className = "cell";
    tile.dataset.key = index + 1;
    tile.setAttribute("aria-keyshortcuts", index + 1);
    tile.innerHTML = '<svg viewBox="0 0 100 100" aria-hidden="true"><use/></svg>';
    tile.addEventListener("click", () => takeTurn(index));
    board.append(tile);
    return tile;
  });

  function drawBoard() {
    const active = game.humanTurn;
    const cells = game.board;
    // The final move can complete two different lines at once.
    const wins = game.outcome && game.outcome !== DRAW
      ? LINES.filter(line => line.every(i => cells[i] === game.outcome)).flat()
      : [];
    board.classList.toggle("finished", Boolean(game.outcome));
    board.dataset.winner = wins.length ? game.outcome : "";
    tiles.forEach((tile, i) => {
      const mark = cells[i];
      const empty = mark === EMPTY;
      const latest = i === game.analysis?.move;
      const winning = wins.includes(i);
      const label = "Square " + (i + 1) + ", " + (empty ? "empty" : mark);
      tile.setAttribute("aria-label", label + (latest ? ", last CPU move" : "") +
        (winning ? ", winning line" : ""));
      tile.setAttribute("aria-disabled", !active || !empty);
      tile.tabIndex = empty && !game.outcome ? 0 : -1;
      tile.classList.toggle("empty", empty);
      tile.classList.toggle("latest", latest);
      tile.classList.toggle("winning", winning);
      tile.querySelector("use").setAttribute("href", "#piece-" + (empty ? game.human : mark));
    });
  }

  function drawStatus() {
    const { outcome, human, scores, analysis } = game;
    const cpu = other(human);
    let message;
    if (outcome === DRAW) message = "It’s a draw";
    else if (outcome) message = outcome === human ? "You win!" : "CPU wins";
    else message = game.humanTurn ? "Your turn" : "CPU thinking…";

    const symbol = outcome || nextPlayer(game.board);
    const status = id("status");
    status.dataset.symbol = symbol;
    status.classList.toggle("thinking", !outcome && !game.humanTurn);
    status.querySelector("use").setAttribute("href", "#" + symbol.toLowerCase());
    id("message").textContent = message;
    id("round").textContent = String(game.round).padStart(2, "0");
    for (const [key, value] of Object.entries(scores)) id(key).textContent = value;
    const lastMove = analysis && nextPlayer(game.board) === human
      ? "CPU played " + cpu + " in square " + (analysis.move + 1) + ". " : "";
    const finalMessage = message.endsWith("!") ? message : message + ".";
    id("announcement").textContent = lastMove + (outcome ? finalMessage + " Press R for a new round." : message);
  }

  function drawAnalysis() {
    const stats = game.analysis;
    id("method").textContent = methods[game.level];
    id("last-move").textContent = stats ? "Square " + (stats.move + 1) : "";
    id("nodes").textContent = stats ? stats.nodes.toLocaleString("en-US") : "—";
    id("cutoffs").textContent = stats ? stats.cutoffs.toLocaleString("en-US") : "—";
    id("elapsed").textContent = !stats ? "—" :
      stats.elapsedMs < 0.1 ? "< 0.1 ms" : stats.elapsedMs.toFixed(2) + " ms";
  }

  function update() {
    drawBoard();
    drawStatus();
    drawAnalysis();
    if (!game.outcome && !game.humanTurn) {
      pending = setTimeout(() => {
        pending = null;
        if (game.cpuMove()) update();
      }, 320);
    }
  }

  function takeTurn(index) {
    if (game.humanMove(index)) update();
  }

  function restart() {
    // Switching sides or difficulty during the CPU pause must cancel the old reply.
    clearTimeout(pending);
    pending = null;
    game.newRound(selected("side"), selected("level"));
    const first = game.human === "X";
    document.body.style.setProperty("--you", first ? "var(--mint)" : "var(--peach)");
    document.body.style.setProperty("--cpu", first ? "var(--peach)" : "var(--mint)");
    id("your-mark").firstElementChild.setAttribute("href", first ? "#x" : "#o");
    id("cpu-mark").firstElementChild.setAttribute("href", first ? "#o" : "#x");
    update();
  }

  id("restart").addEventListener("click", restart);
  id("help").addEventListener("click", () => about.showModal());
  const options = [...document.querySelectorAll('input[type="radio"]')];
  for (const option of options) option.addEventListener("change", restart);
  document.addEventListener("keydown", event => {
    if (about.open || event.altKey || event.metaKey || event.ctrlKey || event.repeat || event.isComposing) return;
    const key = event.key.toUpperCase();
    if (/^[1-9]$/.test(key)) takeTurn(Number(key) - 1);
    else if (key === "R") restart();
    else options.find(option => option.value[0] === key)?.click();
  });
  restart();
}

if (typeof document !== "undefined") initGame();
if (typeof module !== "undefined") {
  module.exports = { START, DRAW, nextPlayer, winningLine, result, play, solve, chooseMove, Match };
}
