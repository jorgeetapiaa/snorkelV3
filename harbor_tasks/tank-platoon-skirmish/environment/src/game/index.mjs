import { badRequest, conflict } from "../http/errors.mjs";
import { clone } from "../util/clone.mjs";
import { roll } from "../util/rng.mjs";
import {
  AIM_BONUS,
  apDamage,
  clampHit,
  CONCEAL_AFTER_FIRE_HULL_DOWN,
  CONCEAL_AFTER_FIRE_OPEN,
  CONCEAL_DEFAULT,
  CONCEAL_HULL_DOWN,
  CONCEAL_MOVING,
  CONCEAL_SMOKE,
  ENEMY_ACC_FROM_CONCEAL,
  FLANK_ENEMY_ACC_BONUS,
  heDamage,
  AP_VS_SOFT,
  SMOKE_TURNS,
  SPOT_REVEAL,
  YOUR_ACC_FROM_CONCEAL,
} from "./combat.mjs";
import { generateEnemy } from "./data/enemies.mjs";
import { tankTemplate } from "./data/tanks.mjs";
import { levelConfig } from "./levels.mjs";
import { publicState } from "./stateView.mjs";

// Build the deterministic skirmish for a level and seed: the platoon the player
// commands and the full ordered gauntlet of enemies. Every enemy is generated from
// the seed and its index, so the whole gauntlet is fixed and foreseeable.
export function buildRun(level, seed) {
  const cfg = levelConfig(level);
  const numericSeed = Number(seed);
  const platoon = cfg.platoon.map((cls, i) => {
    const tpl = tankTemplate(cls);
    return {
      id: i,
      name: `${cls}-${i + 1}`,
      class: cls,
      hp: tpl.hp,
      max_hp: tpl.hp,
      hull_armor: tpl.hull_armor,
      turret_armor: tpl.turret_armor,
      gun_pen: tpl.gun_pen,
      ap_damage: tpl.ap_damage,
      he_damage: tpl.he_damage,
      accuracy: tpl.accuracy,
      optics: tpl.optics,
      gun_cooldown: tpl.gun_cooldown,
      ammo: { ...tpl.ammo },
      ammo_max: { ...tpl.ammo },
      alive: true,
    };
  });
  const gauntlet = [];
  for (let index = 0; index < cfg.engagements; index += 1) {
    gauntlet.push(generateEnemy(cfg, numericSeed, index));
  }
  return { cfg, platoon, gauntlet };
}

function freshStance() {
  return { hull_down: false, flanking: false, concealment: CONCEAL_DEFAULT, aim: 0, cooldown: 0, smoke_turns: 0 };
}

function liveEnemy(base) {
  return { ...clone(base), cooldown_remaining: 0, alive: true };
}

function platoonHp(platoon) {
  return platoon.reduce((total, t) => total + (t.alive ? t.hp : 0), 0);
}

