export function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

export function manhattan(a, b) {
  return Math.abs(a.x - b.x) + Math.abs(a.y - b.y);
}

export function round1(value) {
  return Math.round(value * 10) / 10;
}

export function weightedIndex(rng, weights) {
  const total = weights.reduce((sum, weight) => sum + Math.max(0, weight), 0);
  if (total <= 0) return 0;
  let cursor = rng.float() * total;
  for (let i = 0; i < weights.length; i += 1) {
    cursor -= Math.max(0, weights[i]);
    if (cursor <= 0) return i;
  }
  return weights.length - 1;
}
