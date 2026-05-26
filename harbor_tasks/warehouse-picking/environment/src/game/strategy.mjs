import { ASSIGNMENT_MODES, distance, nearestPoint, ZONES } from "./warehouse.mjs";

function num(weights, name, fallback) {
  const value = weights?.[name];
  return Number.isFinite(value) ? value : fallback;
}

function zoneRank(strategy, zone) {
  const priority = Array.isArray(strategy.zone_priority) ? strategy.zone_priority : [];
  const index = priority.indexOf(zone);
  return index === -1 ? ZONES.length : index;
}

function orderScore(order, shelf, strategy) {
  const weights = strategy.weights ?? {};
  return (
    (order.urgent ? num(weights, "urgent_order_bonus", 25) : 0)
    + shelf.bulk * num(weights, "packing_bonus", 18)
    - zoneRank(strategy, order.zone) * 12
    - order.quantity * 2
  );
}

export function orderWaveOrders(cfg, wave, strategy) {
  const shelfById = new Map(cfg.shelves.map((shelf) => [shelf.id, shelf]));
  return [...wave.orders].sort((a, b) => {
    const scoreDelta = orderScore(b, shelfById.get(b.shelf_id), strategy) - orderScore(a, shelfById.get(a.shelf_id), strategy);
    return scoreDelta || a.id.localeCompare(b.id);
  });
}

function modeFor(strategy, robot) {
  const mode = strategy.robot_assignments?.[robot.profile];
  return ASSIGNMENT_MODES.includes(mode) ? mode : (robot.profile === "heavy" ? "bulk_first" : robot.profile === "fast" ? "urgent_first" : "nearest_first");
}

export function robotSuitability(robot, order, shelf, state, strategy) {
  const weights = strategy.weights ?? {};
  const mode = modeFor(strategy, robot);
  let score = 0;
  if (mode === "urgent_first" && order.urgent) score += 40;
  if (mode === "bulk_first") score += shelf.bulk * 12 + order.quantity * 5;
  if (mode === "packing_first") score += num(weights, "packing_bonus", 18);
  if (mode === "energy_saver") score += Math.max(0, state.battery) * 0.6;
  const travelPenalty = Math.max(0, num(weights, "distance_penalty", 8)) / 8;
  if (mode === "nearest_first") score -= distance(state, shelf) * (2 + travelPenalty);
  score += robot.capacity >= order.quantity ? 15 : -30;
  score += robot.speed * 4;
  score -= distance(state, shelf) * travelPenalty;
  score += Math.max(0, state.battery) * num(weights, "battery_reserve_bonus", 10) / 100;
  return score;
}

export function chooseRobot(robots, robotStates, order, shelf, strategy) {
  return [...robots].sort((a, b) => (
    robotSuitability(b, order, shelf, robotStates.get(b.id), strategy)
    - robotSuitability(a, order, shelf, robotStates.get(a.id), strategy)
  ) || a.id.localeCompare(b.id))[0];
}

export function choosePackingStation(cfg, shelf, strategy) {
  const preferred = strategy.weights?.packing_bonus ?? 18;
  return [...cfg.packing_stations].sort((a, b) => {
    const scoreA = distance(shelf, a) - preferred / 20;
    const scoreB = distance(shelf, b) - preferred / 20;
    return scoreA - scoreB || a.id.localeCompare(b.id);
  })[0];
}

export function chooseChargingDock(cfg, from) {
  return nearestPoint(cfg.charging_docks, from);
}
