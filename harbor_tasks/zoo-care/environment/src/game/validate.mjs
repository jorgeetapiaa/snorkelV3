import { badRequest } from "../http/errors.mjs";
import { ASSIGNMENT_MODES, HABITATS, KEEPER_PROFILES } from "./zoo.mjs";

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
  const habitatPriority = strategy.habitat_priority ?? cfg.allowed_habitats;
  if (!Array.isArray(habitatPriority) || habitatPriority.length === 0 || habitatPriority.length > HABITATS.length) {
    throw badRequest("strategy.habitat_priority must be a non-empty array of habitat names");
  }
  for (const habitat of habitatPriority) {
    if (typeof habitat !== "string" || !cfg.allowed_habitats.includes(habitat)) {
      throw badRequest("every strategy.habitat_priority entry must be in allowed_habitats");
    }
  }
  if (new Set(habitatPriority).size !== habitatPriority.length) {
    throw badRequest("strategy.habitat_priority cannot contain duplicate habitats");
  }
  const assignments = strategy.keeper_assignments ?? {};
  if (typeof assignments !== "object" || Array.isArray(assignments)) {
    throw badRequest("strategy.keeper_assignments must be an object");
  }
  for (const [profile, mode] of Object.entries(assignments)) {
    if (!KEEPER_PROFILES.includes(profile) || !ASSIGNMENT_MODES.includes(mode)) {
      throw badRequest("keeper assignments must map known keeper profiles to known modes");
    }
  }
  const weights = strategy.weights ?? {};
  if (typeof weights !== "object" || Array.isArray(weights)) {
    throw badRequest("strategy.weights must be an object");
  }
  for (const name of [
    "health_penalty",
    "cleanliness_penalty",
    "guest_bonus",
    "vip_guest_bonus",
    "feed_bonus",
  ]) {
    validateWeight(weights, name);
  }
  const rotationBatchSize = strategy.rotation_batch_size ?? Math.min(3, cfg.keepers.length);
  if (!Number.isInteger(rotationBatchSize) || rotationBatchSize < 1 || rotationBatchSize > Math.max(1, cfg.keepers.length * 2)) {
    throw badRequest("strategy.rotation_batch_size must be an integer between 1 and twice the keeper count");
  }
  return {
    strategy: {
      habitat_priority: [...habitatPriority],
      keeper_assignments: { ...assignments },
      weights: { ...weights },
      rotation_batch_size: rotationBatchSize,
    },
  };
}
