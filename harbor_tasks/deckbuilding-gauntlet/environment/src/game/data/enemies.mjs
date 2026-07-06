import { roll } from "../../util/rng.mjs";
import { OFFER_POOL } from "./cards.mjs";

const KIND_INTENT = 2;
const KIND_ATKVAR = 3;
const KIND_OFFER_RARITY = 4;
const KIND_OFFER_CARD = 5;

// Build the enemy for a given fight index (0-based). Health grows with the
// fight number so a deck that coasts on its opening cards falls behind. The
// enemy carries no persistent buffs between fights.
export function buildEnemy(cfg, fight) {
  const hp = Math.round(cfg.enemy.hp_start + fight * cfg.enemy.hp_step);
  return { hp, maxHp: hp, block: 0, strength: 0, weak: 0, vulnerable: 0, poison: 0 };
}

// Deterministic enemy intent for one fight and player turn. The intent for the
// upcoming enemy turn is always visible in state before the player commits, so
// the player can block for the incoming hit or race for a kill. Attack values
// scale with the fight number and swing within a small variance band.
export function enemyIntent(cfg, seed, fight, turn) {
  const base = cfg.enemy.atk_start + fight * cfg.enemy.atk_step;
  const variance = 0.8 + 0.4 * roll(seed, fight, turn, KIND_ATKVAR);
  const atk = Math.max(1, Math.round(base * variance));
  const r = roll(seed, fight, turn, KIND_INTENT);
  if (r < 0.55) return { kind: "attack", value: atk };
  if (r < 0.72) return { kind: "attack_weak", value: Math.max(1, Math.round(atk * 0.8)), weak: 1 };
  if (r < 0.85) return { kind: "attack_vulnerable", value: Math.max(1, Math.round(atk * 0.8)), vulnerable: 1 };
  if (r < 0.93) return { kind: "defend", value: Math.max(1, Math.round(atk * 0.9)) };
  return { kind: "buff", value: cfg.enemy.buff_strength };
}

const RARITY_ORDER = ["common", "uncommon", "rare"];

// The three card-reward offers shown after a fight, drawn deterministically from
// the draft pools with a rarity weighting that tilts toward rarer cards on later
// fights. Offers within one reward are distinct.
export function buildOffers(cfg, seed, fight) {
  const rareBias = Math.min(cfg.offer.rare_weight_cap, cfg.offer.rare_weight + fight * cfg.offer.rare_weight_step);
  const uncommonBias = cfg.offer.uncommon_weight;
  const weights = { rare: rareBias, uncommon: uncommonBias, common: Math.max(0, 1 - rareBias - uncommonBias) };
  const offers = [];
  let attempt = 0;
  while (offers.length < 3 && attempt < 64) {
    const slot = offers.length;
    const r = roll(seed, fight, slot * 8 + attempt, KIND_OFFER_RARITY);
    let acc = 0;
    let rarity = "common";
    for (const name of RARITY_ORDER) {
      acc += weights[name];
      if (r < acc) {
        rarity = name;
        break;
      }
    }
    const pool = OFFER_POOL[rarity];
    const index = Math.floor(roll(seed, fight, slot * 8 + attempt, KIND_OFFER_CARD) * pool.length) % pool.length;
    const card = pool[index];
    if (!offers.includes(card)) offers.push(card);
    attempt += 1;
  }
  // Backfill from commons if variance produced fewer than three distinct offers.
  for (const card of OFFER_POOL.common) {
    if (offers.length >= 3) break;
    if (!offers.includes(card)) offers.push(card);
  }
  return offers.slice(0, 3);
}
