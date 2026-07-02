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
  if (payload.type !== "lunge" && payload.type !== "parry" && payload.type !== "switch") {
    throw badRequest('action.type must be "lunge", "parry", or "switch"');
  }
  const index = payload.index;
  if (!Number.isInteger(index) || index < 0 || index > 7) {
    throw badRequest("action.index must be an integer between 0 and 7");
  }
  if (payload.type === "parry" && index > 2) {
    throw badRequest("parry action.index must be 0, 1, or 2");
  }
  return { type: payload.type, index };
}
