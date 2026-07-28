import { badRequest } from "../http/errors.mjs";

const ACTION_TYPES = new Set(["add", "remove", "lock", "play", "attack", "end"]);
const MAX_INDEX = 4095;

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

function requireIndex(value, name) {
  if (!Number.isInteger(value) || value < 0 || value > MAX_INDEX) {
    throw badRequest(`${name} must be a non-negative integer`);
  }
  return value;
}

function normalizeTarget(value) {
  if (value === "face") return "face";
  if (Number.isInteger(value) && value >= 0 && value <= MAX_INDEX) return value;
  throw badRequest('target must be "face" or a non-negative board index');
}

export function validateActionPayload(payload) {
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
    throw badRequest("action payload must be an object");
  }
  const type = payload.type;
  if (!ACTION_TYPES.has(type)) {
    throw badRequest('action.type must be "add", "remove", "lock", "play", "attack", or "end"');
  }
  if (type === "lock" || type === "end") {
    return { type };
  }
  if (type === "add" || type === "remove") {
    return { type, index: requireIndex(payload.index, `${type}.index`) };
  }
  if (type === "play") {
    const action = { type: "play", index: requireIndex(payload.index, "play.index") };
    if (payload.target !== undefined) action.target = normalizeTarget(payload.target);
    return action;
  }
  // attack
  return {
    type: "attack",
    index: requireIndex(payload.index, "attack.index"),
    target: normalizeTarget(payload.target),
  };
}
