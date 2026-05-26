import { clone } from "../util/clone.mjs";
import { buildOrderWaves, buildWarehouse, publicShelfSummary, ZONES } from "./warehouse.mjs";

const LEVELS = {
  1: {
    level: 1,
    name: "Short Aisles",
    width: 10,
    height: 8,
    robot_count: 3,
    shelf_count: 18,
    packing_station_count: 2,
    charging_dock_count: 2,
    rounds: 12,
    orders_per_wave: 4,
    urgent_rate: 0.2,
    robot_capacity: 4,
    robot_battery: 42,
    station_throughput: 4,
    charge_rate: 18,
    minimum_score: 6000,
    scoring: { pick_bonus: 82, urgent_bonus: 34, packing_bonus: 18, wave_clear_bonus: 110, distance_cost: 2, congestion_penalty: 28, battery_penalty: 36, late_penalty: 42 },
  },
  2: {
    level: 2,
    name: "Cross Dock",
    width: 14,
    height: 10,
    robot_count: 5,
    shelf_count: 32,
    packing_station_count: 3,
    charging_dock_count: 3,
    rounds: 16,
    orders_per_wave: 6,
    urgent_rate: 0.28,
    robot_capacity: 5,
    robot_battery: 52,
    station_throughput: 5,
    charge_rate: 20,
    minimum_score: 12000,
    scoring: { pick_bonus: 88, urgent_bonus: 42, packing_bonus: 20, wave_clear_bonus: 145, distance_cost: 2, congestion_penalty: 42, battery_penalty: 48, late_penalty: 55 },
  },
  3: {
    level: 3,
    name: "Dense Fulfillment",
    width: 18,
    height: 13,
    robot_count: 8,
    shelf_count: 58,
    packing_station_count: 4,
    charging_dock_count: 4,
    rounds: 22,
    orders_per_wave: 8,
    urgent_rate: 0.34,
    robot_capacity: 6,
    robot_battery: 64,
    station_throughput: 6,
    charge_rate: 22,
    minimum_score: 20500,
    scoring: { pick_bonus: 94, urgent_bonus: 50, packing_bonus: 24, wave_clear_bonus: 180, distance_cost: 2, congestion_penalty: 58, battery_penalty: 62, late_penalty: 70 },
  },
};

export function levelConfig(level, seed = 0) {
  const base = LEVELS[Number(level)];
  if (!base) throw new Error(`unknown Warehouse Picking level ${level}`);
  const cfg = clone(base);
  const warehouse = buildWarehouse(cfg, Number(seed) + cfg.level * 1009);
  Object.assign(cfg, warehouse);
  cfg.allowed_zones = [...ZONES];
  cfg.shelf_summary = publicShelfSummary(cfg.shelves);
  cfg.order_waves = buildOrderWaves(cfg, cfg.shelves, Number(seed) + cfg.level * 7919);
  cfg.order_count = cfg.order_waves.reduce((sum, wave) => sum + wave.orders.length, 0);
  cfg.skus = cfg.shelves.map((shelf) => shelf.sku);
  return cfg;
}
