import { badRequest } from "../http/errors.mjs";
import { ASSIGNMENT_MODES, COOK_PROFILES, LINES } from "./kitchen.mjs";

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
  const linePriority = strategy.line_priority ?? cfg.allowed_lines;
  if (!Array.isArray(linePriority) || linePriority.length === 0 || linePriority.length > LINES.length) {
    throw badRequest("strategy.line_priority must be a non-empty array of kitchen lines");
  }
  for (const line of linePriority) {
    if (typeof line !== "string" || !cfg.allowed_lines.includes(line)) {
      throw badRequest("every strategy.line_priority entry must be in allowed_lines");
    }
  }
  if (new Set(linePriority).size !== linePriority.length) {
    throw badRequest("strategy.line_priority cannot contain duplicate lines");
  }
  const assignments = strategy.cook_assignments ?? {};
  if (typeof assignments !== "object" || Array.isArray(assignments)) {
    throw badRequest("strategy.cook_assignments must be an object");
  }
  for (const [profile, mode] of Object.entries(assignments)) {
    if (!COOK_PROFILES.includes(profile) || !ASSIGNMENT_MODES.includes(mode)) {
      throw badRequest("cook assignments must map known cook profiles to known modes");
    }
  }
  const weights = strategy.weights ?? {};
  if (typeof weights !== "object" || Array.isArray(weights)) {
    throw badRequest("strategy.weights must be an object");
  }
  for (const name of [
    "prep_congestion_penalty",
    "oven_wait_penalty",
    "spoilage_penalty",
    "delivery_bonus",
    "rush_order_bonus",
    "prep_bonus",
  ]) {
    validateWeight(weights, name);
  }
  const ovenBatchSize = strategy.oven_batch_size ?? Math.min(3, cfg.cooks.length);
  if (!Number.isInteger(ovenBatchSize) || ovenBatchSize < 1 || ovenBatchSize > Math.max(1, cfg.cooks.length * 2)) {
    throw badRequest("strategy.oven_batch_size must be an integer between 1 and twice the cook count");
  }
  return {
    strategy: {
      line_priority: [...linePriority],
      cook_assignments: { ...assignments },
      weights: { ...weights },
      oven_batch_size: ovenBatchSize,
    },
  };
}
