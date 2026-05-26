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
  const openers = strategy.opening_guesses ?? [];
  if (!Array.isArray(openers) || openers.length > cfg.max_guesses) {
    throw badRequest("strategy.opening_guesses must be an array no longer than max_guesses");
  }
  for (const guess of openers) {
    if (typeof guess !== "string" || !cfg.allowed_guesses.includes(guess)) {
      throw badRequest("every opening guess must be in allowed_guesses");
    }
  }
  const weights = strategy.weights ?? {};
  if (typeof weights !== "object" || Array.isArray(weights)) {
    throw badRequest("strategy.weights must be an object");
  }
  for (const name of ["expected_remaining", "largest_bucket", "candidate_bonus", "new_letter_bonus", "unique_letter_bonus"]) {
    validateWeight(weights, name);
  }
  if (strategy.hard_mode !== undefined && typeof strategy.hard_mode !== "boolean") {
    throw badRequest("strategy.hard_mode must be boolean when provided");
  }
  return {
    strategy: {
      opening_guesses: [...openers],
      weights: { ...weights },
      hard_mode: strategy.hard_mode !== false,
    },
  };
}
