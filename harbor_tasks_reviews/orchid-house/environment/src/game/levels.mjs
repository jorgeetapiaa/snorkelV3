export const LEVEL_SPECS = {
  1: {
    level: 1,
    horizon: 96,
    catalogSize: 24,
    familyCount: 5,
    valueScale: 1,
    maxActionsPerTurn: 7,
    startingCash: 4200,
    repricingCost: 12,
    moveCost: 2,
    sharePenalty: 0.55,
    phaseLength: 12,
    zoneTemplates: [
      { zone_id: "mist-east", label: "Mist East", capacity: 8, climate_bias: { water: 1, fertilizer: 0, light: -1 } },
      { zone_id: "glass-south", label: "Glass South", capacity: 8, climate_bias: { water: -1, fertilizer: 0, light: 1 } },
      { zone_id: "warm-rack", label: "Warm Rack", capacity: 7, climate_bias: { water: 0, fertilizer: 1, light: 1 } },
      { zone_id: "shade-bench", label: "Shade Bench", capacity: 7, climate_bias: { water: 1, fertilizer: -1, light: -2 } },
    ],
  },
  2: {
    level: 2,
    horizon: 144,
    catalogSize: 72,
    familyCount: 8,
    valueScale: 1.3,
    maxActionsPerTurn: 10,
    startingCash: 11800,
    repricingCost: 18,
    moveCost: 3,
    sharePenalty: 0.9,
    phaseLength: 15,
    zoneTemplates: [
      { zone_id: "mist-east", label: "Mist East", capacity: 10, climate_bias: { water: 1, fertilizer: 0, light: -1 } },
      { zone_id: "glass-south", label: "Glass South", capacity: 10, climate_bias: { water: -1, fertilizer: 0, light: 1 } },
      { zone_id: "warm-rack", label: "Warm Rack", capacity: 10, climate_bias: { water: 0, fertilizer: 1, light: 1 } },
      { zone_id: "shade-bench", label: "Shade Bench", capacity: 9, climate_bias: { water: 1, fertilizer: -1, light: -2 } },
      { zone_id: "cool-wall", label: "Cool Wall", capacity: 9, climate_bias: { water: 1, fertilizer: 0, light: 0 } },
      { zone_id: "display-front", label: "Display Front", capacity: 10, climate_bias: { water: 0, fertilizer: 0, light: 1 } },
    ],
  },
  3: {
    level: 3,
    horizon: 240,
    catalogSize: 180,
    familyCount: 10,
    valueScale: 1.65,
    maxActionsPerTurn: 14,
    startingCash: 42000,
    repricingCost: 24,
    moveCost: 4,
    sharePenalty: 1.2,
    phaseLength: 18,
    zoneTemplates: [
      { zone_id: "mist-east", label: "Mist East", capacity: 12, climate_bias: { water: 1, fertilizer: 0, light: -1 } },
      { zone_id: "glass-south", label: "Glass South", capacity: 12, climate_bias: { water: -1, fertilizer: 0, light: 1 } },
      { zone_id: "warm-rack", label: "Warm Rack", capacity: 12, climate_bias: { water: 0, fertilizer: 1, light: 1 } },
      { zone_id: "shade-bench", label: "Shade Bench", capacity: 11, climate_bias: { water: 1, fertilizer: -1, light: -2 } },
      { zone_id: "cool-wall", label: "Cool Wall", capacity: 11, climate_bias: { water: 1, fertilizer: 0, light: 0 } },
      { zone_id: "display-front", label: "Display Front", capacity: 12, climate_bias: { water: 0, fertilizer: 0, light: 1 } },
      { zone_id: "collector-aisle", label: "Collector Aisle", capacity: 12, climate_bias: { water: 0, fertilizer: 1, light: 0 } },
      { zone_id: "north-lantern", label: "North Lantern", capacity: 11, climate_bias: { water: 1, fertilizer: 0, light: -1 } },
    ],
  },
};

export function getLevelSpec(level) {
  const spec = LEVEL_SPECS[level];
  if (!spec) {
    throw new Error(`Unsupported level: ${level}`);
  }
  return spec;
}
