import { badRequest } from "../http/errors.mjs";
import { CASTES } from "./data/castes.mjs";
import { CHAMBERS } from "./data/chambers.mjs";

const TURN_TYPES = new Set(["dig", "brood", "advance"]);
const CHAMBER_SET = new Set(Object.keys(CHAMBERS));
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
    throw badRequest('action.type must be "dig", "brood", or "advance"');
  }
  if (payload.type === "advance") {
    return { type: "advance" };
  }
  if (payload.type === "dig") {
    if (typeof payload.chamber !== "string" || !CHAMBER_SET.has(payload.chamber)) {
      throw badRequest(`dig.chamber must be one of: ${[...CHAMBER_SET].join(", ")}`);
    }
    const levels = payload.levels === undefined ? 1 : payload.levels;
    if (!Number.isInteger(levels) || levels < 1 || levels > 100) {
      throw badRequest("dig.levels must be an integer between 1 and 100");
    }
    return { type: "dig", chamber: payload.chamber, levels };
  }
  if (typeof payload.caste !== "string" || !CASTE_SET.has(payload.caste)) {
    throw badRequest(`brood.caste must be one of: ${[...CASTE_SET].join(", ")}`);
  }
  const count = payload.count;
  if (!Number.isInteger(count) || count < 1 || count > 100000) {
    throw badRequest("brood.count must be an integer between 1 and 100000");
  }
  return { type: "brood", caste: payload.caste, count };
}
