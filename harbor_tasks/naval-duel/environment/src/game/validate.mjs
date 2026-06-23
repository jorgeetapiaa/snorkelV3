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

export function validateActionPayload(payload) {
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
    throw badRequest("action payload must be an object");
  }
  if (
    payload.type !== "fire" &&
    payload.type !== "maneuver" &&
    payload.type !== "brace" &&
    payload.type !== "switch"
  ) {
    throw badRequest('action.type must be "fire", "maneuver", "brace", or "switch"');
  }
  if (payload.type === "brace" || payload.type === "maneuver") {
    return { type: payload.type, index: 0 };
  }
  const index = payload.index;
  if (!Number.isInteger(index) || index < 0 || index > 7) {
    throw badRequest("action.index must be an integer between 0 and 7");
  }
  return { type: payload.type, index };
}
