#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
cat > "${APP_DIR}/solver2.mjs" <<'JS'
const CONFIG = {
  familyTarget: 7,
  profileTarget: 6,
  reserveCash: 1400,
  maxBuysPerTurn: 3,
  maxPriceUpdates: 2,
  minRepurchaseMargin: 220,
  rebalanceEvery: 5,
};

const FAMILY_CARE = {
  cattleya: { water: 2, fertilizer: 3, light: 4 },
  phalaenopsis: { water: 3, fertilizer: 2, light: 2 },
  dendrobium: { water: 2, fertilizer: 3, light: 3 },
  oncidium: { water: 3, fertilizer: 3, light: 3 },
  paphiopedilum: { water: 4, fertilizer: 2, light: 1 },
  vanda: { water: 2, fertilizer: 4, light: 5 },
  miltonia: { water: 4, fertilizer: 3, light: 2 },
  masdevallia: { water: 5, fertilizer: 2, light: 1 },
  brassia: { water: 3, fertilizer: 3, light: 4 },
  cymbidium: { water: 3, fertilizer: 3, light: 3 },
};

const PROFILE_ADJUST = {
  star: { water: 0, fertilizer: 0, light: 1 },
  spray: { water: 1, fertilizer: 0, light: 0 },
  frilled: { water: 0, fertilizer: 1, light: 0 },
  spider: { water: 0, fertilizer: 0, light: 1 },
  wax: { water: -1, fertilizer: 1, light: 0 },
  ruffle: { water: 0, fertilizer: 1, light: 1 },
  cascade: { water: 1, fertilizer: 0, light: -1 },
  compact: { water: 0, fertilizer: 0, light: 0 },
};

const ZONE_BASE_CARE = {
  "mist-east": { water: 3, fertilizer: 2, light: 3 },
  "glass-south": { water: 3, fertilizer: 3, light: 3 },
  "warm-rack": { water: 2, fertilizer: 3, light: 4 },
  "shade-bench": { water: 3, fertilizer: 3, light: 3 },
  "cool-wall": { water: 3, fertilizer: 3, light: 2 },
  "display-front": { water: 3, fertilizer: 3, light: 3 },
};

const phaseBoosts = {
  collector: ["rare", "collector", "showy"],
  gift: ["gift", "compact", "fragrant"],
  showcase: ["showy", "bright", "spray"],
  steady: ["durable", "compact", "misty"],
};

const baseUrl = process.argv[2] || process.env.TASK_BASE_URL || "http://127.0.0.1:8780";
const lineStats = new Map();
const seenSales = new Set();
const zoneTouchedTurn = new Map();

async function getState() {
  const res = await fetch(`${baseUrl}/state`);
  if (!res.ok) throw new Error(`GET /state failed: ${res.status} ${await res.text()}`);
  return res.json();
}

async function act(payload) {
  const res = await fetch(`${baseUrl}/act`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`POST /act failed: ${res.status} ${await res.text()}`);
  return res.json();
}

function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

function byId(items, key) {
  return new Map(items.map((item) => [item[key], item]));
}

function estIdeal(item) {
  const base = FAMILY_CARE[item.family] || { water: 3, fertilizer: 3, light: 3 };
  const adjust = PROFILE_ADJUST[item.profile] || { water: 0, fertilizer: 0, light: 0 };
  return {
    water: clamp(base.water + adjust.water, 1, 5),
    fertilizer: clamp(base.fertilizer + adjust.fertilizer, 1, 5),
    light: clamp(base.light + adjust.light, 1, 5),
  };
}

function zoneEffective(zone) {
  return zone.effective_care || {
    water: clamp(zone.care.water + zone.climate_bias.water, 1, 5),
    fertilizer: clamp(zone.care.fertilizer + zone.climate_bias.fertilizer, 1, 5),
    light: clamp(zone.care.light + zone.climate_bias.light, 1, 5),
  };
}

function careError(item, zone) {
  const ideal = estIdeal(item);
  const effective = zoneEffective(zone);
  return Math.abs(ideal.water - effective.water)
    + Math.abs(ideal.fertilizer - effective.fertilizer)
    + Math.abs(ideal.light - effective.light);
}

