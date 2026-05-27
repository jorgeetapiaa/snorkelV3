function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}

function pressureMarginForInterval(strategy, intervalIndex) {
  const margins = Array.isArray(strategy.pressure_margins) ? strategy.pressure_margins : [];
  if (intervalIndex < margins.length && Number.isFinite(margins[intervalIndex])) {
    return clamp(margins[intervalIndex], 0, 0.5);
  }
  const weights = strategy.weights || {};
  if (Number.isFinite(weights.pressure_margin)) return clamp(weights.pressure_margin, 0, 0.5);
  return 0.1;
}

function pumpFlow(pump, needGpm, bias) {
  if (needGpm <= 0.01) return 0;
  const biasScale = 1 + (Number(bias) || 0) / 50;
  return Math.min(pump.max_gpm, needGpm * biasScale);
}

export function dispatchInterval(cfg, interval, tankGal, strategy, intervalIndex) {
  const weights = strategy.weights || {};
  const demand = interval.demand_gpm;
  const actualIntake = interval.intake_actual_gpm;
  const actualRecycle = interval.recycle_actual_gpm;
  const forecastIntake = interval.intake_forecast_gpm;
  const forecastRecycle = interval.recycle_forecast_gpm;
  const trust = clamp(Number(weights.forecast_trust ?? 0.72), 0, 1);
  const intakePriority = 1 + clamp(Number(weights.intake_priority ?? 28), 0, 80) / 100;
  const pressureMargin = pressureMarginForInterval(strategy, intervalIndex);
  const guardBias = clamp(Number(weights.pressure_guard ?? 18), 0, 60) / 100;
  const valveBalance = clamp(Number(weights.valve_balance ?? 22), 0, 60) / 100;

  const plannedIntake = forecastIntake * trust + actualIntake * (1 - trust);
  const plannedRecycle = forecastRecycle * trust + actualRecycle * (1 - trust);
  let naturalGpm = Math.min(actualIntake + actualRecycle, (plannedIntake + plannedRecycle) * intakePriority);
  naturalGpm = Math.max(0, naturalGpm - demand * pressureMargin * guardBias);

  let remainder = demand - naturalGpm;
  let tank = tankGal;
  let fillGpm = 0;
  let drainGpm = 0;

  const surplus = actualIntake + actualRecycle - naturalGpm;
  if (surplus > 0 && tank < cfg.tank.capacity_gal) {
    const fillBias = clamp(Number(weights.tank_fill_bias ?? 8), 0, 40) / 10;
    fillGpm = Math.min(surplus * fillBias, cfg.tank.max_fill_gpm, cfg.tank.capacity_gal - tank);
    tank += fillGpm * cfg.tank.efficiency;
  }

  if (remainder > 0 && tank > 0) {
    const drainBias = clamp(Number(weights.tank_drain_bias ?? 14), 0, 40) / 10;
    drainGpm = Math.min(remainder, cfg.tank.max_drain_gpm, tank * drainBias);
    const delivered = drainGpm * cfg.tank.efficiency;
    remainder -= delivered;
    tank -= drainGpm;
  }

  const primary = cfg.pumps.find((pump) => pump.id === "primary");
  const booster = cfg.pumps.find((pump) => pump.id === "booster");
  const backup = cfg.pumps.find((pump) => pump.id === "backup");

  const primaryGpm = pumpFlow(primary, remainder, weights.primary_pump_bias);
  remainder -= primaryGpm;
  const boosterGpm = pumpFlow(booster, remainder, weights.booster_pump_bias);
  remainder -= boosterGpm;
  const backupGpm = pumpFlow(backup, remainder, weights.backup_pump_bias);
  remainder -= backupGpm;

  const shortfallGpm = Math.max(0, remainder);
  const servedGpm = demand - shortfallGpm;
  const pumpedTotal = primaryGpm + boosterGpm + backupGpm;
  const pressureRatio = demand > 0.01 ? servedGpm / demand : 1;
  const valveOpen = clamp(0.55 + valveBalance * 0.35, cfg.pressure.min_ratio, cfg.pressure.max_ratio);
  const lowPressure = pressureRatio < cfg.pressure.min_ratio;
  const highPressure = pressureRatio > cfg.pressure.max_ratio + valveOpen * 0.08;
  const excessGpm = Math.max(0, naturalGpm + pumpedTotal - demand - fillGpm);
  const surgePressure = excessGpm > demand * cfg.pressure.surge_tolerance;

  return {
    natural_gpm: naturalGpm,
    primary_gpm: primaryGpm,
    booster_gpm: boosterGpm,
    backup_gpm: backupGpm,
    tank_fill_gpm: fillGpm,
    tank_drain_gpm: drainGpm,
    shortfall_gpm: shortfallGpm,
    served_gpm: servedGpm,
    pressure_ratio: Math.round(pressureRatio * 1000) / 1000,
    low_pressure: lowPressure,
    high_pressure: highPressure || surgePressure,
    tank_gal: tank,
  };
}
