import { Random } from "../../util/rng.mjs";
import { CAT_REGISTRY, DIRECTIONS } from "./catNames.mjs";
import { BUILDING_FLOOR_COUNT, TILE_TYPES } from "./tiles.mjs";

function key(x, y) {
  return `${x},${y}`;
}

function placeUnique(claimed, x, y) {
  const k = key(x, y);
  if (claimed.has(k)) return false;
  claimed.add(k);
  return true;
}

function pickFreeCell(rng, claimed, width, height) {
  for (let attempts = 0; attempts < 200; attempts += 1) {
    const x = rng.int(0, width - 1);
    const y = rng.int(0, height - 1);
    if (placeUnique(claimed, x, y)) return [x, y];
  }
  for (let y = 0; y < height; y += 1) {
    for (let x = 0; x < width; x += 1) {
      if (placeUnique(claimed, x, y)) return [x, y];
    }
  }
  throw new Error("no free cells available");
}

function makeEmptyGrid(width, height) {
  const tiles = [];
  for (let y = 0; y < height; y += 1) {
    const row = [];
    for (let x = 0; x < width; x += 1) {
      row.push({ x, y, type: TILE_TYPES.EMPTY });
    }
    tiles.push(row);
  }
  return tiles;
}

function setTile(tiles, x, y, type, extra = {}) {
  tiles[y][x] = { x, y, type, ...extra };
}

function evenSpread(count, length) {
  const slots = [];
  if (count <= 0) return slots;
  if (count === 1) return [Math.floor(length / 2)];
  const step = (length - 1) / (count - 1);
  for (let i = 0; i < count; i += 1) {
    slots.push(Math.round(i * step));
  }
  return slots;
}

function placeStartsAndBeds(rng, tiles, claimed, width, height) {
  const slotCount = CAT_REGISTRY.length;
  const startYs = evenSpread(slotCount, height);
  const bedYs = [...startYs].reverse();
  const order = rng.shuffle([0, 1, 2]);
  const beds = [];
  const cats = [];
  CAT_REGISTRY.forEach((cat, index) => {
    const slot = order[index];
    const startX = 0;
    const startY = startYs[slot];
    const bedX = width - 1;
    const bedY = bedYs[slot];
    placeUnique(claimed, startX, startY);
    placeUnique(claimed, bedX, bedY);
    setTile(tiles, bedX, bedY, TILE_TYPES.BED, { color: cat.color, cat_id: cat.id });
    beds.push({ cat_id: cat.id, color: cat.color, position: [bedX, bedY] });
    cats.push({
      id: cat.id,
      color: cat.color,
      priority: cat.priority,
      start: [startX, startY],
      direction: rng.choice(DIRECTIONS),
    });
  });
  return { beds, cats };
}

function placeBuildings(rng, tiles, claimed, type, count, idPrefix, idCounter, width, height, buildings) {
  for (let i = 0; i < count; i += 1) {
    const [x, y] = pickFreeCell(rng, claimed, width, height);
    const buildingId = `${idPrefix}${idCounter.value}`;
    idCounter.value += 1;
    const floorCount = BUILDING_FLOOR_COUNT[type];
    setTile(tiles, x, y, type, { building_id: buildingId, floors_remaining: floorCount });
    buildings.push({
      building_id: buildingId,
      type,
      position: [x, y],
      total_floors: floorCount,
    });
  }
}

function placeObstacle(rng, tiles, claimed, type, count, width, height, obstacles) {
  for (let i = 0; i < count; i += 1) {
    const [x, y] = pickFreeCell(rng, claimed, width, height);
    setTile(tiles, x, y, type);
    obstacles.push({ type, position: [x, y] });
  }
}

export function buildCity(seed, levelCfg) {
  const rng = new Random(seed);
  const { width, height } = levelCfg;
  const claimed = new Set();
  const tiles = makeEmptyGrid(width, height);

  const { beds, cats } = placeStartsAndBeds(rng, tiles, claimed, width, height);
  const buildings = [];
  const obstacles = [];
  const idCounter = { value: 1 };

  placeBuildings(rng, tiles, claimed, TILE_TYPES.BUILDING_HIGH, levelCfg.buildingHighCount, "h", idCounter, width, height, buildings);
  placeBuildings(rng, tiles, claimed, TILE_TYPES.BUILDING_LOW, levelCfg.buildingLowCount, "l", idCounter, width, height, buildings);
  placeBuildings(rng, tiles, claimed, TILE_TYPES.POWERPLANT, levelCfg.powerplantCount, "p", idCounter, width, height, buildings);
  placeObstacle(rng, tiles, claimed, TILE_TYPES.MUD, levelCfg.mudCount, width, height, obstacles);
  placeObstacle(rng, tiles, claimed, TILE_TYPES.SPIKE, levelCfg.spikeCount, width, height, obstacles);
  placeObstacle(rng, tiles, claimed, TILE_TYPES.BOULDER, levelCfg.boulderCount, width, height, obstacles);

  return { width, height, tiles, beds, cats, buildings, obstacles };
}
