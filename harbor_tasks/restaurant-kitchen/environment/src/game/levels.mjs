import { clone } from "../util/clone.mjs";
import { buildDeliveryRushes, buildKitchen, LINES, publicMenuSummary } from "./kitchen.mjs";

const LEVELS = {
  1: {
    level: 1,
    name: "Lunch Rush",
    menu_item_count: 10,
    cook_count: 3,
    prep_stations_per_line: 1,
    oven_count: 2,
    expedite_lanes: 2,
    rushes: 12,
    tickets_per_rush: 4,
    rush_rate: 0.22,
    prep_throughput: 4,
    oven_capacity: 3,
    oven_bake_rate: 2,
    minimum_score: 3100,
    scoring: {
      dish_bonus: 78,
      rush_bonus: 36,
      delivery_bonus: 16,
      plating_bonus: 14,
      rush_clear_bonus: 105,
      travel_cost: 2,
      prep_congestion_penalty: 26,
      oven_wait_penalty: 24,
      spoilage_penalty: 44,
      late_penalty: 40,
    },
  },
  2: {
    level: 2,
    name: "Dinner Service",
    menu_item_count: 12,
    cook_count: 5,
    prep_stations_per_line: 1,
    oven_count: 3,
    expedite_lanes: 3,
    rushes: 16,
    tickets_per_rush: 6,
    rush_rate: 0.3,
    prep_throughput: 5,
    oven_capacity: 4,
    oven_bake_rate: 2,
    minimum_score: 7000,
    scoring: {
      dish_bonus: 84,
      rush_bonus: 44,
      delivery_bonus: 18,
      plating_bonus: 16,
      rush_clear_bonus: 140,
      travel_cost: 2,
      prep_congestion_penalty: 38,
      oven_wait_penalty: 32,
      spoilage_penalty: 52,
      late_penalty: 52,
    },
  },
  3: {
    level: 3,
    name: "Weekend Brigade",
    menu_item_count: 12,
    cook_count: 8,
    prep_stations_per_line: 2,
    oven_count: 4,
    expedite_lanes: 4,
    rushes: 22,
    tickets_per_rush: 8,
    rush_rate: 0.36,
    prep_throughput: 6,
    oven_capacity: 5,
    oven_bake_rate: 3,
    minimum_score: 13800,
    scoring: {
      dish_bonus: 90,
      rush_bonus: 52,
      delivery_bonus: 22,
      plating_bonus: 18,
      rush_clear_bonus: 175,
      travel_cost: 2,
      prep_congestion_penalty: 52,
      oven_wait_penalty: 42,
      spoilage_penalty: 64,
      late_penalty: 66,
    },
  },
};

export function levelConfig(level, seed = 0) {
  const base = LEVELS[Number(level)];
  if (!base) throw new Error(`unknown Restaurant Kitchen level ${level}`);
  const cfg = clone(base);
  const kitchen = buildKitchen(cfg, Number(seed) + cfg.level * 1009);
  Object.assign(cfg, kitchen);
  cfg.allowed_lines = [...LINES];
  cfg.menu_summary = publicMenuSummary(cfg.menu);
  cfg.delivery_rushes = buildDeliveryRushes(cfg, cfg.menu, Number(seed) + cfg.level * 7919);
  cfg.ticket_count = cfg.delivery_rushes.reduce((sum, rush) => sum + rush.tickets.length, 0);
  return cfg;
}
