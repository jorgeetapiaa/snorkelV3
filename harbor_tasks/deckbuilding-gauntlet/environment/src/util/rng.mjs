export function mulberry32(seed) {
  let state = Number(seed) >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let t = state;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function shuffle(values, seed) {
  const rng = mulberry32(seed);
  const out = [...values];
  for (let i = out.length - 1; i > 0; i -= 1) {
    const j = Math.floor(rng() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

// Mix a small list of integers into a uint32 hash (FNV-1a style with avalanche).
function mix(ints) {
  let h = 2166136261 >>> 0;
  for (const value of ints) {
    let x = Number(value) >>> 0;
    for (let b = 0; b < 4; b += 1) {
      h ^= x & 0xff;
      h = Math.imul(h, 16777619) >>> 0;
      x >>>= 8;
    }
  }
  h ^= h >>> 13;
  h = Math.imul(h, 0x5bd1e995) >>> 0;
  h ^= h >>> 15;
  return h >>> 0;
}

// Position-keyed deterministic roll in [0, 1). The same coordinates always yield
// the same value regardless of how the run reached them, so the enemy gauntlet,
// the card offers, and every shuffle are fully reproducible and a planner can
// simulate any line of play without RNG drift.
export function roll(...coords) {
  return mix(coords) / 4294967296;
}

// Position-keyed integer in [0, bound) from the same coordinate space.
export function rollInt(bound, ...coords) {
  return Math.floor(roll(...coords) * bound) % bound;
}

// Position-keyed uint32 seed for a shuffle at a given coordinate.
export function shuffleSeed(...coords) {
  return Math.floor(roll(...coords) * 4294967296) >>> 0;
}
