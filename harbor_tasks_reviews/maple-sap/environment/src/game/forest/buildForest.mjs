import { buildGroves } from "./groves.mjs";
import { placeTrees } from "./placeTrees.mjs";

export function buildForest(rng, config) {
  const camp = { x: Math.floor(config.width / 2), y: Math.floor(config.height / 2) };
  const groves = buildGroves(rng, config, camp);
  const forest = placeTrees(rng, config, camp, groves);
  return { camp, groves, ...forest };
}