function marketBoost(item, phase) {
  const tags = new Set([item.family, item.profile, ...(item.tags || [])]);
  let bonus = 1;
  for (const tag of phaseBoosts[phase] || []) {
    if (tags.has(tag)) bonus += 0.08;
  }
  bonus += item.prestige * 0.02;
  if (item.tags?.includes("rare")) bonus += 0.05;
  if (item.rough_hardiness >= 4) bonus += 0.03;
  return bonus;
}

function updateLineStats(state) {
  for (const sale of state.recent_sales || []) {
    const key = `${sale.turn}:${sale.plant_id}`;
    if (seenSales.has(key)) continue;
    seenSales.add(key);
    const record = lineStats.get(sale.orchid_id) || { sales: 0, revenue: 0, lastPrice: sale.price };
    record.sales += 1;
    record.revenue += sale.sale_value;
    record.lastPrice = sale.price;
    lineStats.set(sale.orchid_id, record);
  }
}

function activeCounts(state) {
  const family = new Map();
  const profile = new Map();
  const line = new Map();
  for (const plant of state.owned_plants) {
    family.set(plant.family, (family.get(plant.family) || 0) + 1);
    profile.set(plant.profile, (profile.get(plant.profile) || 0) + 1);
    line.set(plant.orchid_id, (line.get(plant.orchid_id) || 0) + 1);
  }
  return { family, profile, line };
}

function zoneForPlant(item, zones, needsSize = item.size, availability = null) {
  let best = null;
  for (const zone of zones) {
    const open = availability ? (availability.get(zone.zone_id) ?? zone.open_size) : zone.open_size;
    if (open < needsSize) continue;
    const error = careError(item, zone);
    const scarcityBonus = zone.open_size <= item.size + 1 ? -20 : 0;
    const score = -error * 45 + open * 3 + scarcityBonus;
    if (!best || score > best.score) best = { zone, score };
  }
  return best?.zone || null;
}

function desiredPrice(item, state) {
  const phase = state.market.phase;
  const stats = lineStats.get(item.orchid_id);
  let price = item.reference_price * marketBoost(item, phase);
  if (stats && stats.sales > 0) {
    const avg = stats.revenue / stats.sales;
    if (avg > item.reference_price * 1.05) price *= 1.06;
    if (avg < item.reference_price * 0.9) price *= 0.92;
  }
  return clamp(Math.round(price / 5) * 5, item.price_bounds.min, item.price_bounds.max);
}

function candidateScore(item, state, counts, zones) {
  const zone = zoneForPlant(item, zones);
  if (!zone) return -Infinity;
  const remaining = state.rules.horizon - state.turn;
  const estTime = 17 + item.size * 7 + item.prestige * 2 + (5 - item.rough_hardiness) * 2;
  if (remaining < estTime + 5) return -Infinity;
  const stats = lineStats.get(item.orchid_id);
  const revenueHint = stats && stats.sales > 0 ? (stats.revenue / stats.sales) : item.reference_price * marketBoost(item, state.market.phase);
  const margin = revenueHint - item.buy_cost;
  const diversity = (counts.family.get(item.family) ? -55 : 120) + (counts.profile.get(item.profile) ? -18 : 70);
  const saturation = (counts.line.get(item.orchid_id) || 0) * 120;
  return margin * 1.18 - estTime * 4 - careError(item, zone) * 42 + diversity - saturation;
}

function chooseZoneCareActions(state) {
  const actions = [];
  for (const zone of state.zones) {
    const target = ZONE_BASE_CARE[zone.zone_id];
    if (!target) continue;
    const same = zone.care.water === target.water
      && zone.care.fertilizer === target.fertilizer
      && zone.care.light === target.light;
    if (!same) {
      actions.push({ type: "SET_CARE", zone_id: zone.zone_id, ...target });
    }
  }
  return actions;
}

