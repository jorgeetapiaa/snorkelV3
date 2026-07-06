import { conflict } from "../http/errors.mjs";
import { roll } from "../util/rng.mjs";
import { resolveTurn } from "./trade.mjs";
import { GOOD_IDS } from "./data/goods.mjs";
import { levelConfig } from "./levels.mjs";
import { buildMarket } from "./pricing.mjs";
import { publicState } from "./stateView.mjs";

const KIND_EVENT = 5;
const KIND_MAGNITUDE = 9;

// The itinerary is the town visited at each stop: the circuit repeated until the
// run has `legs` stops, so longer runs revisit towns whose prices have since
// moved.
function buildItinerary(cfg) {
  const itinerary = [];
  for (let i = 0; i < cfg.legs; i += 1) {
    itinerary.push(cfg.circuit[i % cfg.circuit.length]);
  }
  return itinerary;
}

// One journey's hazard, keyed to the seed and journey index. A roll selects clear
// vs raid vs toll by the level's chances, and a second roll sets the magnitude
// that scales the severity.
function buildEvent(seed, journey, cfg) {
  const knobs = cfg.event_knobs;
  const pick = roll(seed, journey, KIND_EVENT);
  const magnitude = roll(seed, journey, KIND_MAGNITUDE);
  if (pick < knobs.clear_chance) {
    return { journey, kind: "clear", magnitude: 0 };
  }
  if (pick < knobs.clear_chance + knobs.raid_chance) {
    return { journey, kind: "raid", magnitude };
  }
  return { journey, kind: "toll", magnitude };
}

// Build the deterministic itinerary, per-stop markets, and per-journey hazards for
// a level and seed.
export function buildRun(level, seed) {
  const cfg = levelConfig(level);
  const numericSeed = Number(seed);
  const itinerary = buildItinerary(cfg);
  const markets = itinerary.map((town, leg) => buildMarket(town, leg, numericSeed));
  const events = [];
  for (let journey = 0; journey < cfg.legs - 1; journey += 1) {
    events.push(buildEvent(numericSeed, journey, cfg));
  }
  return { cfg, legs: cfg.legs, itinerary, markets, events };
}

function emptyCargo() {
  const cargo = {};
  for (const good of GOOD_IDS) cargo[good] = 0;
  return cargo;
}

export class MerchantCaravanGame {
  constructor(seed, level, serverInfo) {
    this.seed = Number(seed);
    this.level = Number(level);
    this.serverInfo = serverInfo;
    const { cfg, legs, itinerary, markets, events } = buildRun(this.level, this.seed);
    this.config = cfg;
    this.run = {
      seed: this.seed,
      cfg,
      legs,
      itinerary,
      markets,
      events,
      leg: 0,
      gold: cfg.start_gold,
      capacity: cfg.start_capacity,
      guards: cfg.start_guards,
      wagons: 0,
      cargo: emptyCargo(),
      cargo_weight: 0,
      status: "active",
      end_reason: null,
      score: cfg.start_gold,
      legs_traveled: 0,
      tolls_paid: 0,
      raided_units: 0,
      spoiled_units: 0,
    };
  }

  get status() {
    return this.run.status;
  }

  get end_reason() {
    return this.run.end_reason;
  }

  get score() {
    return this.run.score;
  }

  act(action) {
    if (this.run.status === "complete") {
      throw conflict("the run is already complete");
    }
    return resolveTurn(this.run, this.config, action);
  }

  publicState() {
    return publicState(this, this.serverInfo);
  }
}
