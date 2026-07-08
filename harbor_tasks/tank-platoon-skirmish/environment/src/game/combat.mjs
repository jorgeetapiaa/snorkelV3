// Fixed combat constants and the deterministic damage formulas shared by the turn
// resolver. A shot either penetrates for full damage, catches the armor at a
// marginal angle for partial damage, or bounces for nothing, so the choice of
// ammunition and the facing of the target's armor decide whether a shot matters.
export const MARGINAL_BAND = 0.9;
export const PARTIAL_MULT = 0.5;
export const HE_SOAK = 0.5;
export const AP_VS_SOFT = 0.4;
export const HE_MIN = 2;

// Concealment the active tank presents in each stance. Lower concealment means the
// enemy hits more often. Firing reveals the tank through its muzzle flash.
export const CONCEAL_DEFAULT = 0.3;
export const CONCEAL_HULL_DOWN = 0.55;
export const CONCEAL_SMOKE = 0.85;
export const CONCEAL_MOVING = 0.1;
export const CONCEAL_AFTER_FIRE_HULL_DOWN = 0.4;
export const CONCEAL_AFTER_FIRE_OPEN = 0.2;

export const AIM_BONUS = 0.2;
export const SPOT_REVEAL = 0.3;
export const ENEMY_ACC_FROM_CONCEAL = 0.6;
export const YOUR_ACC_FROM_CONCEAL = 0.5;
export const FLANK_ENEMY_ACC_BONUS = 0.1;
export const HIT_MIN = 0.05;
export const HIT_MAX = 0.95;
export const SMOKE_TURNS = 2;

export function clampHit(value) {
  return Math.max(HIT_MIN, Math.min(HIT_MAX, value));
}

// Armor-piercing damage against an armor value. Full damage on a clean
// penetration, half on a marginal one, nothing on a bounce.
export function apDamage(pen, armor, damage) {
  if (pen >= armor) return damage;
  if (pen >= armor * MARGINAL_BAND) return Math.floor(damage * PARTIAL_MULT);
  return 0;
}

// High-explosive damage against an armor value. Armor soaks part of the blast, so
// HE is devastating against soft or thinly armored targets and weak against thick
// plate.
export function heDamage(damage, armor) {
  return Math.max(HE_MIN, Math.floor(damage - armor * HE_SOAK));
}
