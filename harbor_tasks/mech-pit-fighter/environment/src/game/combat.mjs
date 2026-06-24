import { roll } from "../util/rng.mjs";
import { mechData } from "./data/roster.mjs";
import { weaponData } from "./data/weapons.mjs";
import { computeStats, damage, effectiveGyro } from "./stats.mjs";

const ACTOR_PLAYER = 1;
const ACTOR_OPP = 2;
const KIND_ACCURACY = 1;
const KIND_DAMAGE = 2;
const KIND_CRIT = 3;

export function makeMech(id, level, slot) {
  const entry = mechData(id);
  const stats = computeStats(entry, level);
  return {
    slot,
    id,
    name: entry.name,
    class: entry.class,
    specialty: entry.specialty,
    level,
    stats,
    max_structure: stats.structure,
    structure: stats.structure,
    max_armor: stats.armor,
    armor: stats.armor,
    max_heat: stats.heat_capacity,
    heat: 0,
    weapons: entry.weapons.map((wid) => {
      const w = weaponData(wid);
      return { id: wid, class: w.class, damage: w.damage, accuracy: w.accuracy, heat: w.heat };
    }),
    guarded: false,
    shutdown: false,
    destroyed: false,
  };
}

// Deterministic point estimate of a weapon's raw damage against a defender, used
// by the enemy AI and by planners to compare options without consuming RNG.
export function estimateDamage(attacker, defender, weapon) {
  const result = damage(attacker, defender, weapon, 0.5, 1, { guarded: defender.guarded });
  return result.amount;
}

function bestWeaponIndex(mech, target) {
  let best = 0;
  let bestDamage = -1;
  mech.weapons.forEach((weapon, index) => {
    const est = estimateDamage(mech, target, weapon);
    if (est > bestDamage) {
      bestDamage = est;
      best = index;
    }
  });
  return best;
}

// Enemy decision: reboot when shut down, vent proactively when running hot, and
// otherwise fire the weapon with the highest estimated damage against the active
// mech, breaking ties by weapon slot order. The enemy does not switch and does
// not twist.
export function opponentChoose(opponent, target, run, cfg) {
  if (opponent.shutdown) return { type: "vent", index: 0 };
  if (opponent.heat >= opponent.max_heat * cfg.opponent_vent_fraction) {
    return { type: "vent", index: 0 };
  }
  return { type: "fire", index: bestWeaponIndex(opponent, target) };
}

// Armor soaks the shot before structure takes the overflow. A mech is destroyed
// when its structure reaches zero.
function applyDamage(defender, amount) {
  const toArmor = Math.min(defender.armor, amount);
  defender.armor -= toArmor;
  const overflow = amount - toArmor;
  if (overflow > 0) defender.structure = Math.max(0, defender.structure - overflow);
  if (defender.structure <= 0) defender.destroyed = true;
  return { armor_absorbed: toArmor, structure_lost: overflow };
}

function applyShot(run, attacker, defender, actor, weaponIndex, report) {
  const weapon = attacker.weapons[weaponIndex];
  attacker.heat += weapon.heat;
  if (attacker.heat >= attacker.max_heat) attacker.shutdown = true;

  const acc = roll(run.seed, run.wave, run.turn, actor, KIND_ACCURACY);
  if (acc >= weapon.accuracy / 100) {
    report.events.push({ actor, kind: "miss", weapon: weapon.id, heat: attacker.heat, overheated: attacker.shutdown });
    return 0;
  }
  const randomRoll = roll(run.seed, run.wave, run.turn, actor, KIND_DAMAGE);
  const critRoll = roll(run.seed, run.wave, run.turn, actor, KIND_CRIT);
  const dmg = damage(attacker, defender, weapon, randomRoll, critRoll, { guarded: defender.guarded });
  const split = applyDamage(defender, dmg.amount);
  report.events.push({
    actor,
    kind: "hit",
    weapon: weapon.id,
    class: weapon.class,
    damage: dmg.amount,
    multiplier: dmg.multiplier,
    crit: !!dmg.crit,
    armor_absorbed: split.armor_absorbed,
    structure_lost: split.structure_lost,
    heat: attacker.heat,
    overheated: attacker.shutdown,
    target_structure: defender.structure,
    target_armor: defender.armor,
  });
  return dmg.amount;
}

