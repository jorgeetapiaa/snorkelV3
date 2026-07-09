import { badRequest } from "../http/errors.mjs";
import { ROLES } from "./data/roles.mjs";
import { GENES } from "./data/genes.mjs";

const TURN_TYPES = new Set(["splice", "culture", "advance"]);
const GENE_SET = new Set(Object.keys(GENES));
const ROLE_SET = new Set(Object.keys(ROLES));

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
    throw badRequest('action.type must be "splice", "culture", or "advance"');
  }
  if (payload.type === "advance") {
    return { type: "advance" };
  }
  if (payload.type === "splice") {
    if (typeof payload.gene !== "string" || !GENE_SET.has(payload.gene)) {
      throw badRequest(`splice.gene must be one of: ${[...GENE_SET].join(", ")}`);
    }
    const levels = payload.levels === undefined ? 1 : payload.levels;
    if (!Number.isInteger(levels) || levels < 1 || levels > 100) {
      throw badRequest("splice.levels must be an integer between 1 and 100");
    }
    return { type: "splice", gene: payload.gene, levels };
  }
  if (typeof payload.role !== "string" || !ROLE_SET.has(payload.role)) {
    throw badRequest(`culture.role must be one of: ${[...ROLE_SET].join(", ")}`);
  }
  const count = payload.count;
  if (!Number.isInteger(count) || count < 1 || count > 100000) {
    throw badRequest("culture.count must be an integer between 1 and 100000");
  }
  return { type: "culture", role: payload.role, count };
}
