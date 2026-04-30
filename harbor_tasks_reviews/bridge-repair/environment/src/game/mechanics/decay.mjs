import { clamp } from "../../util/math.mjs";
import { addReport } from "./events.mjs";

export function applyDecay(game) {
  if (game.turn > 0 && game.turn % game.cfg.decayEvery !== 0) return;
  for (const bridge of game.bridges) {
    const extra = bridge.quality < 45 ? 1 : 0;
    bridge.quality = clamp(bridge.quality - game.cfg.decayAmount - extra, 0, 100);
  }
  addReport(game, { event: "decay", amount: game.cfg.decayAmount });
}
