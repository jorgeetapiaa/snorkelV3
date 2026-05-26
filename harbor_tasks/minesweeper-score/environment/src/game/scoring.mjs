import { chooseCells } from "./strategy.mjs";

function boardScore(cfg, revealedSafe, mineHit, frontierMoves) {
  let score = revealedSafe * cfg.scoring.safe_bonus + frontierMoves * cfg.scoring.frontier_bonus;
  if (mineHit) score -= cfg.scoring.mine_hit_penalty;
  if (!mineHit && revealedSafe >= cfg.reveal_goal) score += cfg.scoring.clear_bonus;
  return score;
}

export function playBoard(cfg, board, strategy) {
  const revealed = new Set();
  let mineHit = false;
  let frontierMoves = 0;
  const moves = [];
  const planned = chooseCells(board, revealed, strategy, cfg.reveal_goal + 4);
  for (const cell of planned) {
    if (revealed.has(cell)) continue;
    const clue = board.clues[cell];
    const frontier = [...revealed].some((seen) => Math.abs(Number(seen.split(",")[0]) - Number(cell.split(",")[0])) <= 1);
    moves.push({ cell, clue: board.mines.includes(cell) ? null : clue, result: board.mines.includes(cell) ? "mine" : "safe" });
    if (board.mines.includes(cell)) {
      mineHit = true;
      break;
    }
    if (frontier) frontierMoves += 1;
    revealed.add(cell);
    if (revealed.size >= cfg.reveal_goal) break;
  }
  return {
    solved: !mineHit && revealed.size >= cfg.reveal_goal,
    revealed_safe: revealed.size,
    mine_hit: mineHit,
    moves,
    score: boardScore(cfg, revealed.size, mineHit, frontierMoves),
    reason: mineHit ? "mine_hit" : (revealed.size >= cfg.reveal_goal ? "cleared_goal" : "stopped"),
  };
}

export function evaluateStrategy(cfg, strategy) {
  const rounds = cfg.boards.map((board, index) => ({
    round: index + 1,
    ...playBoard(cfg, board, strategy),
  }));
  const solved = rounds.filter((round) => round.solved).length;
  const total_revealed = rounds.reduce((sum, round) => sum + round.revealed_safe, 0);
  const score = rounds.reduce((sum, round) => sum + round.score, 0);
  return {
    status: "complete",
    end_reason: "submitted_strategy",
    score,
    solved,
    failed: rounds.length - solved,
    average_revealed: Math.round((total_revealed / rounds.length) * 100) / 100,
    rounds,
  };
}
