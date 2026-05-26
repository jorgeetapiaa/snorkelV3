import { clone } from "../util/clone.mjs";
import { buildBoard, allCells } from "./board.mjs";

const LEVELS = {
  1: {
    level: 1,
    name: "Starter Grid",
    width: 6,
    height: 6,
    mine_count: 6,
    rounds: 16,
    reveal_goal: 12,
    minimum_score: 5100,
    scoring: { safe_bonus: 18, zero_bonus: 12, frontier_bonus: 4, clear_bonus: 95, mine_hit_penalty: 85 },
  },
  2: {
    level: 2,
    name: "Flag Line",
    width: 8,
    height: 8,
    mine_count: 12,
    rounds: 20,
    reveal_goal: 18,
    minimum_score: 10400,
    scoring: { safe_bonus: 20, zero_bonus: 14, frontier_bonus: 5, clear_bonus: 130, mine_hit_penalty: 125 },
  },
  3: {
    level: 3,
    name: "Expert Sweep",
    width: 10,
    height: 10,
    mine_count: 18,
    rounds: 24,
    reveal_goal: 25,
    minimum_score: 18000,
    scoring: { safe_bonus: 22, zero_bonus: 16, frontier_bonus: 6, clear_bonus: 165, mine_hit_penalty: 160 },
  },
};

export function levelConfig(level, seed = 0) {
  const base = LEVELS[Number(level)];
  if (!base) throw new Error(`unknown Minesweeper Score level ${level}`);
  const cfg = clone(base);
  cfg.allowed_cells = allCells(cfg.width, cfg.height);
  cfg.boards = Array.from({ length: cfg.rounds }, (_, index) => (
    buildBoard(cfg.width, cfg.height, cfg.mine_count, Number(seed) + cfg.level * 1009 + index * 7919)
  ));
  return cfg;
}
