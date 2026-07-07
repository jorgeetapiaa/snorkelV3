import {
  AURA_ROUNDS,
  ELEMENTS,
  REACTIONS,
  REACTIVE_ELEMENTS,
  STATUS,
} from "./data/elements.mjs";
import { BASE_RUNES, MAX_MODS, MOD_RUNES } from "./data/runes.mjs";

function baseRuneCatalog() {
  const catalog = {};
  for (const [id, entry] of Object.entries(BASE_RUNES)) {
    catalog[id] = {
      element: entry.element,
      power: entry.power,
      mana: entry.mana,
      cooldown: entry.cooldown,
    };
  }
  return catalog;
}

function modRuneCatalog() {
  const catalog = {};
  for (const [id, entry] of Object.entries(MOD_RUNES)) {
    catalog[id] = { ...entry };
  }
  return catalog;
}

function reactionTable() {
  const table = {};
  for (const [pair, entry] of Object.entries(REACTIONS)) {
    table[pair] = { name: entry.name, burst: entry.burst, status: entry.status };
  }
  return table;
}

function challengerView(challenger) {
  if (!challenger) return null;
  return {
    index: challenger.index,
    name: challenger.name,
    hp: challenger.max_hp,
    armor: challenger.armor,
    speed: challenger.speed,
    resist: { ...challenger.resist },
    weakness: challenger.weakness,
    resistance: challenger.resistance,
    attack_element: challenger.atk_element,
    attack_power: challenger.atk_power,
    attack_cooldown: challenger.atk_cooldown,
    bounty: challenger.bounty,
  };
}

export function publicState(game, serverInfo) {
  const run = game.run;
  const cfg = run.cfg;
  const complete = run.status === "complete";
  const current = complete ? null : run.challengers[run.bout];
  return {
    level: game.level,
    seed: game.seed,
    run_name: cfg.name,
    bouts_total: run.bouts,
    bout: complete ? run.bouts : run.bout + 1,
    status: run.status,
    end_reason: run.end_reason,
    score: run.score,
    minimum_score: cfg.minimum_score,
    defeated: run.defeated,
    bounty_total: run.bounty_total,
    rounds_total: run.rounds_total,
    mage: {
      hp: Math.max(0, Math.floor(run.mage_hp)),
      hp_max: run.mage_hp_max,
      armor: cfg.mage.armor,
      speed: cfg.mage.speed,
      mana_max: cfg.mage.mana_max,
      mana_regen: cfg.mage.mana_regen,
    },
    recover_fraction: cfg.recover_fraction,
    current_challenger: challengerView(current),
    roster: run.challengers.map(challengerView),
    pending_book: run.pending_book,
    last_duel: run.last_duel,
    forge_rules: {
      book_size: cfg.book_size,
      max_mods: MAX_MODS,
      round_cap: cfg.round_cap,
      aura_rounds: AURA_ROUNDS,
    },
    elements: [...ELEMENTS],
    reactive_elements: [...REACTIVE_ELEMENTS],
    base_runes: baseRuneCatalog(),
    mod_runes: modRuneCatalog(),
    reaction_table: reactionTable(),
    status_effects: STATUS,
    server_info: serverInfo(),
  };
}
