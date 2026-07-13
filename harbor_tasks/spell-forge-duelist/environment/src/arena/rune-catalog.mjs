export const BASE_RUNES = Object.freeze({
  ember: { element: "fire", power: 20, mana: 3, cooldown: 1 },
  frost_shard: { element: "frost", power: 18, mana: 3, cooldown: 1 },
  spark: { element: "storm", power: 19, mana: 3, cooldown: 1 },
  flare: { element: "fire", power: 34, mana: 7, cooldown: 2 },
  glacier: { element: "frost", power: 32, mana: 7, cooldown: 2 },
  thunderhead: { element: "storm", power: 33, mana: 7, cooldown: 2 },
  force_bolt: { element: "force", power: 22, mana: 4, cooldown: 1 },
});

export const MOD_RUNES = Object.freeze({
  amplify: { mana: 3, power_multiplier: 1.4 },
  pierce: { mana: 2 },
  hasten: { mana: 2, cooldown_delta: -1 },
  kindle: { mana: 2 },
  twin: { mana: 4, strikes: 2, strike_multiplier: 0.6 },
});

export const BASE_RUNE_IDS = Object.freeze(Object.keys(BASE_RUNES));
export const MOD_RUNE_IDS = Object.freeze(Object.keys(MOD_RUNES));
export const MAX_MODIFIERS = 2;

export const REACTIONS = Object.freeze({
  "fire+frost": { burst: 1.8, status: null },
  "fire+storm": { burst: 1.5, status: { kind: "burn", rounds: 3 } },
  "frost+storm": { burst: 1.4, status: { kind: "shock", rounds: 2 } },
});

export const STATUS_RULES = Object.freeze({
  burn_tick_fraction: 0.35,
  chill_speed_penalty: 4,
  shock_damage_bonus: 0.3,
  aura_rounds: 3,
});

export const KINDLE_STATUS = Object.freeze({
  fire: { kind: "burn", rounds: 3 },
  frost: { kind: "chill", rounds: 3 },
  storm: { kind: "shock", rounds: 2 },
  force: null,
});

export const SYNERGY_RULES = Object.freeze({
  unstable_multiplier: 0.7,
  focused_power_bonus: 0.1,
  focused_status_bonus_rounds: 1,
});
