export function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

export function manhattan(a, b) {
  return Math.abs(a.x - b.x) + Math.abs(a.y - b.y);
}

export function sign(value) {
  return value < 0 ? -1 : value > 0 ? 1 : 0;
}
