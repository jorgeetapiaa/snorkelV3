import { sum } from "../../util/math.mjs";

export function regionHealth(game) {
  return game.world.regions.map((region) => {
    const bridges = game.bridges.filter((bridge) => bridge.region_id === region.id);
    const average = bridges.length ? sum(bridges.map((bridge) => bridge.quality)) / bridges.length : 100;
    return {
      id: region.id,
      name: region.name,
      bridge_count: bridges.length,
      aggregate_health: Math.round(average),
      warning: average < 45 ? "critical" : average < 62 ? "poor" : average < 78 ? "fair" : "good",
    };
  });
}
