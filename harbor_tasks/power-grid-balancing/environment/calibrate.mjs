import { PowerGridBalancingGame } from "./src/game/index.mjs";

function candidateStrategiesL1(intervals) {
  const weightSets = [
    { forecast_trust: 0.55, renewable_priority: 38, hydro_bias: 18, gas_bias: 14, thermal_bias: 2, storage_charge_bias: 14, storage_discharge_bias: 22, reserve_bias: 8 },
    { forecast_trust: 0.68, renewable_priority: 32, hydro_bias: 14, gas_bias: 10, thermal_bias: 4, storage_charge_bias: 10, storage_discharge_bias: 18, reserve_bias: 14 },
    { forecast_trust: 0.78, renewable_priority: 26, hydro_bias: 12, gas_bias: 8, thermal_bias: 5, storage_charge_bias: 8, storage_discharge_bias: 14, reserve_bias: 20 },
    { forecast_trust: 0.82, renewable_priority: 22, hydro_bias: 10, gas_bias: 6, thermal_bias: 6, storage_charge_bias: 6, storage_discharge_bias: 12, reserve_bias: 24 },
    { forecast_trust: 0.62, renewable_priority: 34, hydro_bias: 16, gas_bias: 12, thermal_bias: 3, storage_charge_bias: 12, storage_discharge_bias: 16, reserve_bias: 12 },
    { forecast_trust: 0.74, renewable_priority: 30, hydro_bias: 15, gas_bias: 9, thermal_bias: 4, storage_charge_bias: 9, storage_discharge_bias: 20, reserve_bias: 16 },
  ];
  const marginSets = [
    [],
    [0.06],
    [0.1],
    [0.12, 0.08],
    [0.14, 0.1, 0.08],
    Array.from({ length: Math.min(4, intervals) }, () => 0.09),
    Array.from({ length: Math.min(6, intervals) }, (_, index) => Math.max(0.05, 0.14 - index * 0.01)),
  ];
  const out = [];
  for (const weights of weightSets) {
    for (const reserve_margins of marginSets) out.push({ reserve_margins, weights });
  }
  return out;
}

function candidateStrategiesL2(intervals) {
  const weightSets = [
    { forecast_trust: 0.5, renewable_priority: 42, hydro_bias: 20, gas_bias: 16, thermal_bias: 2, storage_charge_bias: 16, storage_discharge_bias: 24, reserve_bias: 6 },
    { forecast_trust: 0.6, renewable_priority: 36, hydro_bias: 18, gas_bias: 14, thermal_bias: 3, storage_charge_bias: 14, storage_discharge_bias: 22, reserve_bias: 10 },
    { forecast_trust: 0.7, renewable_priority: 32, hydro_bias: 16, gas_bias: 12, thermal_bias: 4, storage_charge_bias: 12, storage_discharge_bias: 20, reserve_bias: 14 },
    { forecast_trust: 0.76, renewable_priority: 28, hydro_bias: 14, gas_bias: 10, thermal_bias: 5, storage_charge_bias: 10, storage_discharge_bias: 18, reserve_bias: 18 },
    { forecast_trust: 0.84, renewable_priority: 24, hydro_bias: 12, gas_bias: 8, thermal_bias: 6, storage_charge_bias: 8, storage_discharge_bias: 14, reserve_bias: 22 },
    { forecast_trust: 0.66, renewable_priority: 34, hydro_bias: 17, gas_bias: 13, thermal_bias: 3, storage_charge_bias: 13, storage_discharge_bias: 21, reserve_bias: 12 },
    { forecast_trust: 0.58, renewable_priority: 40, hydro_bias: 19, gas_bias: 15, thermal_bias: 2, storage_charge_bias: 15, storage_discharge_bias: 23, reserve_bias: 8 },
  ];
  const marginSets = [
    [],
    [0.05],
    [0.08],
    [0.1, 0.07],
    [0.12, 0.09, 0.06],
    Array.from({ length: Math.min(6, intervals) }, () => 0.08),
    Array.from({ length: Math.min(8, intervals) }, (_, index) => Math.max(0.04, 0.13 - index * 0.008)),
  ];
  const out = [];
  for (const weights of weightSets) {
    for (const reserve_margins of marginSets) out.push({ reserve_margins, weights });
  }
  return out;
}

