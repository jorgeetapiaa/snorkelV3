export function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

export function sum(values) {
  return values.reduce((acc, value) => acc + value, 0);
}

export function average(values, fallback = 0) {
  if (!values.length) return fallback;
  return sum(values) / values.length;
}

export function roundToStep(value, step = 5) {
  return Math.round(value / step) * step;
}

export function softmaxishScore(parts) {
  return parts.reduce((acc, part, index) => acc + part / (index + 1), 0);
}
