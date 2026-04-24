import { clamp } from "../util/math.mjs";

export function buildRideLayout(config, rng) {
  const cols = Math.ceil(Math.sqrt(config.rideCount));
  const rows = Math.ceil(config.rideCount / cols);
  const stepX = config.width / (cols + 1);
  const stepY = (config.height - 4) / (rows + 1);
  const points = [];
  for (let index = 0; index < config.rideCount; index += 1) {
    const row = Math.floor(index / cols);
    const col = index % cols;
    const x = clamp(Math.round(stepX * (col + 1) + rng.range(-2.5, 2.5)), 2, config.width - 3);
    const y = clamp(Math.round(stepY * (row + 1) + rng.range(-2.0, 2.0)), 2, config.height - 6);
    points.push({ x, y });
  }
  return points.sort((a, b) => a.y - b.y || a.x - b.x);
}