function ventMech(run, cfg, mech, actor, report) {
  const shed = Math.floor(mech.max_heat * cfg.vent_fraction);
  mech.heat = Math.max(0, mech.heat - shed);
  mech.shutdown = false;
  mech.guarded = true;
  report.events.push({ actor, kind: "vent", heat: mech.heat });
}

function twistMech(run, cfg, mech, actor, report) {
  const restored = Math.floor(mech.max_armor * cfg.twist_fraction);
  mech.armor = Math.min(mech.max_armor, mech.armor + restored);
  mech.guarded = true;
  report.events.push({ actor, kind: "twist", armor: mech.armor });
}

function applyOpponentAction(run, cfg, opponent, target, choice, report) {
  if (choice.type === "vent") {
    ventMech(run, cfg, opponent, ACTOR_OPP, report);
    return;
  }
  if (choice.type === "twist") {
    twistMech(run, cfg, opponent, ACTOR_OPP, report);
    return;
  }
  if (target.destroyed || target.structure <= 0) return;
  applyShot(run, opponent, target, ACTOR_OPP, choice.index, report);
}

// Resolve a fire exchange: both sides act in effective-gyro order (the player
// winning ties), so a faster mech can wreck a slower one before it pulls the
// trigger. The opponent may vent instead of firing.
function resolveExchange(run, cfg, player, opponent, playerAction, oppChoice, report) {
  const entries = [
    { actor: ACTOR_PLAYER, mech: player, target: opponent, action: playerAction },
    { actor: ACTOR_OPP, mech: opponent, target: player, action: oppChoice },
  ];
  entries.sort((a, b) => {
    const diff = effectiveGyro(b.mech) - effectiveGyro(a.mech);
    if (diff !== 0) return diff;
    return a.actor === ACTOR_PLAYER ? -1 : 1;
  });
  for (const entry of entries) {
    if (entry.mech.destroyed || entry.mech.structure <= 0) continue;
    if (entry.action.type === "vent") {
      ventMech(run, cfg, entry.mech, entry.actor, report);
      continue;
    }
    if (entry.action.type === "twist") {
      twistMech(run, cfg, entry.mech, entry.actor, report);
      continue;
    }
    if (entry.target.destroyed || entry.target.structure <= 0) continue;
    applyShot(run, entry.mech, entry.target, entry.actor, entry.action.index, report);
  }
}

// End-of-turn cooling. Every lance mech and the current opponent shed heat. The
// active mech and the opponent keep a shutdown flag until they actively vent
// (rebooting costs a turn), but a benched mech reboots on its own as it cools.
function coolDown(run, cfg) {
  for (let i = 0; i < run.lance.length; i += 1) {
    const mech = run.lance[i];
    if (mech.destroyed) continue;
    const rate = Math.floor(mech.max_heat * cfg.cool_fraction);
    mech.heat = Math.max(0, mech.heat - rate);
    if (i !== run.active && mech.heat < mech.max_heat) mech.shutdown = false;
  }
  if (run.opponent && !run.opponent.destroyed) {
    const rate = Math.floor(run.opponent.max_heat * cfg.cool_fraction);
    run.opponent.heat = Math.max(0, run.opponent.heat - rate);
  }
}

function firstSurvivor(lance) {
  return lance.findIndex((mech) => !mech.destroyed && mech.structure > 0);
}

// Recovery between bouts: surviving mechs repair a fraction of maximum structure,
// refit armor to full, vent all heat, and reboot. Wrecked mechs are not repaired.
function repairLance(run, cfg) {
  for (const mech of run.lance) {
    if (mech.destroyed || mech.structure <= 0) continue;
    mech.structure = Math.min(mech.max_structure, mech.structure + Math.floor(mech.max_structure * cfg.heal_fraction_between_bouts));
    mech.armor = mech.max_armor;
    mech.heat = 0;
    mech.shutdown = false;
    mech.guarded = false;
  }
}

