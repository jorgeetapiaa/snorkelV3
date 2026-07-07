import { badRequest } from "../http/errors.mjs";
import { KINDLE_STATUS } from "./data/elements.mjs";
import {
  BASE_RUNES,
  FOCUSED_POWER_BONUS,
  FOCUSED_STATUS_BONUS_ROUNDS,
  MAX_MODS,
  MOD_RUNES,
  UNSTABLE_MULT,
  baseRune,
  modRune,
} from "./data/runes.mjs";

const BASE_SET = new Set(Object.keys(BASE_RUNES));
const MOD_SET = new Set(Object.keys(MOD_RUNES));

// Turn one { base, mods } specification into the resolved spell used in combat.
// Power starts from the base rune and is scaled by amplify, by the focused-brand
// synergy (pierce and kindle together), and by the unstable penalty (amplify and
// twin together). twin splits the spell into two reduced strikes. hasten shortens
// the cooldown. kindle attaches the base element's lingering status.
export function compileSpell(spec) {
  const base = baseRune(spec.base);
  const mods = spec.mods || [];
  const has = (id) => mods.includes(id);

  let power = base.power;
  let cooldown = base.cooldown;
  let mana = base.mana;
  for (const id of mods) mana += modRune(id).mana;

  if (has("amplify")) power *= MOD_RUNES.amplify.power_mult;
  if (has("hasten")) cooldown += MOD_RUNES.hasten.cooldown_delta;
  cooldown = Math.max(0, cooldown);

  const twin = has("twin");
  const strikes = twin ? MOD_RUNES.twin.strikes : 1;
  const strikeMult = twin ? MOD_RUNES.twin.strike_mult : 1;

  const focused = has("pierce") && has("kindle");
  const unstable = has("amplify") && has("twin");
  if (focused) power *= 1 + FOCUSED_POWER_BONUS;
  if (unstable) power *= UNSTABLE_MULT;

  let kindleStatus = null;
  if (has("kindle")) {
    const template = KINDLE_STATUS[base.element];
    if (template) {
      kindleStatus = {
        kind: template.kind,
        rounds: template.rounds + (focused ? FOCUSED_STATUS_BONUS_ROUNDS : 0),
      };
    }
  }

  return {
    base: base.id,
    element: base.element,
    mods: [...mods],
    power,
    strikes,
    per_strike_power: power * strikeMult,
    mana,
    cooldown,
    pierce: has("pierce"),
    kindle_status: kindleStatus,
    focused,
    unstable,
  };
}

// Validate a spellbook payload and return a normalized list of { base, mods }
// specs. Throws a 400 for any malformed entry.
export function validateBook(bookPayload, cfg) {
  if (!Array.isArray(bookPayload) || bookPayload.length < 1) {
    throw badRequest("book must be a non-empty array of spells");
  }
  if (bookPayload.length > cfg.book_size) {
    throw badRequest(`book may hold at most ${cfg.book_size} spells`);
  }
  const normalized = [];
  for (const entry of bookPayload) {
    if (!entry || typeof entry !== "object" || Array.isArray(entry)) {
      throw badRequest("each spell must be an object with a base and optional mods");
    }
    if (typeof entry.base !== "string" || !BASE_SET.has(entry.base)) {
      throw badRequest(`spell.base must be one of: ${[...BASE_SET].join(", ")}`);
    }
    const mods = entry.mods === undefined ? [] : entry.mods;
    if (!Array.isArray(mods)) {
      throw badRequest("spell.mods must be an array of modifier rune ids");
    }
    if (mods.length > MAX_MODS) {
      throw badRequest(`a spell may carry at most ${MAX_MODS} modifiers`);
    }
    const seen = new Set();
    for (const id of mods) {
      if (typeof id !== "string" || !MOD_SET.has(id)) {
        throw badRequest(`spell.mods entries must be one of: ${[...MOD_SET].join(", ")}`);
      }
      if (seen.has(id)) throw badRequest(`duplicate modifier ${id} on one spell`);
      seen.add(id);
    }
    normalized.push({ base: entry.base, mods: [...mods] });
  }
  return normalized;
}
