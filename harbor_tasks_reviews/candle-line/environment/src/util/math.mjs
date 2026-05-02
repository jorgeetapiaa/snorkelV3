export function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

export function round(value, digits = 3) {
  const factor = 10 ** digits;
  return Math.round(value * factor) / factor;
}

export function sum(values) {
  return values.reduce((total, value) => total + value, 0);
}

export function average(values) {
  return values.length ? sum(values) / values.length : 0;
}
