export function validateSeed(rawSeed) {
  if (!Number.isInteger(rawSeed) || rawSeed <= 0) {
    return { seed: null, error: "seed must be a positive integer" };
  }
  return { seed: rawSeed, error: null };
}
