function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}

function reserveForInterval(strategy, intervalIndex) {
  const margins = Array.isArray(strategy.reserve_margins) ? strategy.reserve_margins : [];
  if (intervalIndex < margins.length && Number.isFinite(margins[intervalIndex])) {
    return clamp(margins[intervalIndex], 0, 0.5);
  }
  const weights = strategy.weights || {};
  if (Number.isFinite(weights.reserve_margin)) return clamp(weights.reserve_margin, 0, 0.5);
  return 0;
}

function dispatchGenerator(generator, needMw, bias) {
  if (needMw <= 0.01) return 0;
  const biasScale = 1 + (Number(bias) || 0) / 50;
  return Math.min(generator.max_mw, needMw * biasScale);
}

export function dispatchInterval(cfg, interval, storageMwh, strategy, intervalIndex) {
  const weights = strategy.weights || {};
  const load = interval.load_mw;
  const actualRenew = interval.wind_actual_mw + interval.solar_actual_mw;
  const forecastRenew = interval.wind_forecast_mw + interval.solar_forecast_mw;
  const trust = clamp(Number(weights.forecast_trust ?? 0), 0, 1);
  const renewPriority = 1 + clamp(Number(weights.renewable_priority ?? 0), 0, 80) / 100;
  const reserveMargin = reserveForInterval(strategy, intervalIndex);
  const reserveBias = clamp(Number(weights.reserve_bias ?? 0), 0, 60) / 100;

  const plannedRenew = forecastRenew * trust;
  let plannedHeadroom = plannedRenew * renewPriority;
  plannedHeadroom = Math.max(0, plannedHeadroom - load * reserveMargin * reserveBias);
  let renewableMw = Math.min(actualRenew, plannedHeadroom);

  let remainder = load - renewableMw;
  let storage = storageMwh;
  let chargeMw = 0;
  let dischargeMw = 0;

  const surplus = actualRenew - renewableMw;
  if (surplus > 0 && storage < cfg.storage.capacity_mwh) {
    const chargeBias = clamp(Number(weights.storage_charge_bias ?? 0), 0, 40) / 10;
    chargeMw = Math.min(surplus * chargeBias, cfg.storage.max_charge_mw, cfg.storage.capacity_mwh - storage);
    storage += chargeMw * cfg.storage.efficiency;
  }

  if (remainder > 0 && storage > 0) {
    const dischargeBias = clamp(Number(weights.storage_discharge_bias ?? 0), 0, 40) / 10;
    dischargeMw = Math.min(remainder, cfg.storage.max_discharge_mw, storage * dischargeBias);
    const delivered = dischargeMw * cfg.storage.efficiency;
    remainder -= delivered;
    storage -= dischargeMw;
  }

  const hydro = cfg.generators.find((generator) => generator.id === "hydro");
  const gas = cfg.generators.find((generator) => generator.id === "gas");
  const thermal = cfg.generators.find((generator) => generator.id === "thermal");

  const hydroMw = dispatchGenerator(hydro, remainder, weights.hydro_bias);
  remainder -= hydroMw;
  const gasMw = dispatchGenerator(gas, remainder, weights.gas_bias);
  remainder -= gasMw;
  const thermalMw = dispatchGenerator(thermal, remainder, weights.thermal_bias);
  remainder -= thermalMw;

  const shedMw = Math.max(0, remainder);
  const servedMw = load - shedMw;

  return {
    renewable_mw: renewableMw,
    hydro_mw: hydroMw,
    gas_mw: gasMw,
    thermal_mw: thermalMw,
    storage_charge_mw: chargeMw,
    storage_discharge_mw: dischargeMw,
    shed_mw: shedMw,
    served_mw: servedMw,
    storage_mwh: storage,
  };
}
