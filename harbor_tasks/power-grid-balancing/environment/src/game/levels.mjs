import { clone } from "../util/clone.mjs";
import { buildPublicProfiles, buildScenarios, publicGeneratorSummary } from "./grid.mjs";

const GENERATORS = [
  { id: "hydro", type: "hydro", min_mw: 4, max_mw: 28, ramp_mw: 12, marginal_cost: 2 },
  { id: "gas", type: "gas", min_mw: 6, max_mw: 34, ramp_mw: 18, marginal_cost: 5 },
  { id: "thermal", type: "thermal", min_mw: 8, max_mw: 40, ramp_mw: 10, marginal_cost: 9 },
];

const LEVELS = {
  1: {
    level: 1,
    name: "Valley Microgrid",
    intervals: 12,
    scenarios: 10,
    load_base_mw: 72,
    load_swing_mw: 14,
    wind_base_mw: 18,
    wind_swing_mw: 10,
    solar_base_mw: 12,
    solar_swing_mw: 8,
    load_noise_mw: 3,
    forecast_error_scale: 0.2,
    minimum_score: 370000,
    storage: { capacity_mwh: 36, max_charge_mw: 14, max_discharge_mw: 16, initial_mwh: 18, efficiency: 0.92 },
    scoring: {
      balance_bonus: 42,
      renewable_bonus: 6,
      hydro_bonus: 4,
      interval_clear_bonus: 75,
      thermal_cost: 11,
      gas_cost: 6,
      storage_cycle_cost: 2,
      shed_penalty: 210,
    },
  },
  2: {
    level: 2,
    name: "Regional Balancing",
    intervals: 24,
    scenarios: 12,
    load_base_mw: 96,
    load_swing_mw: 22,
    wind_base_mw: 26,
    wind_swing_mw: 16,
    solar_base_mw: 18,
    solar_swing_mw: 12,
    load_noise_mw: 5,
    forecast_error_scale: 0.26,
    minimum_score: 1100000,
    storage: { capacity_mwh: 58, max_charge_mw: 22, max_discharge_mw: 24, initial_mwh: 28, efficiency: 0.91 },
    scoring: {
      balance_bonus: 44,
      renewable_bonus: 7,
      hydro_bonus: 4,
      interval_clear_bonus: 82,
      thermal_cost: 12,
      gas_cost: 7,
      storage_cycle_cost: 3,
      shed_penalty: 235,
    },
  },
  3: {
    level: 3,
    name: "Storm Week Dispatch",
    intervals: 36,
    scenarios: 14,
    load_base_mw: 118,
    load_swing_mw: 30,
    wind_base_mw: 34,
    wind_swing_mw: 22,
    solar_base_mw: 22,
    solar_swing_mw: 16,
    load_noise_mw: 7,
    forecast_error_scale: 0.32,
    minimum_score: 2500000,
    storage: { capacity_mwh: 84, max_charge_mw: 30, max_discharge_mw: 32, initial_mwh: 40, efficiency: 0.9 },
    scoring: {
      balance_bonus: 46,
      renewable_bonus: 8,
      hydro_bonus: 5,
      interval_clear_bonus: 90,
      thermal_cost: 13,
      gas_cost: 8,
      storage_cycle_cost: 3,
      shed_penalty: 260,
    },
  },
};

export function levelConfig(level, seed = 0) {
  const base = LEVELS[Number(level)];
  if (!base) throw new Error(`unknown Power Grid Balancing level ${level}`);
  const cfg = clone(base);
  const profiles = buildPublicProfiles(cfg, Number(seed));
  cfg.load_forecast_mw = profiles.load_forecast_mw;
  cfg.wind_forecast_mw = profiles.wind_forecast_mw;
  cfg.solar_forecast_mw = profiles.solar_forecast_mw;
  cfg.generators = clone(GENERATORS);
  cfg.generator_summary = publicGeneratorSummary(cfg.generators);
  cfg.scenarios = buildScenarios(cfg, Number(seed));
  delete cfg.load_base_mw;
  delete cfg.load_swing_mw;
  delete cfg.wind_base_mw;
  delete cfg.wind_swing_mw;
  delete cfg.solar_base_mw;
  delete cfg.solar_swing_mw;
  return cfg;
}
