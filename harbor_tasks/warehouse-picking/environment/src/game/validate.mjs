import { badRequest } from "../http/errors.mjs";
import { ASSIGNMENT_MODES, ROBOT_PROFILES, ZONES } from "./warehouse.mjs";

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
  const zonePriority = strategy.zone_priority ?? cfg.allowed_zones;
  if (!Array.isArray(zonePriority) || zonePriority.length === 0 || zonePriority.length > ZONES.length) {
    throw badRequest("strategy.zone_priority must be a non-empty array of zones");
  }
  for (const zone of zonePriority) {
    if (typeof zone !== "string" || !cfg.allowed_zones.includes(zone)) {
      throw badRequest("every strategy.zone_priority entry must be in allowed_zones");
    }
  }
  if (new Set(zonePriority).size !== zonePriority.length) {
    throw badRequest("strategy.zone_priority cannot contain duplicate zones");
  }
  const assignments = strategy.robot_assignments ?? {};
  if (typeof assignments !== "object" || Array.isArray(assignments)) {
    throw badRequest("strategy.robot_assignments must be an object");
  }
  for (const [profile, mode] of Object.entries(assignments)) {
    if (!ROBOT_PROFILES.includes(profile) || !ASSIGNMENT_MODES.includes(mode)) {
      throw badRequest("robot assignments must map known robot profiles to known modes");
    }
  }
  const weights = strategy.weights ?? {};
  if (typeof weights !== "object" || Array.isArray(weights)) {
    throw badRequest("strategy.weights must be an object");
  }
  for (const name of ["distance_penalty", "congestion_penalty", "battery_reserve_bonus", "packing_bonus", "urgent_order_bonus"]) {
    validateWeight(weights, name);
  }
  const batchSize = strategy.batch_size ?? Math.min(3, cfg.robots.length);
  if (!Number.isInteger(batchSize) || batchSize < 1 || batchSize > Math.max(1, cfg.robots.length * 2)) {
    throw badRequest("strategy.batch_size must be an integer between 1 and twice the robot count");
  }
  return {
    strategy: {
      zone_priority: [...zonePriority],
      robot_assignments: { ...assignments },
      weights: { ...weights },
      batch_size: batchSize,
    },
  };
}
