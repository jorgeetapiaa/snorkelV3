import { badRequest } from "../http/errors.mjs";

const TURN_TYPES = new Set(["fire_ap", "fire_he", "smoke", "hull_down", "flank", "spot", "switch"]);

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
    throw badRequest(
      'action.type must be "fire_ap", "fire_he", "smoke", "hull_down", "flank", "spot", or "switch"',
    );
  }
  if (payload.type === "switch") {
    if (!Number.isInteger(payload.index) || payload.index < 0 || payload.index > 63) {
      throw badRequest("switch.index must be a non-negative integer");
    }
    return { type: "switch", index: payload.index };
  }
  return { type: payload.type };
}
