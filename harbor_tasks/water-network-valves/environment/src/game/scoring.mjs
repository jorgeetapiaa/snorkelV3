import { dispatchInterval } from "./flow.mjs";

function intervalScore(cfg, dispatch) {
  const scoring = cfg.scoring;
  let score = dispatch.served_gpm * scoring.delivery_bonus;
  score += dispatch.natural_gpm * scoring.intake_bonus;
  score += dispatch.primary_gpm * scoring.primary_bonus;
  score -= dispatch.booster_gpm * scoring.booster_cost;
  score -= dispatch.backup_gpm * scoring.backup_cost;
  score -= (dispatch.tank_fill_gpm + dispatch.tank_drain_gpm) * scoring.tank_cycle_cost;
  score -= dispatch.shortfall_gpm * scoring.shortfall_penalty;
  if (dispatch.low_pressure) score -= scoring.low_pressure_penalty;
  if (dispatch.high_pressure) score -= scoring.high_pressure_penalty;
  if (!dispatch.low_pressure && !dispatch.high_pressure && dispatch.shortfall_gpm <= 0.01) {
    score += scoring.interval_clear_bonus;
  }
  return Math.round(score);
}

export function playScenario(cfg, scenario, strategy) {
  let tank = cfg.tank.initial_gal;
  const intervals = [];
  let score = 0;
  let cleared = 0;
  let shortfallTotal = 0;
  let pressureFailures = 0;

  for (let index = 0; index < scenario.intervals.length; index += 1) {
    const interval = scenario.intervals[index];
    const dispatch = dispatchInterval(cfg, interval, tank, strategy, index);
    tank = dispatch.tank_gal;
    const intervalPoints = intervalScore(cfg, dispatch);
    score += intervalPoints;
    if (!dispatch.low_pressure && !dispatch.high_pressure && dispatch.shortfall_gpm <= 0.01) cleared += 1;
    shortfallTotal += dispatch.shortfall_gpm;
    if (dispatch.low_pressure || dispatch.high_pressure) pressureFailures += 1;
    intervals.push({
      interval: interval.interval,
      demand_gpm: interval.demand_gpm,
      served_gpm: dispatch.served_gpm,
      natural_gpm: dispatch.natural_gpm,
      primary_gpm: dispatch.primary_gpm,
      booster_gpm: dispatch.booster_gpm,
      backup_gpm: dispatch.backup_gpm,
      shortfall_gpm: dispatch.shortfall_gpm,
      pressure_ratio: dispatch.pressure_ratio,
      low_pressure: dispatch.low_pressure,
      high_pressure: dispatch.high_pressure,
      tank_gal: Math.round(dispatch.tank_gal * 10) / 10,
      score: intervalPoints,
    });
  }

  return {
    scenario: scenario.scenario,
    solved: pressureFailures === 0 && shortfallTotal <= 0.01,
    cleared_intervals: cleared,
    shortfall_gpm: Math.round(shortfallTotal * 10) / 10,
    pressure_failures: pressureFailures,
    score,
    intervals,
  };
}

export function evaluateStrategy(cfg, strategy) {
  const scenarios = cfg.scenarios.map((scenario) => ({
    ...playScenario(cfg, scenario, strategy),
  }));
  const cleared = scenarios.filter((scenario) => scenario.solved).length;
  const score = scenarios.reduce((sum, scenario) => sum + scenario.score, 0);
  const shortfall = scenarios.reduce((sum, scenario) => sum + scenario.shortfall_gpm, 0);
  const pressureFailures = scenarios.reduce((sum, scenario) => sum + scenario.pressure_failures, 0);
  return {
    status: "complete",
    end_reason: "submitted_strategy",
    score,
    cleared,
    failed: scenarios.length - cleared,
    total_shortfall_gpm: Math.round(shortfall * 10) / 10,
    total_pressure_failures: pressureFailures,
    scenarios,
  };
}
