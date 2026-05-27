import { badRequest } from "../http/errors.mjs";

export function validateSeedPayload(payload) {
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
    throw badRequest("seed payload must be an object");
  }
  const seed = payload.seed;
  if (!Number.isInteger(seed) || seed < 0 || seed > 2147483647) {
    throw badRequest("seed must be an integer between 0 and 2147483647");
  }
  return seed;
}

function validateWeight(weights, name) {
  const value = weights[name];
  if (value === undefined) return;
  if (!Number.isFinite(value) || value < -10000 || value > 10000) {
    throw badRequest(`strategy.weights.${name} must be a finite number between -10000 and 10000`);
  }
}

export function validatePlanPayload(payload, cfg) {
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
    throw badRequest("plan payload must be an object");
  }
  if (!payload.strategy || typeof payload.strategy !== "object" || Array.isArray(payload.strategy)) {
    throw badRequest("plan.strategy must be an object");
  }
  const strategy = payload.strategy;
  const margins = strategy.pressure_margins ?? [];
  if (!Array.isArray(margins) || margins.length > cfg.intervals) {
    throw badRequest("strategy.pressure_margins must be an array no longer than intervals");
  }
  for (const margin of margins) {
    if (!Number.isFinite(margin) || margin < 0 || margin > 0.5) {
      throw badRequest("every pressure margin must be between 0 and 0.5");
    }
  }
  const weights = strategy.weights ?? {};
  if (typeof weights !== "object" || Array.isArray(weights)) {
    throw badRequest("strategy.weights must be an object");
  }
  for (const name of [
    "forecast_trust",
    "intake_priority",
    "primary_pump_bias",
    "booster_pump_bias",
    "backup_pump_bias",
    "tank_fill_bias",
    "tank_drain_bias",
    "valve_balance",
    "pressure_guard",
    "pressure_margin",
  ]) {
    validateWeight(weights, name);
  }
  if (weights.forecast_trust !== undefined && (weights.forecast_trust < 0 || weights.forecast_trust > 1)) {
    throw badRequest("strategy.weights.forecast_trust must be between 0 and 1");
  }
  return {
    strategy: {
      pressure_margins: [...margins],
      weights: { ...weights },
    },
  };
}
