export function validateSeed(raw) {
  const seed = Number(raw);
  if (!Number.isInteger(seed) || seed <= 0 || seed > 0xffffffff) {
    return { seed: null, error: "seed must be a positive 32-bit integer" };
  }
  return { seed, error: null };
}
