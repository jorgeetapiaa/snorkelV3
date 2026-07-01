export function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

export function roundTo(value, digits = 2) {
  const factor = 10 ** digits;
  return Math.round(value * factor) / factor;
}

export function manhattan(a, b) {
  return Math.abs(a.x - b.x) + Math.abs(a.y - b.y);
}

export function sum(values) {
  return values.reduce((total, value) => total + value, 0);
}

export function weightedChoice(items, rng, weightOf) {
  let total = 0;
  const weighted = [];
  for (const item of items) {
    const weight = Math.max(0, Number(weightOf(item)) || 0);
    if (weight <= 0) continue;
    total += weight;
    weighted.push({ item, total });
  }
  if (total <= 0 || weighted.length === 0) return null;
  const target = rng.next() * total;
  for (const row of weighted) {
    if (target <= row.total) return row.item;
  }
  return weighted.at(-1)?.item ?? null;
}
