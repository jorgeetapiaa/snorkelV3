import { HttpError } from "../http/errors.mjs";

export function validateSeedPayload(payload) {
  const seed = Number(payload?.seed);
  if (!Number.isInteger(seed) || seed < 0) {
    throw new HttpError(400, "seed must be a nonnegative integer");
  }
  return seed;
}
