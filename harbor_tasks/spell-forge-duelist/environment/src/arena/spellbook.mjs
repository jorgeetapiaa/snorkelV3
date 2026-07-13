import {
  BASE_RUNES,
  KINDLE_STATUS,
  MAX_MODIFIERS,
  MOD_RUNES,
  SYNERGY_RULES,
} from "./rune-catalog.mjs";

const BASE_IDS = new Set(Object.keys(BASE_RUNES));
const MOD_IDS = new Set(Object.keys(MOD_RUNES));

export function normalizeBook(payload, rules) {
  if (!Array.isArray(payload) || payload.length < 1 || payload.length > rules.book_size) {
    throw new Error(`book must contain between 1 and ${rules.book_size} spells`);
  }

  return payload.map((entry) => {
    if (!entry || typeof entry !== "object" || Array.isArray(entry)) {
      throw new Error("each spell must be an object");
    }
    if (!BASE_IDS.has(entry.base)) throw new Error(`unknown base rune: ${entry.base}`);
    const mods = entry.mods === undefined ? [] : entry.mods;
    if (!Array.isArray(mods) || mods.length > MAX_MODIFIERS) {
      throw new Error(`spell mods must be an array of at most ${MAX_MODIFIERS} entries`);
    }
    if (new Set(mods).size !== mods.length || mods.some((id) => !MOD_IDS.has(id))) {
      throw new Error("spell modifiers must be distinct known rune ids");
    }
    return { base: entry.base, mods: [...mods] };
  });
}

export function compileSpell(spec) {
  const base = BASE_RUNES[spec.base];
  const mods = spec.mods ?? [];
  const has = (id) => mods.includes(id);

  let power = base.power;
  let cooldown = base.cooldown;
  let mana = base.mana;
  for (const id of mods) mana += MOD_RUNES[id].mana;
  if (has("amplify")) power *= MOD_RUNES.amplify.power_multiplier;
  if (has("hasten")) cooldown += MOD_RUNES.hasten.cooldown_delta;

  const focused = has("pierce") && has("kindle");
  const unstable = has("amplify") && has("twin");
  if (focused) power *= 1 + SYNERGY_RULES.focused_power_bonus;
  if (unstable) power *= SYNERGY_RULES.unstable_multiplier;

  const strikes = has("twin") ? MOD_RUNES.twin.strikes : 1;
  const strikeMultiplier = has("twin") ? MOD_RUNES.twin.strike_multiplier : 1;
  const template = has("kindle") ? KINDLE_STATUS[base.element] : null;
  const kindleStatus = template
    ? {
        kind: template.kind,
        rounds: template.rounds + (focused ? SYNERGY_RULES.focused_status_bonus_rounds : 0),
      }
    : null;

  return {
    element: base.element,
    mana,
    cooldown: Math.max(0, cooldown),
    strikes,
    per_strike_power: power * strikeMultiplier,
    pierce: has("pierce"),
    kindle_status: kindleStatus,
  };
}
