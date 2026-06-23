import { clone } from "../util/clone.mjs";
import { jitter, mulberry32 } from "../util/rng.mjs";

const HOURS = 24;

// Daily demand shape as a fraction of the level peak. Low overnight, a steep
// morning pickup, a midday plateau, and the evening peak at hour 19.
const DEMAND_SHAPE = [
  0.36, 0.34, 0.33, 0.33, 0.35, 0.40, 0.50, 0.64, 0.74, 0.82, 0.86, 0.88,
  0.88, 0.86, 0.84, 0.83, 0.86, 0.92, 0.98, 1.0, 0.95, 0.82, 0.62, 0.46,
];

// Solar availability as a fraction of capacity: zero overnight, midday peak.
const SOLAR_SHAPE = [
  0, 0, 0, 0, 0, 0, 0.12, 0.35, 0.6, 0.8, 0.95, 1.0,
  1.0, 0.95, 0.82, 0.62, 0.4, 0.18, 0.05, 0, 0, 0, 0, 0,
];

// Wind availability as a fraction of capacity: blows day and night, gustier.
const WIND_SHAPE = [
  0.5, 0.55, 0.6, 0.58, 0.5, 0.45, 0.4, 0.35, 0.3, 0.32, 0.35, 0.3,
  0.28, 0.3, 0.35, 0.42, 0.5, 0.55, 0.6, 0.62, 0.58, 0.55, 0.52, 0.5,
];

const SHAPES = { solar: SOLAR_SHAPE, wind: WIND_SHAPE };

const LEVELS = {
  1: {
    level: 1,
    name: "Island Microgrid",
    peak_demand: 126,
    demand_jitter: 3,
    energy_price: 70,
    voll: 600,
    spill_cost: 120,
    minimum_score: 92000,
    generators: [
      { id: "solar", label: "Solar Farm", kind: "renewable", profile: "solar", capacity: 40, cost: 0, ramp_up: 40, init_output: 0 },
      { id: "coal", label: "Coal Baseload", kind: "thermal", capacity: 70, cost: 18, ramp_up: 10, init_output: 45 },
      { id: "gas_peaker", label: "Gas Peaker", kind: "thermal", capacity: 80, cost: 80, ramp_up: 80, init_output: 0 },
    ],
  },
  2: {
    level: 2,
    name: "Regional Balancing Area",
    peak_demand: 200,
    demand_jitter: 4,
    energy_price: 72,
    voll: 650,
    spill_cost: 120,
    minimum_score: 174000,
    generators: [
      { id: "solar", label: "Solar Farm", kind: "renewable", profile: "solar", capacity: 50, cost: 0, ramp_up: 50, init_output: 0 },
      { id: "wind", label: "Wind Fleet", kind: "renewable", profile: "wind", capacity: 40, cost: 0, ramp_up: 40, init_output: 18 },
      { id: "nuclear", label: "Nuclear Baseload", kind: "thermal", capacity: 90, cost: 16, ramp_up: 12, init_output: 60 },
      { id: "ccgt", label: "Combined Cycle Gas", kind: "thermal", capacity: 60, cost: 35, ramp_up: 30, init_output: 10 },
      { id: "gas_peaker", label: "Gas Peaker", kind: "thermal", capacity: 80, cost: 82, ramp_up: 80, init_output: 0 },
    ],
  },
  3: {
    level: 3,
    name: "National Grid Day",
    peak_demand: 300,
    demand_jitter: 5,
    energy_price: 74,
    voll: 700,
    spill_cost: 120,
    minimum_score: 272000,
    generators: [
      { id: "solar", label: "Solar Fleet", kind: "renewable", profile: "solar", capacity: 60, cost: 0, ramp_up: 60, init_output: 0 },
      { id: "wind", label: "Wind Fleet", kind: "renewable", profile: "wind", capacity: 50, cost: 0, ramp_up: 50, init_output: 22 },
      { id: "nuclear", label: "Nuclear Baseload", kind: "thermal", capacity: 100, cost: 15, ramp_up: 12, init_output: 70 },
      { id: "coal", label: "Coal Baseload", kind: "thermal", capacity: 80, cost: 20, ramp_up: 10, init_output: 50 },
      { id: "ccgt", label: "Combined Cycle Gas", kind: "thermal", capacity: 70, cost: 38, ramp_up: 35, init_output: 10 },
      { id: "gas_peaker", label: "Gas Peaker", kind: "thermal", capacity: 90, cost: 85, ramp_up: 90, init_output: 0 },
    ],
  },
};

function buildDemand(cfg, rng) {
  return DEMAND_SHAPE.map((fraction) => {
    const base = Math.round(cfg.peak_demand * fraction);
    return Math.max(1, base + jitter(rng, cfg.demand_jitter));
  });
}

function buildAvailability(generator, rng) {
  const shape = SHAPES[generator.profile];
  if (!shape) throw new Error(`unknown renewable profile ${generator.profile}`);
  return shape.map((fraction) => {
    const base = Math.round(generator.capacity * fraction);
    if (base === 0) return 0;
    const value = base + jitter(rng, 2);
    return Math.max(0, Math.min(generator.capacity, value));
  });
}

export function levelConfig(level, seed = 0) {
  const base = LEVELS[Number(level)];
  if (!base) throw new Error(`unknown Power Dispatch level ${level}`);
  const cfg = clone(base);
  cfg.horizon_hours = HOURS;
  const rng = mulberry32((Number(seed) + Number(level) * 1009) >>> 0);
  cfg.demand = buildDemand(cfg, rng);
  for (const generator of cfg.generators) {
    if (generator.kind === "renewable") {
      generator.availability = buildAvailability(generator, rng);
    } else {
      generator.availability = null;
    }
  }
  return cfg;
}
