import { mulberry32 } from "../util/rng.mjs";

function roundMw(value) {
  return Math.round(value * 10) / 10;
}

function buildProfile(length, base, amplitude, rng) {
  const profile = [];
  for (let index = 0; index < length; index += 1) {
    const wave = Math.sin((index / length) * Math.PI * 2) * amplitude;
    const jitter = (rng() - 0.5) * amplitude * 0.35;
    profile.push(roundMw(Math.max(0, base + wave + jitter)));
  }
  return profile;
}

export function buildPublicProfiles(cfg, seed) {
  const rng = mulberry32(Number(seed) + cfg.level * 7919);
  const load = buildProfile(cfg.intervals, cfg.load_base_mw, cfg.load_swing_mw, rng);
  const wind = buildProfile(cfg.intervals, cfg.wind_base_mw, cfg.wind_swing_mw, rng);
  const solar = buildProfile(cfg.intervals, cfg.solar_base_mw, cfg.solar_swing_mw, rng);
  return { load_forecast_mw: load, wind_forecast_mw: wind, solar_forecast_mw: solar };
}

export function buildScenarios(cfg, seed) {
  const rng = mulberry32(Number(seed) * 31 + cfg.level * 104729);
  const scenarios = [];
  for (let scenarioIndex = 0; scenarioIndex < cfg.scenarios; scenarioIndex += 1) {
    const intervals = [];
    for (let intervalIndex = 0; intervalIndex < cfg.intervals; intervalIndex += 1) {
      const loadNoise = (rng() - 0.5) * cfg.load_noise_mw;
      const windError = (rng() - 0.5) * 2 * cfg.forecast_error_scale;
      const solarError = (rng() - 0.5) * 2 * cfg.forecast_error_scale;
      const loadMw = roundMw(cfg.load_forecast_mw[intervalIndex] + loadNoise);
      const windActual = roundMw(Math.max(0, cfg.wind_forecast_mw[intervalIndex] * (1 + windError)));
      const solarActual = roundMw(Math.max(0, cfg.solar_forecast_mw[intervalIndex] * (1 + solarError)));
      intervals.push({
        interval: intervalIndex + 1,
        load_mw: loadMw,
        wind_forecast_mw: cfg.wind_forecast_mw[intervalIndex],
        solar_forecast_mw: cfg.solar_forecast_mw[intervalIndex],
        wind_actual_mw: windActual,
        solar_actual_mw: solarActual,
      });
    }
    scenarios.push({ scenario: scenarioIndex + 1, intervals });
  }
  return scenarios;
}

export function publicGeneratorSummary(generators) {
  return generators.map((generator) => ({
    id: generator.id,
    type: generator.type,
    min_mw: generator.min_mw,
    max_mw: generator.max_mw,
    ramp_mw: generator.ramp_mw,
    marginal_cost: generator.marginal_cost,
  }));
}
