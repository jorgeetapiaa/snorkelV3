import { badRequest } from "../http/errors.mjs";
import { TOWER_IDS } from "./data/towers.mjs";

const TURN_TYPES = new Set(["build", "upgrade", "sell", "start"]);
const SLOT_TYPES = new Set(["build", "upgrade", "sell"]);
const TOWER_SET = new Set(TOWER_IDS);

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
    throw badRequest('action.type must be "build", "upgrade", "sell", or "start"');
  }
  if (payload.type === "start") {
    return { type: "start" };
  }
  if (SLOT_TYPES.has(payload.type)) {
    const slot = payload.slot;
    if (!Number.isInteger(slot) || slot < 0 || slot > 63) {
      throw badRequest("action.slot must be an integer between 0 and 63");
    }
    if (payload.type === "build") {
      if (typeof payload.tower !== "string" || !TOWER_SET.has(payload.tower)) {
        throw badRequest(`action.tower must be one of: ${TOWER_IDS.join(", ")}`);
      }
      return { type: "build", slot, tower: payload.tower };
    }
    return { type: payload.type, slot };
  }
  throw badRequest("unsupported action");
}