export class TankPlatoonGame {
  constructor(seed, level, serverInfo) {
    this.seed = Number(seed);
    this.level = Number(level);
    this.serverInfo = serverInfo;
    const { cfg, platoon, gauntlet } = buildRun(this.level, this.seed);
    this.config = cfg;
    this.run = {
      seed: this.seed,
      cfg,
      platoon,
      gauntlet,
      active: 0,
      enemyIndex: 0,
      enemy: liveEnemy(gauntlet[0]),
      stance: freshStance(),
      engagementTurns: 0,
      turnCounter: 0,
      defeated: 0,
      bounty_total: 0,
      status: "active",
      end_reason: null,
      score: platoonHp(platoon),
      last_event: null,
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
    if (this.run.status === "complete") throw conflict("the skirmish is already complete");
    return resolveTurn(this.run, this.config, action);
  }

  publicState() {
    return publicState(this, this.serverInfo);
  }
}

function recomputeScore(run) {
  run.score = run.bounty_total + platoonHp(run.platoon);
}

function betweenEngagements(run, cfg) {
  for (const t of run.platoon) {
    if (!t.alive) continue;
    t.hp = Math.min(t.max_hp, t.hp + Math.floor(t.max_hp * cfg.repair_fraction));
    for (const kind of ["ap", "he", "smoke"]) {
      t.ammo[kind] = Math.min(t.ammo_max[kind], t.ammo[kind] + cfg.resupply[kind]);
    }
  }
}

function advanceEnemy(run, cfg) {
  run.enemyIndex += 1;
  if (run.enemyIndex >= run.gauntlet.length) {
    run.status = "complete";
    run.end_reason = "gauntlet_cleared";
    return;
  }
  betweenEngagements(run, cfg);
  run.enemy = liveEnemy(run.gauntlet[run.enemyIndex]);
  run.stance = freshStance();
  run.engagementTurns = 0;
}

// Resolve one decision. action is one of:
//   { type: "fire_ap" } / { type: "fire_he" }   fire the active tank's gun
//   { type: "smoke" }                            pop smoke for concealment
//   { type: "hull_down" }                        take a hull-down firing position
//   { type: "flank" }                            maneuver to hit the enemy's flank
//   { type: "spot" }                             reveal the enemy and steady the aim
//   { type: "switch", index }                    rotate another tank to the front
// Mutates run and returns a turn report.
export function resolveTurn(run, cfg, action) {
  if (run.status === "complete") throw conflict("the skirmish is already complete");
  run.turnCounter += 1;
  const active = run.platoon[run.active];
  const report = { turn: run.turnCounter, type: action.type, events: [] };

  if (!active.alive && action.type !== "switch") {
    throw conflict("the active tank is knocked out; switch to a live tank first");
  }

  if (action.type === "switch") {
    const idx = action.index;
    if (idx < 0 || idx >= run.platoon.length) throw badRequest("switch index out of range");
    const target = run.platoon[idx];
    if (!target.alive) throw conflict("that tank is knocked out");
    if (idx === run.active && active.alive) throw conflict("that tank is already at the front");
    run.active = idx;
    run.stance = freshStance();
    report.events.push({ kind: "switch", to: idx, name: target.name });
  } else if (action.type === "fire_ap" || action.type === "fire_he") {
    if (run.stance.cooldown > 0) throw conflict("the gun is still reloading");
    const kind = action.type === "fire_ap" ? "ap" : "he";
    if (active.ammo[kind] <= 0) throw conflict(`no ${kind} rounds remaining`);
    active.ammo[kind] -= 1;
    run.stance.cooldown = active.gun_cooldown;
    const hitChance = clampHit(active.accuracy + run.stance.aim - run.enemy.concealment * YOUR_ACC_FROM_CONCEAL);
    run.stance.aim = 0;
    const hit = roll(run.seed, run.turnCounter, 0) < hitChance;
    let damage = 0;
    let penetrated = false;
    if (hit) {
      const armor = run.stance.flanking ? run.enemy.side_armor : run.enemy.front_armor;
      if (kind === "ap") {
        damage = apDamage(active.gun_pen, armor, active.ap_damage);
        if (run.enemy.soft) damage = Math.floor(damage * AP_VS_SOFT);
        penetrated = damage > 0;
      } else {
        damage = heDamage(active.he_damage, armor);
        penetrated = true;
      }
      run.enemy.hp -= damage;
    }
    run.stance.concealment = run.stance.hull_down ? CONCEAL_AFTER_FIRE_HULL_DOWN : CONCEAL_AFTER_FIRE_OPEN;
    report.events.push({
      kind: "fire",
      ammo: kind,
      hit,
      damage,
      penetrated,
      flanking: run.stance.flanking,
      enemy_hp: Math.max(0, run.enemy.hp),
    });
  } else if (action.type === "smoke") {
    if (active.ammo.smoke <= 0) throw conflict("no smoke rounds remaining");
    active.ammo.smoke -= 1;
    run.stance.smoke_turns = SMOKE_TURNS;
    run.stance.concealment = CONCEAL_SMOKE;
    report.events.push({ kind: "smoke", turns: SMOKE_TURNS });
  } else if (action.type === "hull_down") {
    run.stance.hull_down = true;
    run.stance.flanking = false;
    run.stance.concealment = Math.max(run.stance.concealment, CONCEAL_HULL_DOWN);
    report.events.push({ kind: "hull_down" });
  } else if (action.type === "flank") {
    run.stance.flanking = true;
    run.stance.hull_down = false;
    run.stance.concealment = CONCEAL_MOVING;
    report.events.push({ kind: "flank" });
  } else if (action.type === "spot") {
    const reveal = SPOT_REVEAL + active.optics;
    run.enemy.concealment = Math.max(0, run.enemy.concealment - reveal);
    run.stance.aim = AIM_BONUS;
    report.events.push({ kind: "spot", enemy_concealment: run.enemy.concealment });
  } else {
    throw conflict("unknown action type");
  }

  run.last_event = report.events[report.events.length - 1] || null;

  if (run.enemy.alive && run.enemy.hp <= 0) {
    run.enemy.alive = false;
    run.defeated += 1;
    run.bounty_total += run.enemy.bounty;
    report.events.push({ kind: "enemy_destroyed", archetype: run.enemy.archetype, bounty: run.enemy.bounty });
    advanceEnemy(run, cfg);
    recomputeScore(run);
    return report;
  }

  if (run.enemy.alive) {
    if (run.stance.smoke_turns > 0) {
      report.events.push({ kind: "enemy_hold_fire", reason: "smoke" });
    } else if (run.enemy.cooldown_remaining <= 0) {
      const enemyHit = clampHit(
        run.enemy.accuracy -
          run.stance.concealment * ENEMY_ACC_FROM_CONCEAL +
          (run.stance.flanking ? FLANK_ENEMY_ACC_BONUS : 0),
      );
      const hit = roll(run.seed, run.turnCounter, 1) < enemyHit;
      let damage = 0;
      let penetrated = false;
      if (hit) {
        const yourArmor = run.stance.hull_down ? active.turret_armor : active.hull_armor;
        damage = apDamage(run.enemy.gun_pen, yourArmor, run.enemy.ap_damage);
        penetrated = damage > 0;
        active.hp -= damage;
        if (active.hp <= 0) {
          active.hp = 0;
          active.alive = false;
        }
      }
      run.enemy.cooldown_remaining = run.enemy.fire_cooldown;
      report.events.push({
        kind: "enemy_fire",
        hit,
        damage,
        penetrated,
        tank: active.name,
        tank_hp: active.hp,
        knocked_out: !active.alive,
      });
    }
  }

  if (run.stance.cooldown > 0) run.stance.cooldown -= 1;
  if (run.enemy.cooldown_remaining > 0) run.enemy.cooldown_remaining -= 1;
  if (run.stance.smoke_turns > 0) {
    run.stance.smoke_turns -= 1;
    if (run.stance.smoke_turns === 0) {
      run.stance.concealment = run.stance.hull_down ? CONCEAL_HULL_DOWN : CONCEAL_DEFAULT;
    }
  }

  run.engagementTurns += 1;
  if (run.engagementTurns >= cfg.turn_cap) {
    run.status = "complete";
    run.end_reason = "stalemate";
    recomputeScore(run);
    return report;
  }

  if (!run.platoon.some((t) => t.alive)) {
    run.status = "complete";
    run.end_reason = "platoon_lost";
  }
  recomputeScore(run);
  return report;
}
