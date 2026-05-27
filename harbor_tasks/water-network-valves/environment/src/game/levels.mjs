import { clone } from "../util/clone.mjs";
import { buildPublicProfiles, buildScenarios, publicPumpSummary, publicValveSummary } from "./network.mjs";

const PUMPS = [
  { id: "primary", type: "primary", min_gpm: 4, max_gpm: 28, ramp_gpm: 12, operating_cost: 2 },
  { id: "booster", type: "booster", min_gpm: 6, max_gpm: 34, ramp_gpm: 18, operating_cost: 5 },
  { id: "backup", type: "backup", min_gpm: 8, max_gpm: 40, ramp_gpm: 10, operating_cost: 9 },
];

const VALVES = [
  { id: "north_main", district: "north", min_open: 0.15, max_open: 1.0 },
  { id: "south_main", district: "south", min_open: 0.15, max_open: 1.0 },
  { id: "east_feeder", district: "east", min_open: 0.1, max_open: 0.85 },
];

const LEVELS = {
  1: {
    level: 1,
    name: "Creek District",
    intervals: 12,
    scenarios: 10,
    demand_base_gpm: 68,
    demand_swing_gpm: 12,
    intake_base_gpm: 16,
    intake_swing_gpm: 9,
    recycle_base_gpm: 11,
    recycle_swing_gpm: 7,
    demand_noise_gpm: 3,
    forecast_error_scale: 0.2,
    minimum_score: 5100,
    tank: { capacity_gal: 3400, max_fill_gpm: 14, max_drain_gpm: 16, initial_gal: 1700, efficiency: 0.92 },
    pressure: { min_ratio: 0.88, max_ratio: 1.12, surge_tolerance: 0.06 },
    scoring: {
      delivery_bonus: 40,
      intake_bonus: 6,
      primary_bonus: 4,
      interval_clear_bonus: 72,
      booster_cost: 6,
      backup_cost: 11,
      tank_cycle_cost: 2,
      shortfall_penalty: 205,
      low_pressure_penalty: 180,
      high_pressure_penalty: 160,
    },
  },
  2: {
    level: 2,
    name: "Metro Ring",
    intervals: 24,
    scenarios: 12,
    demand_base_gpm: 92,
    demand_swing_gpm: 20,
    intake_base_gpm: 24,
    intake_swing_gpm: 14,
    recycle_base_gpm: 16,
    recycle_swing_gpm: 11,
    demand_noise_gpm: 5,
    forecast_error_scale: 0.26,
    minimum_score: 11600,
    tank: { capacity_gal: 5400, max_fill_gpm: 22, max_drain_gpm: 24, initial_gal: 2600, efficiency: 0.91 },
    pressure: { min_ratio: 0.87, max_ratio: 1.14, surge_tolerance: 0.05 },
    scoring: {
      delivery_bonus: 42,
      intake_bonus: 7,
      primary_bonus: 4,
      interval_clear_bonus: 78,
      booster_cost: 7,
      backup_cost: 12,
      tank_cycle_cost: 3,
      shortfall_penalty: 230,
      low_pressure_penalty: 195,
      high_pressure_penalty: 175,
    },
  },
  3: {
    level: 3,
    name: "Highland Week",
    intervals: 36,
    scenarios: 14,
    demand_base_gpm: 112,
    demand_swing_gpm: 28,
    intake_base_gpm: 30,
    intake_swing_gpm: 20,
    recycle_base_gpm: 20,
    recycle_swing_gpm: 14,
    demand_noise_gpm: 7,
    forecast_error_scale: 0.32,
    minimum_score: 19400,
    tank: { capacity_gal: 7800, max_fill_gpm: 30, max_drain_gpm: 32, initial_gal: 3600, efficiency: 0.9 },
    pressure: { min_ratio: 0.86, max_ratio: 1.15, surge_tolerance: 0.045 },
    scoring: {
      delivery_bonus: 44,
      intake_bonus: 8,
      primary_bonus: 5,
      interval_clear_bonus: 86,
      booster_cost: 8,
      backup_cost: 13,
      tank_cycle_cost: 3,
      shortfall_penalty: 255,
      low_pressure_penalty: 210,
      high_pressure_penalty: 190,
    },
  },
};

export function levelConfig(level, seed = 0) {
  const base = LEVELS[Number(level)];
  if (!base) throw new Error(`unknown Water Network Valves level ${level}`);
  const cfg = clone(base);
  const profiles = buildPublicProfiles(cfg, Number(seed));
  cfg.demand_forecast_gpm = profiles.demand_forecast_gpm;
  cfg.intake_forecast_gpm = profiles.intake_forecast_gpm;
  cfg.recycle_forecast_gpm = profiles.recycle_forecast_gpm;
  cfg.pumps = clone(PUMPS);
  cfg.valves = clone(VALVES);
  cfg.pump_summary = publicPumpSummary(cfg.pumps);
  cfg.valve_summary = publicValveSummary(cfg.valves);
  cfg.scenarios = buildScenarios(cfg, Number(seed));
  delete cfg.demand_base_gpm;
  delete cfg.demand_swing_gpm;
  delete cfg.intake_base_gpm;
  delete cfg.intake_swing_gpm;
  delete cfg.recycle_base_gpm;
  delete cfg.recycle_swing_gpm;
  return cfg;
}
