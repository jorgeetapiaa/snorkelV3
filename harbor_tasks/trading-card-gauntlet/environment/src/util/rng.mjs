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
// the same value regardless of how the run reached them, so every seeded pool,
// shuffle, and opponent deck is fully reproducible and a planner can foresee the
// whole run from the seed alone without RNG drift.
export function roll(...coords) {
  return mix(coords) / 4294967296;
}

// Position-keyed integer in [0, bound) from the same coordinate space.
export function rollInt(bound, ...coords) {
  return Math.floor(roll(...coords) * bound) % bound;
}

// Deterministic Fisher-Yates shuffle of [0, n) keyed to a coordinate prefix. The
// same (n, coords) always yields the same permutation, so a duel's draw order and
// an opponent's deck order are reproducible from the seed.
export function shuffledIndices(n, ...coords) {
  const order = Array.from({ length: n }, (_, i) => i);
  for (let i = n - 1; i > 0; i -= 1) {
    const j = Math.floor(roll(...coords, i) * (i + 1)) % (i + 1);
    const tmp = order[i];
    order[i] = order[j];
    order[j] = tmp;
  }
  return order;
}
