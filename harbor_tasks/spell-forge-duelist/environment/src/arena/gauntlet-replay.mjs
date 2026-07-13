import { simulateDuel } from "./duel-core.mjs";
import { normalizeBook } from "./spellbook.mjs";

function requireNumber(value, label, minimum = 0) {
  if (typeof value !== "number" || !Number.isFinite(value) || value < minimum) {
    throw new Error(`${label} must be a number at least ${minimum}`);
  }
}

export function validateScenario(scenario) {
  if (!scenario || typeof scenario !== "object" || Array.isArray(scenario)) {
    throw new Error("scenario must be an object");
  }
  if (typeof scenario.scenario_id !== "string" || scenario.scenario_id.length === 0) {
    throw new Error("scenario_id must be a non-empty string");
  }
  for (const field of ["hp_max", "armor", "speed", "mana_max", "mana_regen"]) {
    requireNumber(scenario.mage?.[field], `mage.${field}`);
  }
  requireNumber(scenario.recover_fraction, "recover_fraction");
  if (scenario.recover_fraction > 1) throw new Error("recover_fraction must not exceed 1");
  for (const field of ["book_size", "max_mods", "round_cap", "forge_limit"]) {
    requireNumber(scenario.forge_rules?.[field], `forge_rules.${field}`, 1);
  }
  if (!Array.isArray(scenario.roster) || scenario.roster.length === 0) {
    throw new Error("roster must be a non-empty array");
  }
  scenario.roster.forEach((challenger, index) => {
    if (challenger.bout !== index + 1) throw new Error(`roster bout ${index + 1} is out of order`);
    for (const field of ["hp", "armor", "speed", "attack_power", "attack_cooldown", "bounty"]) {
      requireNumber(challenger[field], `roster[${index}].${field}`);
    }
    for (const element of ["fire", "frost", "storm"]) {
      requireNumber(challenger.resist?.[element], `roster[${index}].resist.${element}`);
    }
  });
  return scenario;
}

export function replaySchedule(rawScenario, plan) {
  const scenario = validateScenario(rawScenario);
  if (!plan || typeof plan !== "object" || Array.isArray(plan)) {
    throw new Error("plan must be an object");
  }
  if (plan.scenario_id !== scenario.scenario_id) throw new Error("scenario_id mismatch");
  if (!Array.isArray(plan.schedule) || plan.schedule.length !== scenario.roster.length) {
    throw new Error("schedule must contain exactly one entry per roster bout");
  }

  let mageHp = scenario.mage.hp_max;
  let book = null;
  let forgesUsed = 0;
  let bountyTotal = 0;
  let roundsTotal = 0;
  let defeated = 0;

  for (let index = 0; index < scenario.roster.length; index += 1) {
    const entry = plan.schedule[index];
    if (!entry || entry.bout !== index + 1) throw new Error(`schedule bout ${index + 1} is missing`);
    const keys = Object.keys(entry).sort().join(",");
    if (keys !== "book,bout") throw new Error("schedule entries may contain only bout and book");
    if (entry.book !== null) {
      book = normalizeBook(entry.book, scenario.forge_rules);
      forgesUsed += 1;
      if (forgesUsed > scenario.forge_rules.forge_limit) {
        throw new Error("schedule exceeds the forge limit");
      }
    }
    if (book === null) throw new Error("the first bout must forge a spellbook");

    const outcome = simulateDuel(mageHp, scenario.roster[index], book, scenario);
    roundsTotal += outcome.rounds;
    if (!outcome.won) {
      return {
        scenario_id: scenario.scenario_id,
        status: "failed",
        end_reason: outcome.stalled ? "stalled" : "defeated",
        defeated,
        forges_used: forgesUsed,
        mage_hp: outcome.mage_hp,
        bounty_total: bountyTotal,
        rounds_total: roundsTotal,
        score: bountyTotal + outcome.mage_hp,
      };
    }

    defeated += 1;
    bountyTotal += scenario.roster[index].bounty;
    mageHp = outcome.mage_hp;
    if (index + 1 < scenario.roster.length) {
      const recovery = Math.floor(scenario.mage.hp_max * scenario.recover_fraction);
      mageHp = Math.min(scenario.mage.hp_max, mageHp + recovery);
    }
  }

  return {
    scenario_id: scenario.scenario_id,
    status: "complete",
    end_reason: "gauntlet_cleared",
    defeated,
    forges_used: forgesUsed,
    mage_hp: mageHp,
    bounty_total: bountyTotal,
    rounds_total: roundsTotal,
    score: bountyTotal + mageHp,
  };
}