function maybeTuneZones(state) {
  const actions = [];
  for (const zone of state.zones) {
    if ((zoneTouchedTurn.get(zone.zone_id) || -999) + CONFIG.rebalanceEvery > state.turn) continue;
    const occupants = state.owned_plants.filter((plant) => plant.zone_id === zone.zone_id);
    if (occupants.length < 2) continue;
    for (const field of ["water", "fertilizer", "light"]) {
      const low = occupants.filter((plant) => plant.recent_signal?.[field] === "low").length;
      const high = occupants.filter((plant) => plant.recent_signal?.[field] === "high").length;
      if (low >= 2 && low > high + 1 && zone.care[field] < 5) {
        const next = { ...zone.care, [field]: zone.care[field] + 1 };
        actions.push({ type: "SET_CARE", zone_id: zone.zone_id, ...next });
        zoneTouchedTurn.set(zone.zone_id, state.turn);
        break;
      }
      if (high >= 2 && high > low + 1 && zone.care[field] > 1) {
        const next = { ...zone.care, [field]: zone.care[field] - 1 };
        actions.push({ type: "SET_CARE", zone_id: zone.zone_id, ...next });
        zoneTouchedTurn.set(zone.zone_id, state.turn);
        break;
      }
    }
  }
  return actions;
}

function choosePriceActions(state, catalogById) {
  const actions = [];
  const activeLines = new Set(
    state.owned_plants
      .filter((plant) => plant.stage === "budding" || plant.stage === "blooming")
      .map((plant) => plant.orchid_id),
  );
  for (const orchidId of activeLines) {
    if (actions.length >= CONFIG.maxPriceUpdates) break;
    const item = catalogById.get(orchidId);
    const current = state.prices.find((entry) => entry.orchid_id === orchidId)?.current_price ?? item.reference_price;
    const wanted = desiredPrice(item, state);
    if (Math.abs(wanted - current) >= 5) {
      actions.push({ type: "SET_PRICE", orchid_id: orchidId, price: wanted });
    }
  }
  return actions;
}

function chooseSellActions(state) {
  return state.owned_plants
    .filter((plant) => plant.stage === "blooming")
    .sort((a, b) => (b.health - a.health) || (b.active_price - a.active_price))
    .map((plant) => ({ type: "SELL", plant_id: plant.plant_id }));
}

function choosePlacementActions(state, catalogById, availability) {
  const actions = [];
  const staging = state.owned_plants.filter((plant) => !plant.zone_id);
  for (const plant of staging) {
    const item = catalogById.get(plant.orchid_id);
    const zone = zoneForPlant(item, state.zones, plant.size, availability);
    if (!zone) continue;
    availability.set(zone.zone_id, (availability.get(zone.zone_id) ?? zone.open_size) - plant.size);
    actions.push({ type: "PLACE", plant_id: plant.plant_id, zone_id: zone.zone_id });
  }
  return actions;
}

function chooseBuyActions(state, availability) {
  const actions = [];
  const counts = activeCounts(state);
  const candidates = [...state.catalog]
    .map((item) => ({ item, score: candidateScore(item, state, counts, state.zones) }))
    .filter((entry) => Number.isFinite(entry.score))
    .sort((a, b) => b.score - a.score);

  let cash = state.ledger.cash;
  for (const { item } of candidates) {
    if (actions.length >= CONFIG.maxBuysPerTurn) break;
    if (cash - item.buy_cost < CONFIG.reserveCash) continue;
    const zone = zoneForPlant(item, state.zones, item.size, availability);
    if (!zone) continue;
    const stats = lineStats.get(item.orchid_id);
    const predicted = stats && stats.sales > 0 ? (stats.revenue / stats.sales) - item.buy_cost : item.reference_price - item.buy_cost;
    if (predicted < CONFIG.minRepurchaseMargin && stats && stats.sales > 0) continue;
    actions.push({ type: "BUY", orchid_id: item.orchid_id });
    cash -= item.buy_cost;
    availability.set(zone.zone_id, (availability.get(zone.zone_id) ?? zone.open_size) - item.size);
  }
  return actions;
}

function trimActions(actions, limit) {
  return actions.slice(0, limit);
}

let state = await getState();
while (state.status === "running") {
  updateLineStats(state);
  const catalogById = byId(state.catalog, "orchid_id");
  const availability = new Map(state.zones.map((zone) => [zone.zone_id, zone.open_size]));
  const actions = [];
  actions.push(...chooseSellActions(state));
  if (state.turn <= 3) {
    actions.push(...chooseZoneCareActions(state));
  } else {
    actions.push(...maybeTuneZones(state));
  }
  actions.push(...choosePriceActions(state, catalogById));
  actions.push(...choosePlacementActions(state, catalogById, availability));
  actions.push(...chooseBuyActions(state, availability));
  state = await act({ actions: trimActions(actions, state.rules.max_actions_per_turn) });
}
JS
