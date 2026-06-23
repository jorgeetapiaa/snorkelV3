import { roll } from "../util/rng.mjs";
import { mageData } from "./data/roster.mjs";
import { spellData } from "./data/spells.mjs";
import { computeStats, damage, effectiveFocus, OVERCAST_RECOIL } from "./stats.mjs";

const ACTOR_PLAYER = 1;
const ACTOR_OPP = 2;
const KIND_ACCURACY = 1;
const KIND_DAMAGE = 2;
const KIND_CRIT = 3;

export function makeMage(id, level, slot) {
  const entry = mageData(id);
  const stats = computeStats(entry, level);
  return {
    slot,
    id,
    name: entry.name,
    ward: entry.ward,
    specialty: entry.specialty,
    level,
    stats,
    max_vitality: stats.vitality,
    vitality: stats.vitality,
    max_mana: stats.mana,
    mana: stats.mana,
    spells: entry.spells.map((sid) => {
      const s = spellData(sid);
      return { id: sid, element: s.element, kind: s.kind, power: s.power, accuracy: s.accuracy, mana_cost: s.mana_cost };
    }),
    meditated: false,
    dead: false,
    just_channeled: false,
  };
}

function other(side) {
  return side === "player" ? "opponent" : "player";
}

// Deterministic point estimate of a spell's damage against a defender, used by
// the enemy AI and by planners to compare options without consuming RNG.
export function estimateDamage(attacker, defender, spell) {
  const miscast = attacker.mana < spell.mana_cost;
  const result = damage(attacker, defender, spell, 0.5, 1, {
    miscast,
    guarded: defender.meditated,
    channeled: spell.kind === "channel",
  });
  return result.amount;
}

function bestInstantIndex(mage, target) {
  let best = 0;
  let bestDamage = -1;
  mage.spells.forEach((spell, index) => {
    if (spell.kind !== "instant") return;
    const est = estimateDamage(mage, target, spell);
    if (est > bestDamage) {
      bestDamage = est;
      best = index;
    }
  });
  return best;
}

function cheapestCost(mage) {
  return mage.spells.reduce((min, s) => Math.min(min, s.mana_cost), Infinity);
}

// Enemy decision: meditate to recover when drained, commit a channeled nuke when
// it holds the mana and is not freshly off a channel and is healthy enough to
// risk forfeiting initiative (which telegraphs an interrupt window to the
// player), otherwise cast the instant spell with the highest estimated damage,
// breaking ties by spellbook order.
export function opponentChoose(opponent, target, run, cfg) {
  const meditateFloor = Math.floor(opponent.max_mana * cfg.opponent_meditate_fraction);
  if (opponent.mana < meditateFloor && opponent.mana < cheapestCost(opponent)) {
    return { type: "meditate", index: 0 };
  }
  const channels = opponent.spells
    .map((spell, index) => ({ spell, index }))
    .filter((entry) => entry.spell.kind === "channel");
  if (
    channels.length > 0 &&
    !opponent.just_channeled &&
    opponent.vitality > opponent.max_vitality * cfg.opponent_channel_vitality
  ) {
    const affordable = channels.find((entry) => opponent.mana >= entry.spell.mana_cost);
    if (affordable) return { type: "channel", index: affordable.index };
  }
  return { type: "cast", index: bestInstantIndex(opponent, target) };
}

// Pay a spell's mana. Returns true if the cast is a miscast (mana was short),
// which drains the pool to empty and recoils onto the caster in resolveHit.
function payCast(mage, spell) {
  const miscast = mage.mana < spell.mana_cost;
  mage.mana = Math.max(0, mage.mana - spell.mana_cost);
  return miscast;
}

