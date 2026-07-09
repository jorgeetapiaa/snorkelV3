import { badRequest } from "../http/errors.mjs";

const TURN_TYPES = new Set(["sign", "release", "start", "rest", "scout", "develop", "play"]);
const INDEXED_TYPES = new Set(["sign", "release", "start", "rest"]);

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
    throw badRequest('action.type must be "sign", "release", "start", "rest", "scout", "develop", or "play"');
  }
  if (!INDEXED_TYPES.has(payload.type)) {
    return { type: payload.type, index: 0 };
  }
  const index = payload.index;
  if (!Number.isInteger(index) || index < 0 || index > 63) {
    throw badRequest("action.index must be an integer between 0 and 63");
  }
  return { type: payload.type, index };
}
