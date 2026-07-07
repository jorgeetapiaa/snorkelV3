import { badRequest } from "../http/errors.mjs";
import { CASTES } from "./data/castes.mjs";
import { TRAITS } from "./data/traits.mjs";

const TURN_TYPES = new Set(["mutate", "assign", "advance"]);
const TRAIT_SET = new Set(Object.keys(TRAITS));
const CASTE_SET = new Set(Object.keys(CASTES));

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

export function validateActionPayload(payload) {
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
    throw badRequest("action payload must be an object");
  }
  if (!TURN_TYPES.has(payload.type)) {
    throw badRequest('action.type must be "mutate", "assign", or "advance"');
  }
  if (payload.type === "advance") {
    return { type: "advance" };
  }
  if (payload.type === "mutate") {
    if (typeof payload.trait !== "string" || !TRAIT_SET.has(payload.trait)) {
      throw badRequest(`mutate.trait must be one of: ${[...TRAIT_SET].join(", ")}`);
    }
    const levels = payload.levels === undefined ? 1 : payload.levels;
    if (!Number.isInteger(levels) || levels < 1 || levels > 100) {
      throw badRequest("mutate.levels must be an integer between 1 and 100");
    }
    return { type: "mutate", trait: payload.trait, levels };
  }
  if (typeof payload.caste !== "string" || !CASTE_SET.has(payload.caste)) {
    throw badRequest(`assign.caste must be one of: ${[...CASTE_SET].join(", ")}`);
  }
  const count = payload.count;
  if (!Number.isInteger(count) || count < 1 || count > 100000) {
    throw badRequest("assign.count must be an integer between 1 and 100000");
  }
  return { type: "assign", caste: payload.caste, count };
}
