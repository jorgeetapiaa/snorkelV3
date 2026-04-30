import { DIRS, FLOAT_CAPACITY } from "./constants.mjs";

function ringWaterAroundHub(map) {
  const starts = [];
  const r = map.hub_radius + 1;
  for (let x = map.hub.x - map.hub_radius; x <= map.hub.x + map.hub_radius; x += 1) {
    starts.push({ x, y: map.hub.y - r });
    starts.push({ x, y: map.hub.y + r });
  }
  for (let y = map.hub.y - map.hub_radius; y <= map.hub.y + map.hub_radius; y += 1) {
    starts.push({ x: map.hub.x - r, y });
    starts.push({ x: map.hub.x + r, y });
  }
  starts.push(
    { x: map.hub.x - r, y: map.hub.y - r },
    { x: map.hub.x + r, y: map.hub.y - r },
    { x: map.hub.x - r, y: map.hub.y + r },
    { x: map.hub.x + r, y: map.hub.y + r }
  );
  return starts;
}

export function createEntities(spec, map) {
  const starts = ringWaterAroundHub(map);
  const floats = [];
  const workers = [];
  for (let i = 0; i < spec.worker_count; i += 1) {
    const pos = starts[i % starts.length];
    const float = { id: `f${i + 1}`, x: pos.x, y: pos.y, vx: 0, vy: 0, cargo: 0, capacity: FLOAT_CAPACITY };
    const worker = { id: `w${i + 1}`, x: null, y: null, boarded_float_id: float.id, carrying: 0, busy: null };
    floats.push(float);
    workers.push(worker);
  }
  return { floats, workers };
}

export function occupiedFloatAt(game, x, y, exceptId = null) {
  return game.floats.find((float) => float.id !== exceptId && float.x === x && float.y === y) || null;
}

export function dirFromDelta(dx, dy) {
  return Object.entries(DIRS).find(([, delta]) => delta.dx === dx && delta.dy === dy)?.[0] || null;
}