function resolveHit(run, attacker, defender, actor, ownerSide, spell, channeled, miscast, report) {
  const acc = roll(run.seed, run.wave, run.turn, actor, KIND_ACCURACY);
  if (acc >= spell.accuracy / 100) {
    report.events.push({ actor, kind: "miss", spell: spell.id });
    return 0;
  }
  const randomRoll = roll(run.seed, run.wave, run.turn, actor, KIND_DAMAGE);
  const critRoll = roll(run.seed, run.wave, run.turn, actor, KIND_CRIT);
  const dmg = damage(attacker, defender, spell, randomRoll, critRoll, {
    miscast,
    guarded: defender.meditated,
    channeled,
  });
  defender.vitality = Math.max(0, defender.vitality - dmg.amount);
  if (defender.vitality <= 0) defender.dead = true;
  let recoil = 0;
  if (miscast) {
    recoil = Math.floor(attacker.max_vitality * OVERCAST_RECOIL);
    attacker.vitality = Math.max(0, attacker.vitality - recoil);
    if (attacker.vitality <= 0) attacker.dead = true;
  }
  report.events.push({
    actor,
    kind: "hit",
    spell: spell.id,
    element: spell.element,
    damage: dmg.amount,
    multiplier: dmg.multiplier,
    crit: !!dmg.crit,
    miscast,
    channeled,
    recoil,
    target_vitality: defender.vitality,
  });
  return dmg.amount;
}

function castInstant(run, attacker, defender, actor, ownerSide, spellIndex, report) {
  const spell = attacker.spells[spellIndex];
  const miscast = payCast(attacker, spell);
  attacker.just_channeled = false;
  return resolveHit(run, attacker, defender, actor, ownerSide, spell, false, miscast, report);
}

function meditateMage(run, cfg, mage, actor, report) {
  const regen = Math.floor(mage.max_mana * cfg.meditate_regen_fraction);
  mage.mana = Math.min(mage.max_mana, mage.mana + regen);
  mage.meditated = true;
  mage.just_channeled = false;
  report.events.push({ actor, kind: "meditate", mana: mage.mana });
}

// Resolve a turn where the player cast, channeled, or meditated. Both sides act;
// non-channel actions go in effective-focus order (the player winning ties),
// while a channel always resolves last. Before a channel lands, if its caster
// already took at least the interrupt threshold of damage this turn, the channel
// is interrupted: the mana is spent but the spell is lost.
function resolveRace(run, cfg, player, opponent, playerAction, oppChoice, report) {
  const entries = [
    { side: "player", actor: ACTOR_PLAYER, ownerSide: "player", mage: player, target: opponent, action: playerAction },
    { side: "opponent", actor: ACTOR_OPP, ownerSide: "opponent", mage: opponent, target: player, action: oppChoice },
  ];
  const priority = (entry) => (entry.action.type === "channel" ? -1e9 : effectiveFocus(entry.mage));
  entries.sort((a, b) => {
    const diff = priority(b) - priority(a);
    if (diff !== 0) return diff;
    return a.side === "player" ? -1 : 1;
  });

  const dmgTaken = { player: 0, opponent: 0 };
  for (const entry of entries) {
    if (entry.mage.dead || entry.mage.vitality <= 0) continue;
    if (entry.action.type === "meditate") {
      meditateMage(run, cfg, entry.mage, entry.actor, report);
      continue;
    }
    const spell = entry.mage.spells[entry.action.index];
    if (entry.action.type === "channel") {
      const miscast = payCast(entry.mage, spell);
      entry.mage.just_channeled = true;
      const threshold = Math.floor(entry.mage.max_vitality * cfg.interrupt_fraction);
      if (dmgTaken[entry.side] >= threshold) {
        report.events.push({ actor: entry.actor, kind: "interrupted", spell: spell.id });
        continue;
      }
      if (entry.target.dead || entry.target.vitality <= 0) continue;
      const dealt = resolveHit(run, entry.mage, entry.target, entry.actor, entry.ownerSide, spell, true, miscast, report);
      dmgTaken[other(entry.side)] += dealt;
    } else {
      if (entry.target.dead || entry.target.vitality <= 0) continue;
      const dealt = castInstant(run, entry.mage, entry.target, entry.actor, entry.ownerSide, entry.action.index, report);
      dmgTaken[other(entry.side)] += dealt;
    }
  }
}

