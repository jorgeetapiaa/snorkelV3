import { CELL } from "../constants.mjs";
import { RNG } from "../util/rng.mjs";
import { key } from "../util/keys.mjs";
import { setCell, cellAt } from "./cells.mjs";

function emptyLake(spec) {
  return {
    width: spec.width,
    height: spec.height,
    hub: { x: Math.floor(spec.width / 2), y: Math.floor(spec.height / 2) },
    hub_radius: spec.hub_radius,
    cells: Array.from({ length: spec.height }, () => Array.from({ length: spec.width }, () => CELL.WATER)),
    reserves: new Map()
  };
}

function addHub(map) {
  for (let dy = -map.hub_radius; dy <= map.hub_radius; dy += 1) {
    for (let dx = -map.hub_radius; dx <= map.hub_radius; dx += 1) {
      setCell(map, map.hub.x + dx, map.hub.y + dy, CELL.HUB);
    }
  }
}

function radialPoint(map, angle, radius) {
  return {
    x: Math.round(map.hub.x + Math.cos(angle) * radius),
    y: Math.round(map.hub.y + Math.sin(angle) * radius)
  };
}

function addGlacierBlob(map, rng, center, radius, reserveBonus) {
  for (let y = center.y - radius - 1; y <= center.y + radius + 1; y += 1) {
    for (let x = center.x - radius - 1; x <= center.x + radius + 1; x += 1) {
      const dx = x - center.x;
      const dy = y - center.y;
      const wobble = rng.float() * 0.8;
      if (dx * dx + dy * dy <= (radius + wobble) * (radius + wobble)) {
        if (x > 1 && y > 1 && x < map.width - 2 && y < map.height - 2 && cellAt(map, x, y) === CELL.WATER) {
          setCell(map, x, y, CELL.GLACIER);
          const interior = Math.abs(dx) + Math.abs(dy) < radius ? reserveBonus : 2;
          map.reserves.set(key(x, y), Math.max(map.reserves.get(key(x, y)) || 0, interior));
        }
      }
    }
  }
}

function addRocks(map, rng, count) {
  let placed = 0;
  let tries = 0;
  while (placed < count && tries < count * 30) {
    tries += 1;
    const x = rng.int(2, map.width - 3);
    const y = rng.int(2, map.height - 3);
    if (cellAt(map, x, y) !== CELL.WATER) continue;
    if (Math.abs(x - map.hub.x) + Math.abs(y - map.hub.y) < 5) continue;
    setCell(map, x, y, CELL.ROCK);
    placed += 1;
  }
}

function clearHubMoat(map) {
  const outer = map.hub_radius + 2;
  for (let y = map.hub.y - outer; y <= map.hub.y + outer; y += 1) {
    for (let x = map.hub.x - outer; x <= map.hub.x + outer; x += 1) {
      const dx = Math.abs(x - map.hub.x);
      const dy = Math.abs(y - map.hub.y);
      if (dx <= map.hub_radius && dy <= map.hub_radius) {
        setCell(map, x, y, CELL.HUB);
      } else if (dx <= outer && dy <= outer) {
        setCell(map, x, y, CELL.WATER);
        map.reserves.delete(key(x, y));
      }
    }
  }
}

export function generateMap(spec, seed) {
  const rng = new RNG(`ice-lanes:map:${seed}:level:${spec.level}`);
  const map = emptyLake(spec);
  addHub(map);

  for (let i = 0; i < spec.glacier_count; i += 1) {
    const baseAngle = (Math.PI * 2 * i) / spec.glacier_count;
    const angle = baseAngle + (rng.float() - 0.5) * (spec.level === 1 ? 0.34 : 0.16);
    const radius = rng.int(spec.glacier_radius_min, spec.glacier_radius_max);
    const center = radialPoint(map, angle, radius);
    addGlacierBlob(map, rng, center, spec.glacier_blob_radius + rng.int(0, 1), spec.interior_reserve_bonus);
  }

  addRocks(map, rng, spec.rock_count);
  clearHubMoat(map);
  return map;
}
