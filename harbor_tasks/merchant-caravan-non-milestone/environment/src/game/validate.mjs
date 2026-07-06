import { badRequest } from "../http/errors.mjs";
import { GOOD_IDS } from "./data/goods.mjs";

const TURN_TYPES = new Set(["buy", "sell", "upgrade", "travel"]);
const TRADE_TYPES = new Set(["buy", "sell"]);
const GOOD_SET = new Set(GOOD_IDS);
const UPGRADE_KINDS = new Set(["guard", "wagon"]);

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
    throw badRequest('action.type must be "buy", "sell", "upgrade", or "travel"');
  }
  if (payload.type === "travel") {
    return { type: "travel" };
  }
  if (payload.type === "upgrade") {
    if (!UPGRADE_KINDS.has(payload.kind)) {
      throw badRequest('action.kind must be "guard" or "wagon"');
    }
    return { type: "upgrade", kind: payload.kind };
  }
  if (TRADE_TYPES.has(payload.type)) {
    if (typeof payload.good !== "string" || !GOOD_SET.has(payload.good)) {
      throw badRequest(`action.good must be one of: ${GOOD_IDS.join(", ")}`);
    }
    const qty = payload.qty;
    if (!Number.isInteger(qty) || qty < 1 || qty > 1000000) {
      throw badRequest("action.qty must be an integer between 1 and 1000000");
    }
    return { type: payload.type, good: payload.good, qty };
  }
  throw badRequest("unsupported action");
}