function firstSurvivor(coven) {
  return coven.findIndex((mage) => !mage.dead && mage.vitality > 0);
}

// Recovery between duels: surviving mages restore a fraction of maximum vitality
// and refill mana. Fallen mages are not recovered.
function recoverCoven(run, cfg) {
  for (const mage of run.coven) {
    if (mage.dead || mage.vitality <= 0) continue;
    mage.vitality = Math.min(mage.max_vitality, mage.vitality + Math.floor(mage.max_vitality * cfg.heal_fraction_between_duels));
    mage.mana = mage.max_mana;
    mage.meditated = false;
    mage.just_channeled = false;
  }
}

// Advance to the next challenger after a defeat, or finish the run when the
// gauntlet is cleared. Returns the score earned from the defeat and clear bonus.
function advanceOpponent(run, cfg, report) {
  const defeated = run.opponent;
  run.defeated_count += 1;
  let earned = cfg.scoring.defeat_points + defeated.level * cfg.scoring.level_points;
  earned += cfg.scoring.clear_bonus * (run.wave + 1);
  report.events.push({ kind: "enemy_defeated", mage: defeated.id, duel: run.wave + 1 });

  run.wave += 1;
  if (run.wave >= run.opponents.length) {
    run.opponent = null;
    run.status = "complete";
    run.end_reason = "cleared_all_duels";
  } else {
    run.opponent = run.opponents[run.wave];
    recoverCoven(run, cfg);
  }
  return earned;
}

// End-of-run bonus for surviving mages and their leftover vitality.
export function finalBonus(run, cfg) {
  let vitalitySum = 0;
  let survivors = 0;
  for (const mage of run.coven) {
    if (!mage.dead && mage.vitality > 0) {
      survivors += 1;
      vitalitySum += mage.vitality / mage.max_vitality;
    }
  }
  return Math.round(survivors * cfg.scoring.survivor_bonus + vitalitySum * cfg.scoring.vitality_bonus);
}

// Resolve one decision. action is { type: "cast", index }, { type: "channel",
// index }, { type: "meditate" }, or { type: "switch", index }. Mutates run,
// updates run.score, and returns a turn report. A forced switch (after a mage
// falls) does not let the enemy act.
export function resolveTurn(run, cfg, action) {
  const report = { duel: run.wave + 1, events: [], score_delta: 0 };
  const startScore = run.score;

  if (run.pending === "switch") {
    if (action.type !== "switch") {
      throw new Error("a fallen mage must be replaced with a switch action");
    }
    run.active = action.index;
    run.pending = null;
    report.events.push({ kind: "forced_switch", to: run.coven[run.active].id });
    report.score_delta = run.score - startScore;
    return report;
  }

  const opponent = run.opponent;
  const player = run.coven[run.active];
  player.meditated = false;
  opponent.meditated = false;

  if (action.type === "switch") {
    run.active = action.index;
    const incoming = run.coven[run.active];
    incoming.meditated = false;
    report.events.push({ kind: "switch", to: incoming.id });
    const idx = bestInstantIndex(opponent, incoming);
    castInstant(run, opponent, incoming, ACTOR_OPP, "opponent", idx, report);
  } else {
    const oppChoice = opponentChoose(opponent, player, run, cfg);
    resolveRace(run, cfg, player, opponent, action, oppChoice, report);
  }

  if (run.opponent && (run.opponent.dead || run.opponent.vitality <= 0)) {
    run.score += advanceOpponent(run, cfg, report);
  }

  if (run.status !== "complete") {
    const active = run.coven[run.active];
    if (active.dead || active.vitality <= 0) {
      const next = firstSurvivor(run.coven);
      if (next < 0) {
        run.status = "complete";
        run.end_reason = "coven_fallen";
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