// Advance to the next enemy after a wreck, or finish the run when the gauntlet is
// cleared. Returns the score earned from the wreck and clear bonus.
function advanceOpponent(run, cfg, report) {
  const defeated = run.opponent;
  run.defeated_count += 1;
  let earned = cfg.scoring.defeat_points + defeated.level * cfg.scoring.level_points;
  earned += cfg.scoring.clear_bonus * (run.wave + 1);
  report.events.push({ kind: "enemy_wrecked", mech: defeated.id, bout: run.wave + 1 });

  run.wave += 1;
  if (run.wave >= run.opponents.length) {
    run.opponent = null;
    run.status = "complete";
    run.end_reason = "cleared_all_bouts";
  } else {
    run.opponent = run.opponents[run.wave];
    repairLance(run, cfg);
  }
  return earned;
}

// End-of-run bonus for surviving mechs and their leftover structure.
export function finalBonus(run, cfg) {
  let structureSum = 0;
  let survivors = 0;
  for (const mech of run.lance) {
    if (!mech.destroyed && mech.structure > 0) {
      survivors += 1;
      structureSum += mech.structure / mech.max_structure;
    }
  }
  return Math.round(survivors * cfg.scoring.survivor_bonus + structureSum * cfg.scoring.structure_bonus);
}

// Resolve one decision. action is { type: "fire", index }, { type: "vent" },
// { type: "twist" }, or { type: "switch", index }. Mutates run, updates
// run.score, and returns a turn report. A forced switch (after a wreck) does not
// let the enemy fire.
export function resolveTurn(run, cfg, action) {
  const report = { bout: run.wave + 1, events: [], score_delta: 0 };
  const startScore = run.score;

  if (run.pending === "switch") {
    if (action.type !== "switch") {
      throw new Error("a wrecked mech must be replaced with a switch action");
    }
    run.active = action.index;
    run.pending = null;
    report.events.push({ kind: "forced_switch", to: run.lance[run.active].id });
    report.score_delta = run.score - startScore;
    return report;
  }

  const opponent = run.opponent;
  const player = run.lance[run.active];
  player.guarded = false;
  opponent.guarded = false;

  if (action.type === "switch") {
    run.active = action.index;
    const incoming = run.lance[run.active];
    incoming.guarded = false;
    report.events.push({ kind: "switch", to: incoming.id });
    const idx = bestWeaponIndex(opponent, incoming);
    applyShot(run, opponent, incoming, ACTOR_OPP, idx, report);
  } else if (action.type === "vent") {
    ventMech(run, cfg, player, ACTOR_PLAYER, report);
    applyOpponentAction(run, cfg, opponent, player, opponentChoose(opponent, player, run, cfg), report);
  } else if (action.type === "twist") {
    twistMech(run, cfg, player, ACTOR_PLAYER, report);
    applyOpponentAction(run, cfg, opponent, player, opponentChoose(opponent, player, run, cfg), report);
  } else {
    const oppChoice = opponentChoose(opponent, player, run, cfg);
    resolveExchange(run, cfg, player, opponent, action, oppChoice, report);
  }

  coolDown(run, cfg);

  if (run.opponent && (run.opponent.destroyed || run.opponent.structure <= 0)) {
    run.score += advanceOpponent(run, cfg, report);
  }

  if (run.status !== "complete") {
    const active = run.lance[run.active];
    if (active.destroyed || active.structure <= 0) {
      const next = firstSurvivor(run.lance);
      if (next < 0) {
        run.status = "complete";
        run.end_reason = "lance_wrecked";
      } else {
        run.pending = "switch";
      }
    }
  }

  run.turn += 1;
  if (run.status === "complete") {
    run.score += finalBonus(run, cfg);
  }
  report.score_delta = run.score - startScore;
  return report;
}
