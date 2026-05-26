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
  const openingCells = strategy.opening_cells ?? [];
  if (!Array.isArray(openingCells) || openingCells.length > cfg.reveal_goal) {
    throw badRequest("strategy.opening_cells must be an array no longer than reveal_goal");
  }
  for (const cell of openingCells) {
    if (typeof cell !== "string" || !cfg.allowed_cells.includes(cell)) {
      throw badRequest("every opening cell must be in allowed_cells");
    }
  }
  const weights = strategy.weights ?? {};
  if (typeof weights !== "object" || Array.isArray(weights)) {
    throw badRequest("strategy.weights must be an object");
  }
  for (const name of ["zero_bonus", "number_bonus", "edge_penalty", "frontier_bonus", "risk_penalty"]) {
    validateWeight(weights, name);
  }
  if (strategy.flag_threshold !== undefined && (!Number.isFinite(strategy.flag_threshold) || strategy.flag_threshold < 0 || strategy.flag_threshold > 1)) {
    throw badRequest("strategy.flag_threshold must be a number between 0 and 1 when provided");
  }
  return {
    strategy: {
      opening_cells: [...openingCells],
      weights: { ...weights },
      flag_threshold: strategy.flag_threshold ?? 0.75,
    },
  };
}
