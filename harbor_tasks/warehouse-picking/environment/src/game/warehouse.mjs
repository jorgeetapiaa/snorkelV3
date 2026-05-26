import { mulberry32, shuffle } from "../util/rng.mjs";

export const ZONES = ["north", "center", "south"];
export const ROBOT_PROFILES = ["fast", "heavy", "balanced"];
export const ASSIGNMENT_MODES = ["packing_first", "bulk_first", "urgent_first", "nearest_first", "energy_saver"];

export function coord(x, y) {
  return { x: Number(x), y: Number(y) };
}

export function cellName(point) {
  return `${point.x},${point.y}`;
}

export function distance(a, b) {
  return Math.abs(Number(a.x) - Number(b.x)) + Math.abs(Number(a.y) - Number(b.y));
}

export function zoneForY(height, y) {
  const band = Math.floor((Number(y) / Math.max(1, height)) * 3);
  return ZONES[Math.max(0, Math.min(2, band))];
}

function shelfRows(height) {
  return Array.from({ length: height - 2 }, (_, index) => index + 1);
}

function shelfColumns(width) {
  return Array.from({ length: Math.max(1, width - 2) }, (_, index) => index + 1);
}

export function buildWarehouse(base, seed) {
  const columns = shelfColumns(base.width);
  const rows = shelfRows(base.height);
  const points = [];
  for (const y of rows) {
    for (const x of columns) points.push(coord(x, y));
  }
  const shuffled = shuffle(points, seed + 17).slice(0, base.shelf_count);
  const shelves = shuffled.map((point, index) => {
    const skuIndex = index + 1;
    return {
      id: `S${String(skuIndex).padStart(3, "0")}`,
      sku: `SKU${String(skuIndex).padStart(3, "0")}`,
      x: point.x,
      y: point.y,
      zone: zoneForY(base.height, point.y),
      bulk: 1 + ((skuIndex + point.x + point.y) % 3),
    };
  });
  const packingStations = Array.from({ length: base.packing_station_count }, (_, index) => ({
    id: `P${index + 1}`,
    x: Math.round(((index + 1) * (base.width - 1)) / (base.packing_station_count + 1)),
    y: base.height - 1,
    throughput: base.station_throughput,
  }));
  const chargingDocks = Array.from({ length: base.charging_dock_count }, (_, index) => ({
    id: `C${index + 1}`,
    x: index % 2 === 0 ? 0 : base.width - 1,
    y: Math.round(((index + 1) * (base.height - 1)) / (base.charging_dock_count + 1)),
    charge_rate: base.charge_rate,
  }));
  const robots = Array.from({ length: base.robot_count }, (_, index) => {
    const profile = ROBOT_PROFILES[index % ROBOT_PROFILES.length];
    const station = packingStations[index % packingStations.length];
    const capacity = profile === "heavy" ? base.robot_capacity + 2 : base.robot_capacity + (profile === "balanced" ? 1 : 0);
    const battery = base.robot_battery + (profile === "heavy" ? 10 : profile === "fast" ? -4 : 0);
    return {
      id: `R${index + 1}`,
      profile,
      x: station.x,
      y: station.y,
      capacity,
      battery,
      speed: profile === "fast" ? 2 : 1,
    };
  });
  return { shelves, packing_stations: packingStations, charging_docks: chargingDocks, robots };
}

function weightedShelf(rng, shelves, waveIndex, orderIndex) {
  const roll = rng();
  const zoneBias = waveIndex % 3;
  const zone = ZONES[zoneBias];
  const pool = roll < 0.55 ? shelves.filter((shelf) => shelf.zone === zone) : shelves;
  return pool[Math.floor(rng() * pool.length) % pool.length];
}

export function buildOrderWaves(base, shelves, seed) {
  const rng = mulberry32(seed + 911);
  return Array.from({ length: base.rounds }, (_, waveIndex) => {
    const count = base.orders_per_wave + (rng() < 0.45 ? 1 : 0) + (waveIndex % 4 === 0 ? 1 : 0);
    const orders = Array.from({ length: count }, (_, orderIndex) => {
      const shelf = weightedShelf(rng, shelves, waveIndex, orderIndex);
      const quantity = 1 + (rng() < 0.22 ? 1 : 0) + (shelf.bulk > 2 && rng() < 0.18 ? 1 : 0);
      const urgent = rng() < base.urgent_rate;
      return {
        id: `W${waveIndex + 1}-O${orderIndex + 1}`,
        sku: shelf.sku,
        shelf_id: shelf.id,
        zone: shelf.zone,
        quantity,
        urgent,
        due_slot: urgent ? 1 : 2 + Math.floor(rng() * 3),
      };
    });
    return { wave: waveIndex + 1, orders };
  });
}

export function nearestPoint(points, from) {
  return [...points].sort((a, b) => distance(from, a) - distance(from, b) || a.id.localeCompare(b.id))[0];
}

export function publicShelfSummary(shelves) {
  const byZone = Object.fromEntries(ZONES.map((zone) => [zone, 0]));
  for (const shelf of shelves) byZone[shelf.zone] += 1;
  return byZone;
}
