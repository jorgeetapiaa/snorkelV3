import { conflict } from "../http/errors.mjs";
import { rollInt } from "../util/rng.mjs";
import { resolveTurn } from "./combat.mjs";
import { UNIT_IDS, UNITS } from "./data/units.mjs";
import { levelConfig } from "./levels.mjs";
import { shopOffers } from "./shop.mjs";
import { publicState } from "./stateView.mjs";

const KIND_ENEMY_UNIT = 4;

// Build one enemy squad for a round. Units are drawn deterministically from the
// roster within the round's tier band, at the round's star level (premium tiers
// are capped to lower stars so a deep round is not a wall of three-star fives).
function buildEnemyBoard(seed, roundIndex, schedule) {
  const pool = UNIT_IDS.filter((id) => {
    const cost = UNITS[id].cost;
    return cost <= schedule.tier_ceil && cost >= schedule.tier_floor;
  });
  const units = [];
  for (let slot = 0; slot < schedule.size; slot += 1) {
    const id = pool[rollInt(pool.length, seed, roundIndex, slot, KIND_ENEMY_UNIT)];
    let star = schedule.star;
    const cost = UNITS[id].cost;
    if (cost >= 4) star = Math.min(star, 2);
    if (cost >= 5) star = 1;
    units.push({ id, star });
  }
  return { units };
}

// Build the deterministic enemy gauntlet and opening shop for a level and seed.
export function buildRun(level, seed) {
  const cfg = levelConfig(level);
  const numericSeed = Number(seed);
  const enemies = cfg.enemy_schedule.map((schedule, index) =>
    buildEnemyBoard(numericSeed, index, schedule),
  );
  const shop = shopOffers(numericSeed, 0, 0, cfg.start_level, cfg.shop_size);
  return { cfg, enemies, shop };
}

export class AutoBattlerGame {
  constructor(seed, level, serverInfo) {
    this.seed = Number(seed);
    this.level = Number(level);
    this.serverInfo = serverInfo;
    const { cfg, enemies, shop } = buildRun(this.level, this.seed);
    this.config = cfg;
    this.run = {
      seed: this.seed,
      cfg,
      enemies,
      level: cfg.start_level,
      xp: 0,
      gold: cfg.start_gold,
      health: cfg.start_health,
      round: 0,
      roster: [],
      shop,
      rollCount: 0,
      streak: 0,
      score: 0,
      wins: 0,
      status: "active",
      end_reason: null,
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
