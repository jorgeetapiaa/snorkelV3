export function levelConfig(level) {
  const configs = {
    1: {
      level: 1,
      width: 8,
      height: 8,
      horizon_shots: 56,
      hunt_followup_count: 4,
      heatmap_peak_count: 2,
      heatmap_peak_sigma: 2.2,
      heatmap_noise_floor: 0.06,
    },
    2: {
      level: 2,
      width: 10,
      height: 10,
      horizon_shots: 88,
      hunt_followup_count: 6,
      heatmap_peak_count: 3,
      heatmap_peak_sigma: 2.4,
      heatmap_noise_floor: 0.07,
    },
    3: {
      level: 3,
      width: 12,
      height: 12,
      horizon_shots: 128,
      hunt_followup_count: 8,
      heatmap_peak_count: 4,
      heatmap_peak_sigma: 2.6,
      heatmap_noise_floor: 0.08,
    },
  };
  return configs[level] ?? configs[1];
}

export const SCORING_RULES = Object.freeze({
  hit_penalty: 100,
  sink_penalty: 1500,
  alive_ship_bonus: 2000,
  untouched_cell_bonus_per_round: 5,
});

export const HUNT_PRIORITY = Object.freeze(["north", "east", "south", "west"]);

export const HUNT_VECTORS = Object.freeze({
  north: [-1, 0],
  east: [0, 1],
  south: [1, 0],
  west: [0, -1],
});