function candidateStrategiesL3(intervals) {
  const weightSets = [
    { forecast_trust: 0.48, renewable_priority: 44, hydro_bias: 22, gas_bias: 18, thermal_bias: 2, storage_charge_bias: 18, storage_discharge_bias: 26, reserve_bias: 5 },
    { forecast_trust: 0.56, renewable_priority: 40, hydro_bias: 20, gas_bias: 16, thermal_bias: 2, storage_charge_bias: 16, storage_discharge_bias: 24, reserve_bias: 8 },
    { forecast_trust: 0.64, renewable_priority: 36, hydro_bias: 18, gas_bias: 14, thermal_bias: 3, storage_charge_bias: 14, storage_discharge_bias: 22, reserve_bias: 11 },
    { forecast_trust: 0.72, renewable_priority: 32, hydro_bias: 16, gas_bias: 12, thermal_bias: 4, storage_charge_bias: 12, storage_discharge_bias: 20, reserve_bias: 15 },
    { forecast_trust: 0.78, renewable_priority: 28, hydro_bias: 14, gas_bias: 10, thermal_bias: 5, storage_charge_bias: 10, storage_discharge_bias: 18, reserve_bias: 19 },
    { forecast_trust: 0.86, renewable_priority: 24, hydro_bias: 12, gas_bias: 8, thermal_bias: 6, storage_charge_bias: 8, storage_discharge_bias: 14, reserve_bias: 23 },
    { forecast_trust: 0.68, renewable_priority: 34, hydro_bias: 17, gas_bias: 13, thermal_bias: 3, storage_charge_bias: 13, storage_discharge_bias: 21, reserve_bias: 13 },
    { forecast_trust: 0.52, renewable_priority: 42, hydro_bias: 21, gas_bias: 17, thermal_bias: 2, storage_charge_bias: 17, storage_discharge_bias: 25, reserve_bias: 7 },
  ];
  const marginSets = [
    [],
    [0.04],
    [0.07],
    [0.09, 0.06],
    [0.11, 0.08, 0.05],
    Array.from({ length: Math.min(8, intervals) }, () => 0.07),
    Array.from({ length: Math.min(12, intervals) }, (_, index) => Math.max(0.03, 0.12 - index * 0.006)),
  ];
  const out = [];
  for (const weights of weightSets) {
    for (const reserve_margins of marginSets) out.push({ reserve_margins, weights });
  }
  return out;
}

function bestScore(level, seed, candidates) {
  const intervals = new PowerGridBalancingGame(seed, level, () => ({})).config.intervals;
  let best = -Infinity;
  for (const strategy of candidates(intervals)) {
    try {
      const score = new PowerGridBalancingGame(seed, level, () => ({})).submitPlan({ strategy }).score;
      if (score > best) best = score;
    } catch {
      // ignore invalid
    }
  }
  return best;
}

const levels = [
  [1, [8101, 8102, 8103, 8104], candidateStrategiesL1],
  [2, [8201, 8202, 8203, 8204], candidateStrategiesL2],
  [3, [8301, 8302, 8303, 8304], candidateStrategiesL3],
];

for (const [level, seeds, candidates] of levels) {
  const scores = seeds.map((seed) => bestScore(level, seed, candidates));
  console.log(`Level ${level}:`, Object.fromEntries(seeds.map((seed, index) => [seed, scores[index]])));
  console.log(`Level ${level} min=${Math.min(...scores)} suggested_threshold=${Math.floor(Math.min(...scores) * 0.92)}`);
}
