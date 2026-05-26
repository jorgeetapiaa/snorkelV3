import { dispatchInterval } from "./dispatch.mjs";

function intervalScore(cfg, dispatch) {
  const scoring = cfg.scoring;
  let score = dispatch.served_mw * scoring.balance_bonus;
  score += dispatch.renewable_mw * scoring.renewable_bonus;
  score += dispatch.hydro_mw * scoring.hydro_bonus;
  score -= dispatch.thermal_mw * scoring.thermal_cost;
  score -= dispatch.gas_mw * scoring.gas_cost;
  score -= (dispatch.storage_charge_mw + dispatch.storage_discharge_mw) * scoring.storage_cycle_cost;
  score -= dispatch.shed_mw * scoring.shed_penalty;
  if (dispatch.shed_mw <= 0.01) score += scoring.interval_clear_bonus;
  return Math.round(score);
}

export function playScenario(cfg, scenario, strategy) {
  let storage = cfg.storage.initial_mwh;
  const intervals = [];
  let score = 0;
  let cleared = 0;
  let shedTotal = 0;

  for (let index = 0; index < scenario.intervals.length; index += 1) {
    const interval = scenario.intervals[index];
    const dispatch = dispatchInterval(cfg, interval, storage, strategy, index);
    storage = dispatch.storage_mwh;
    const intervalPoints = intervalScore(cfg, dispatch);
    score += intervalPoints;
    if (dispatch.shed_mw <= 0.01) cleared += 1;
    shedTotal += dispatch.shed_mw;
    intervals.push({
      interval: interval.interval,
      load_mw: interval.load_mw,
      served_mw: dispatch.served_mw,
      renewable_mw: dispatch.renewable_mw,
      hydro_mw: dispatch.hydro_mw,
      gas_mw: dispatch.gas_mw,
      thermal_mw: dispatch.thermal_mw,
      shed_mw: dispatch.shed_mw,
      storage_mwh: Math.round(dispatch.storage_mwh * 10) / 10,
      score: intervalPoints,
    });
  }

  return {
    scenario: scenario.scenario,
    solved: shedTotal <= 0.01,
    cleared_intervals: cleared,
    shed_mw: Math.round(shedTotal * 10) / 10,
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
  const shed = scenarios.reduce((sum, scenario) => sum + scenario.shed_mw, 0);
  return {
    status: "complete",
    end_reason: "submitted_strategy",
    score,
    cleared,
    failed: scenarios.length - cleared,
    total_shed_mw: Math.round(shed * 10) / 10,
    scenarios,
  };
}
