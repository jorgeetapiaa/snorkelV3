import { badRequest } from "../http/errors.mjs";

const TURN_TYPES = new Set(["forge", "duel"]);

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

// Structural validation of the action envelope. The spellbook contents are checked
// in detail when the forge action is resolved (see forge.validateBook).
export function validateActionPayload(payload) {
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
    throw badRequest("action payload must be an object");
  }
  if (!TURN_TYPES.has(payload.type)) {
    throw badRequest('action.type must be "forge" or "duel"');
  }
  if (payload.type === "duel") {
    return { type: "duel" };
  }
  if (payload.book === undefined) {
    throw badRequest("forge action requires a book array");
  }
  return { type: "forge", book: payload.book };
}
