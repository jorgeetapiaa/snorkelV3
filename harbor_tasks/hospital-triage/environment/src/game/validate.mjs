import { badRequest } from "../http/errors.mjs";
import { ASSIGNMENT_MODES, DEPARTMENTS, CLINICIAN_PROFILES } from "./hospital.mjs";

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
  const departmentPriority = strategy.department_priority ?? cfg.allowed_departments;
  if (!Array.isArray(departmentPriority) || departmentPriority.length === 0 || departmentPriority.length > DEPARTMENTS.length) {
    throw badRequest("strategy.department_priority must be a non-empty array of department names");
  }
  for (const department of departmentPriority) {
    if (typeof department !== "string" || !cfg.allowed_departments.includes(department)) {
      throw badRequest("every strategy.department_priority entry must be in allowed_departments");
    }
  }
  if (new Set(departmentPriority).size !== departmentPriority.length) {
    throw badRequest("strategy.department_priority cannot contain duplicate departments");
  }
  const assignments = strategy.clinician_assignments ?? {};
  if (typeof assignments !== "object" || Array.isArray(assignments)) {
    throw badRequest("strategy.clinician_assignments must be an object");
  }
  for (const [profile, mode] of Object.entries(assignments)) {
    if (!CLINICIAN_PROFILES.includes(profile) || !ASSIGNMENT_MODES.includes(mode)) {
      throw badRequest("clinician assignments must map known clinician profiles to known modes");
    }
  }
  const weights = strategy.weights ?? {};
  if (typeof weights !== "object" || Array.isArray(weights)) {
    throw badRequest("strategy.weights must be an object");
  }
  for (const name of [
    "deterioration_penalty",
    "imaging_backlog_penalty",
    "ambulance_bonus",
    "critical_bonus",
    "treatment_bonus",
  ]) {
    validateWeight(weights, name);
  }
  const rotationBatchSize = strategy.rotation_batch_size ?? Math.min(3, cfg.clinicians.length);
  if (!Number.isInteger(rotationBatchSize) || rotationBatchSize < 1 || rotationBatchSize > Math.max(1, cfg.clinicians.length * 2)) {
    throw badRequest("strategy.rotation_batch_size must be an integer between 1 and twice the clinician count");
  }
  return {
    strategy: {
      department_priority: [...departmentPriority],
      clinician_assignments: { ...assignments },
      weights: { ...weights },
      rotation_batch_size: rotationBatchSize,
    },
  };
}
