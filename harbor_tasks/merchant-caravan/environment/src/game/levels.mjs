import { clone } from "../util/clone.mjs";

// Per-level configuration. Each level fixes the circuit of towns the caravan
// loops through, the number of stops (legs) in the run, the starting gold, the
// starting cargo capacity and how much a wagon adds, the guard and wagon prices,
// the journey-hazard chances and severities, and the score bar. The itinerary,
// the markets at each stop, and the hazard on each journey are all drawn
// deterministically from the run seed (see index.mjs), so each seed is a
// different but fully reproducible trading run.
const ECONOMY = {
  start_capacity: 40,
  start_guards: 0,
  wagon_capacity: 20,
  guard_base_cost: 120,
  wagon_base_cost: 150,
};

const LEVELS = {
  1: {
    level: 1,
    name: "The King's Road",
    circuit: ["rivergate", "kingsreach", "coldharbor", "sunmarket"],
    legs: 8,
    start_gold: 500,
    event_knobs: { clear_chance: 0.6, raid_chance: 0.25, raid_base: 0.2, toll_rate: 2 },
    minimum_score: 1300,
  },
  2: {
    level: 2,
    name: "The Long Circuit",
    circuit: ["rivergate", "highfen", "sunmarket", "kingsreach", "coldharbor"],
    legs: 12,
    start_gold: 600,
    event_knobs: { clear_chance: 0.5, raid_chance: 0.3, raid_base: 0.25, toll_rate: 3 },
    minimum_score: 3000,
  },
  3: {
    level: 3,
    name: "The Grand Tour",
    circuit: ["rivergate", "highfen", "sunmarket", "coldharbor", "ashford", "kingsreach"],
    legs: 16,
    start_gold: 700,
    event_knobs: { clear_chance: 0.45, raid_chance: 0.32, raid_base: 0.28, toll_rate: 4 },
    minimum_score: 5500,
  },
};

export function levelConfig(level) {
  const base = LEVELS[Number(level)];
  if (!base) throw new Error(`unknown Merchant Caravan level ${level}`);
  return clone({ ...ECONOMY, ...base });
}
