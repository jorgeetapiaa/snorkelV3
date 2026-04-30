import { clamp } from "../../util/math.mjs";

export function createBridges(rng, cfg, world) {
  const bridges = world.bridges.map((bridge, index) => {
    let quality = rng.int(cfg.initialQuality[0], cfg.initialQuality[1]);
    if (index < cfg.lowQualityCount) {
      quality = rng.int(24, 45);
    }
    return {
      ...bridge,
      quality: clamp(quality, 0, 100),
      lastInspection: null,
      activeRepair: null,
      completedRepairs: 0,
    };
  });
  return bridges.sort((a, b) => a.node_id.localeCompare(b.node_id));
}
