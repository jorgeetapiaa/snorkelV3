import { badRequest } from "../http/errors.mjs";

function allNodes(cfg) {
  return [...cfg.resources, ...cfg.machines, ...cfg.products];
}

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

export function validatePlanPayload(payload, cfg) {
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
    throw badRequest("plan payload must be an object");
  }
  if (!payload.rates || typeof payload.rates !== "object" || Array.isArray(payload.rates)) {
    throw badRequest("plan.rates must be an object keyed by resource, machine, and product id");
  }

  const expected = new Map(allNodes(cfg).map((entry) => [entry.id, entry]));
  const provided = new Set(Object.keys(payload.rates));
  const missing = [...expected.keys()].filter((id) => !provided.has(id));
  const extra = [...provided].filter((id) => !expected.has(id));
  if (missing.length || extra.length) {
    throw badRequest("plan.rates must contain exactly the factory node ids", { missing, extra });
  }

  const rates = {};
  for (const [id, node] of expected.entries()) {
    const value = payload.rates[id];
    if (!Number.isInteger(value)) {
      throw badRequest(`plan.rates.${id} must be an integer hourly rate`);
    }
    if (value < 0 || value > node.max_rate) {
      throw badRequest(`plan.rates.${id} must be between 0 and ${node.max_rate}`);
    }
    if (value > 0 && value < node.min_rate) {
      throw badRequest(`plan.rates.${id} must be 0 or at least ${node.min_rate}`);
    }
    rates[id] = value;
  }
  return { rates };
}
