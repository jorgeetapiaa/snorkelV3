import { ASSIGNMENT_MODES, LINES, stationDistance } from "./kitchen.mjs";

function num(weights, name, fallback) {
  const value = weights?.[name];
  return Number.isFinite(value) ? value : fallback;
}

function lineRank(strategy, line) {
  const priority = Array.isArray(strategy.line_priority) ? strategy.line_priority : [];
  const index = priority.indexOf(line);
  return index === -1 ? LINES.length : index;
}

function ticketScore(ticket, item, strategy) {
  const weights = strategy.weights ?? {};
  return (
    (ticket.rush ? num(weights, "rush_order_bonus", 28) : 0)
    + (ticket.channel === "delivery" ? num(weights, "delivery_bonus", 18) : 0)
    + item.complexity * num(weights, "prep_bonus", 12)
    - lineRank(strategy, ticket.line) * 10
    - item.prep_slots * 2
    - item.oven_slots
  );
}

export function rushTickets(cfg, rush, strategy) {
  const menuById = new Map(cfg.menu.map((item) => [item.id, item]));
  return [...rush.tickets].sort((a, b) => {
    const scoreDelta = ticketScore(b, menuById.get(b.menu_item_id), strategy)
      - ticketScore(a, menuById.get(a.menu_item_id), strategy);
    return scoreDelta || a.id.localeCompare(b.id);
  });
}

function modeFor(strategy, cook) {
  const mode = strategy.cook_assignments?.[cook.profile];
  return ASSIGNMENT_MODES.includes(mode) ? mode : (cook.profile === "grill" ? "oven_first" : cook.profile === "pastry" ? "freshness_first" : "rush_first");
}

export function cookSuitability(cook, ticket, item, loads, strategy) {
  const weights = strategy.weights ?? {};
  const mode = modeFor(strategy, cook);
  let score = 0;
  if (mode === "rush_first" && ticket.rush) score += 42;
  if (mode === "oven_first" && item.needs_oven) score += item.oven_slots * 8;
  if (mode === "freshness_first") score += Math.max(0, item.spoilage_slots) * 14;
  if (mode === "prep_first") score += num(weights, "prep_bonus", 12);
  if (mode === "delivery_first" && ticket.channel === "delivery") score += 24;
  if (mode === "balanced") score += cook.skill * 6 + cook.speed * 4;
  score += cook.line === item.line ? 20 : -12;
  score -= (loads.get(cook.id) ?? 0) * 5;
  score -= lineRank(strategy, item.line) * 4;
  return score;
}

export function chooseCook(cooks, ticket, item, loads, strategy) {
  return [...cooks].sort((a, b) => (
    cookSuitability(b, ticket, item, loads, strategy)
    - cookSuitability(a, ticket, item, loads, strategy)
  ) || a.id.localeCompare(b.id))[0];
}

export function choosePrepStation(stations, item, from, strategy) {
  const preferred = strategy.weights?.prep_bonus ?? 12;
  const pool = stations.filter((station) => station.line === item.line);
  const candidates = pool.length ? pool : stations;
  return [...candidates].sort((a, b) => {
    const scoreA = stationDistance(from, a) - preferred / 15;
    const scoreB = stationDistance(from, b) - preferred / 15;
    return scoreA - scoreB || a.id.localeCompare(b.id);
  })[0];
}

export function chooseOven(ovens, item, strategy) {
  if (!item.needs_oven) return null;
  const preferred = strategy.weights?.oven_wait_penalty ?? 22;
  const pool = ovens.filter((oven) => oven.line === item.line || oven.line === "hot");
  const candidates = pool.length ? pool : ovens;
  return [...candidates].sort((a, b) => {
    const scoreA = a.capacity * 4 - preferred / 10;
    const scoreB = b.capacity * 4 - preferred / 10;
    return scoreB - scoreA || a.id.localeCompare(b.id);
  })[0];
}
