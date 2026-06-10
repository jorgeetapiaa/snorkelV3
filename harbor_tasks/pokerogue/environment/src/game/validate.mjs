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
  if (payload.type !== "move" && payload.type !== "switch") {
    throw badRequest('action.type must be "move" or "switch"');
  }
  const index = payload.index;
  if (!Number.isInteger(index) || index < 0 || index > 5) {
    throw badRequest("action.index must be an integer between 0 and 5");
  }
  return { type: payload.type, index };
}
