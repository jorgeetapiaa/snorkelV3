import { mulberry32, shuffle } from "../util/rng.mjs";

export const LINES = ["hot", "cold", "pastry"];
export const COOK_PROFILES = ["line", "grill", "pastry"];
export const ASSIGNMENT_MODES = [
  "rush_first",
  "oven_first",
  "freshness_first",
  "prep_first",
  "delivery_first",
  "balanced",
];

const MENU_TEMPLATES = [
  { name: "burger", line: "hot", prep_slots: 2, oven_slots: 3, spoilage_slots: 1, complexity: 2 },
  { name: "fries", line: "hot", prep_slots: 1, oven_slots: 2, spoilage_slots: 2, complexity: 1 },
  { name: "salad", line: "cold", prep_slots: 2, oven_slots: 0, spoilage_slots: 1, complexity: 1 },
  { name: "soup", line: "hot", prep_slots: 2, oven_slots: 2, spoilage_slots: 1, complexity: 2 },
  { name: "pasta", line: "hot", prep_slots: 3, oven_slots: 3, spoilage_slots: 1, complexity: 3 },
  { name: "sandwich", line: "cold", prep_slots: 2, oven_slots: 1, spoilage_slots: 2, complexity: 2 },
  { name: "cake", line: "pastry", prep_slots: 3, oven_slots: 4, spoilage_slots: 1, complexity: 3 },
  { name: "pie", line: "pastry", prep_slots: 2, oven_slots: 4, spoilage_slots: 1, complexity: 2 },
  { name: "bread", line: "pastry", prep_slots: 2, oven_slots: 3, spoilage_slots: 2, complexity: 2 },
  { name: "fish", line: "hot", prep_slots: 3, oven_slots: 3, spoilage_slots: 1, complexity: 3 },
  { name: "steak", line: "hot", prep_slots: 3, oven_slots: 4, spoilage_slots: 1, complexity: 3 },
  { name: "tart", line: "pastry", prep_slots: 2, oven_slots: 3, spoilage_slots: 1, complexity: 2 },
];

export function buildKitchen(base, seed) {
  const menu = shuffle(MENU_TEMPLATES, seed + 31)
    .slice(0, base.menu_item_count)
    .map((item, index) => ({
      id: `M${String(index + 1).padStart(3, "0")}`,
      sku: item.name.toUpperCase(),
      line: item.line,
      prep_slots: item.prep_slots,
      oven_slots: item.oven_slots,
      spoilage_slots: item.spoilage_slots,
      complexity: item.complexity,
      needs_oven: item.oven_slots > 0,
    }));
  const prepStations = LINES.flatMap((line) =>
    Array.from({ length: base.prep_stations_per_line }, (_, index) => ({
      id: `P-${line}-${index + 1}`,
      line,
      throughput: base.prep_throughput,
      x: line === "hot" ? 1 : line === "cold" ? 4 : 7,
      y: index + 1,
    })),
  );
  const ovens = Array.from({ length: base.oven_count }, (_, index) => ({
    id: `O${index + 1}`,
    line: LINES[index % LINES.length],
    capacity: base.oven_capacity,
    bake_rate: base.oven_bake_rate,
    x: 10 + index,
    y: 2,
  }));
  const cooks = Array.from({ length: base.cook_count }, (_, index) => {
    const profile = COOK_PROFILES[index % COOK_PROFILES.length];
    const station = prepStations[index % prepStations.length];
    return {
      id: `C${index + 1}`,
      profile,
      line: station.line,
      x: station.x,
      y: station.y,
      speed: profile === "line" ? 2 : profile === "grill" ? 1 : 1,
      skill: profile === "pastry" ? 3 : profile === "grill" ? 2 : 1,
    };
  });
  const expedite = { id: "EXP", x: 12, y: 0, lanes: base.expedite_lanes };
  return { menu, prep_stations: prepStations, ovens, cooks, expedite };
}

function weightedMenuItem(rng, menu, rushIndex, ticketIndex) {
  const roll = rng();
  const lineBias = rushIndex % 3;
  const line = LINES[lineBias];
  const pool = roll < 0.55 ? menu.filter((item) => item.line === line) : menu;
  return pool[Math.floor(rng() * pool.length) % pool.length];
}

export function buildDeliveryRushes(base, menu, seed) {
  const rng = mulberry32(seed + 1201);
  return Array.from({ length: base.rushes }, (_, rushIndex) => {
    const count = base.tickets_per_rush + (rng() < 0.4 ? 1 : 0) + (rushIndex % 5 === 0 ? 1 : 0);
    const tickets = Array.from({ length: count }, (_, ticketIndex) => {
      const item = weightedMenuItem(rng, menu, rushIndex, ticketIndex);
      const quantity = 1 + (rng() < 0.2 ? 1 : 0) + (item.complexity > 2 && rng() < 0.15 ? 1 : 0);
      const rush = rng() < base.rush_rate;
      return {
        id: `R${rushIndex + 1}-T${ticketIndex + 1}`,
        menu_item_id: item.id,
        sku: item.sku,
        line: item.line,
        quantity,
        rush,
        due_slot: rush ? 1 : 2 + Math.floor(rng() * 3),
        channel: rush && rng() < 0.5 ? "delivery" : "dine_in",
      };
    });
    return { rush: rushIndex + 1, tickets };
  });
}

export function stationDistance(a, b) {
  return Math.abs(Number(a.x) - Number(b.x)) + Math.abs(Number(a.y) - Number(b.y));
}

export function publicMenuSummary(menu) {
  const byLine = Object.fromEntries(LINES.map((line) => [line, 0]));
  for (const item of menu) byLine[item.line] += 1;
  return byLine;
}
