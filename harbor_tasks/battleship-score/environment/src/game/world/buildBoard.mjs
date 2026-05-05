import { combineSeeds, hashString, Random } from "../../util/rng.mjs";
import { fleetForLevel } from "./ships.mjs";
import { buildBaseSequence, buildHeatmap } from "./heatmap.mjs";

export function buildBoard(seed, levelCfg) {
  const combined = combineSeeds(seed, hashString(`battleship-score:${levelCfg.level}`));
  const rng = new Random(combined);
  const { heatmap, peaks } = buildHeatmap(rng, levelCfg);
  const baseSequence = buildBaseSequence(
    rng,
    heatmap,
    levelCfg.horizon_shots,
    levelCfg.width,
    levelCfg.height,
  );
  const fleet = fleetForLevel(levelCfg.level);
  return {
    width: levelCfg.width,
    height: levelCfg.height,
    heatmap,
    peaks,
    baseSequence,
    fleet,
  };
}
