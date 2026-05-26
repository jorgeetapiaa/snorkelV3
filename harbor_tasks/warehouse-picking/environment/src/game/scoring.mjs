import { chooseChargingDock, choosePackingStation, chooseRobot, orderWaveOrders } from "./strategy.mjs";
import { distance } from "./warehouse.mjs";

function round2(value) {
  return Math.round(value * 100) / 100;
}

function makeRobotStates(cfg) {
  return new Map(cfg.robots.map((robot) => [robot.id, { x: robot.x, y: robot.y, battery: robot.battery, trips: 0 }]));
}

function travelWithBattery(cfg, robot, state, from, shelf, station, strategy) {
  const weights = strategy.weights ?? {};
  let travel = distance(from, shelf) + distance(shelf, station);
  let charged = false;
  let batteryPenalty = 0;
  const reserve = Number.isFinite(weights.battery_reserve_bonus) ? Math.max(0, weights.battery_reserve_bonus) / 10 : 1;
  if (state.battery < travel + reserve) {
    const dock = chooseChargingDock(cfg, from);
    travel += distance(from, dock) + distance(dock, shelf);
    state.x = dock.x;
    state.y = dock.y;
    state.battery = Math.min(robot.battery, state.battery + dock.charge_rate + cfg.charge_rate);
    charged = true;
  }
  state.battery -= travel;
  if (state.battery < 0) {
    batteryPenalty = Math.ceil(Math.abs(state.battery) / 5);
    state.battery = 0;
  }
  state.x = station.x;
  state.y = station.y;
  state.trips += 1;
  return { travel, charged, batteryPenalty };
}

function playWave(cfg, wave, robotStates, strategy) {
  const shelfById = new Map(cfg.shelves.map((shelf) => [shelf.id, shelf]));
  const ordered = orderWaveOrders(cfg, wave, strategy);
  const slotZoneLoads = new Map();
  const stationLoads = new Map();
  const robotTrips = new Map();
  const assignments = [];
  let score = 0;
  let picked = 0;
  let urgentOnTime = 0;
  let travelTotal = 0;
  let congestionEvents = 0;
  let batteryEvents = 0;
  let lateEvents = 0;
  const batchSize = Math.max(1, Number(strategy.batch_size) || 1);

  ordered.forEach((order, index) => {
    const shelf = shelfById.get(order.shelf_id);
    const robot = chooseRobot(cfg.robots, robotStates, order, shelf, strategy);
    const state = robotStates.get(robot.id);
    const station = choosePackingStation(cfg, shelf, strategy);
    const slot = Math.floor(index / Math.max(1, Math.min(batchSize, cfg.robots.length)));
    const zoneKey = `${slot}:${order.zone}`;
    const stationKey = `${slot}:${station.id}`;
    const zoneLoad = (slotZoneLoads.get(zoneKey) ?? 0) + 1;
    const stationLoad = (stationLoads.get(stationKey) ?? 0) + 1;
    slotZoneLoads.set(zoneKey, zoneLoad);
    stationLoads.set(stationKey, stationLoad);
    const congestion = Math.max(0, zoneLoad - 1) + Math.max(0, stationLoad - station.throughput);
    const tripCount = (robotTrips.get(robot.id) ?? 0) + 1;
    robotTrips.set(robot.id, tripCount);
    const { travel, charged, batteryPenalty } = travelWithBattery(cfg, robot, state, state, shelf, station, strategy);
    const late = order.urgent && slot > order.due_slot ? 1 : 0;
    const overCapacity = Math.max(0, order.quantity - robot.capacity);
    const orderScore = (
      order.quantity * cfg.scoring.pick_bonus
      + (order.urgent && !late ? cfg.scoring.urgent_bonus : 0)
      + cfg.scoring.packing_bonus
      - travel * cfg.scoring.distance_cost
      - congestion * cfg.scoring.congestion_penalty
      - batteryPenalty * cfg.scoring.battery_penalty
      - late * cfg.scoring.late_penalty
      - overCapacity * cfg.scoring.late_penalty
    );
    score += orderScore;
    picked += order.quantity;
    urgentOnTime += order.urgent && !late ? 1 : 0;
    travelTotal += travel;
    congestionEvents += congestion;
    batteryEvents += charged || batteryPenalty ? 1 : 0;
    lateEvents += late + overCapacity;
    assignments.push({ order_id: order.id, sku: order.sku, robot_id: robot.id, shelf_id: shelf.id, station_id: station.id, zone: order.zone, quantity: order.quantity, travel, congestion, charged, late: !!late, score: Math.round(orderScore) });
  });

  const cleared = lateEvents === 0 && ordered.length > 0;
  if (cleared) score += cfg.scoring.wave_clear_bonus;
  return {
    wave: wave.wave,
    solved: cleared,
    orders: ordered.length,
    picked,
    urgent_on_time: urgentOnTime,
    travel: travelTotal,
    congestion_events: congestionEvents,
    battery_events: batteryEvents,
    late_events: lateEvents,
    score: Math.round(score),
    assignments,
  };
}

export function evaluateStrategy(cfg, strategy) {
  const robotStates = makeRobotStates(cfg);
  const waves = cfg.order_waves.map((wave) => playWave(cfg, wave, robotStates, strategy));
  const solved = waves.filter((wave) => wave.solved).length;
  const score = waves.reduce((sum, wave) => sum + wave.score, 0);
  const picked = waves.reduce((sum, wave) => sum + wave.picked, 0);
  const travel = waves.reduce((sum, wave) => sum + wave.travel, 0);
  const congestionEvents = waves.reduce((sum, wave) => sum + wave.congestion_events, 0);
  const batteryEvents = waves.reduce((sum, wave) => sum + wave.battery_events, 0);
  return {
    status: "complete",
    end_reason: "submitted_strategy",
    score,
    solved,
    failed: waves.length - solved,
    orders_picked: picked,
    average_travel: round2(travel / Math.max(1, waves.length)),
    congestion_events: congestionEvents,
    battery_events: batteryEvents,
    waves,
  };
}
