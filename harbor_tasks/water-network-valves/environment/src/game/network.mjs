import { mulberry32 } from "../util/rng.mjs";

function roundGpm(value) {
  return Math.round(value * 10) / 10;
}

function buildProfile(length, base, amplitude, rng) {
  const profile = [];
  for (let index = 0; index < length; index += 1) {
    const wave = Math.sin((index / length) * Math.PI * 2) * amplitude;
    const jitter = (rng() - 0.5) * amplitude * 0.35;
    profile.push(roundGpm(Math.max(0, base + wave + jitter)));
  }
  return profile;
}

export function buildPublicProfiles(cfg, seed) {
  const rng = mulberry32(Number(seed) + cfg.level * 7919);
  const demand = buildProfile(cfg.intervals, cfg.demand_base_gpm, cfg.demand_swing_gpm, rng);
  const intake = buildProfile(cfg.intervals, cfg.intake_base_gpm, cfg.intake_swing_gpm, rng);
  const recycle = buildProfile(cfg.intervals, cfg.recycle_base_gpm, cfg.recycle_swing_gpm, rng);
  return { demand_forecast_gpm: demand, intake_forecast_gpm: intake, recycle_forecast_gpm: recycle };
}

export function buildScenarios(cfg, seed) {
  const rng = mulberry32(Number(seed) * 31 + cfg.level * 104729);
  const scenarios = [];
  for (let scenarioIndex = 0; scenarioIndex < cfg.scenarios; scenarioIndex += 1) {
    const intervals = [];
    for (let intervalIndex = 0; intervalIndex < cfg.intervals; intervalIndex += 1) {
      const demandNoise = (rng() - 0.5) * cfg.demand_noise_gpm;
      const intakeError = (rng() - 0.5) * 2 * cfg.forecast_error_scale;
      const recycleError = (rng() - 0.5) * 2 * cfg.forecast_error_scale;
      const demandGpm = roundGpm(cfg.demand_forecast_gpm[intervalIndex] + demandNoise);
      const intakeActual = roundGpm(Math.max(0, cfg.intake_forecast_gpm[intervalIndex] * (1 + intakeError)));
      const recycleActual = roundGpm(Math.max(0, cfg.recycle_forecast_gpm[intervalIndex] * (1 + recycleError)));
      intervals.push({
        interval: intervalIndex + 1,
        demand_gpm: demandGpm,
        intake_forecast_gpm: cfg.intake_forecast_gpm[intervalIndex],
        recycle_forecast_gpm: cfg.recycle_forecast_gpm[intervalIndex],
        intake_actual_gpm: intakeActual,
        recycle_actual_gpm: recycleActual,
      });
    }
    scenarios.push({ scenario: scenarioIndex + 1, intervals });
  }
  return scenarios;
}

export function publicPumpSummary(pumps) {
  return pumps.map((pump) => ({
    id: pump.id,
    type: pump.type,
    min_gpm: pump.min_gpm,
    max_gpm: pump.max_gpm,
    ramp_gpm: pump.ramp_gpm,
    operating_cost: pump.operating_cost,
  }));
}

export function publicValveSummary(valves) {
  return valves.map((valve) => ({
    id: valve.id,
    district: valve.district,
    min_open: valve.min_open,
    max_open: valve.max_open,
  }));
}
