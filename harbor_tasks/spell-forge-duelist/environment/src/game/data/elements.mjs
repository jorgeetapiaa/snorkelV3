// Elemental system. Three reactive elements form the spell-forge combat core, plus
// a neutral "force" element that never leaves an aura and never reacts. Every
// non-neutral spell that lands leaves an aura of its element on the target for a
// few rounds. When a different reactive element then lands while an aura is
// present, the aura is consumed and a reaction fires: a burst multiplier on that
// hit and, for two of the three pairings, a lingering status on the target.
export const ELEMENTS = ["fire", "frost", "storm", "force"];
export const REACTIVE_ELEMENTS = ["fire", "frost", "storm"];

// How long an aura lingers on the target, in rounds, before it fades on its own.
export const AURA_ROUNDS = 3;

// Reactions are keyed by the unordered pair of the aura element and the incoming
// element. burst multiplies the incoming hit's damage; status (when present) is
// applied to the target for the listed rounds. Same-element hits do not react and
// simply refresh the aura.
//   vaporize  (fire + frost)  large burst, no status
//   overload  (storm + fire)  burst and a burn (damage over time)
//   superconduct (frost + storm) burst and a shock (target takes extra damage)
export const REACTIONS = {
  "fire+frost": { name: "vaporize", burst: 1.8, status: null },
  "fire+storm": { name: "overload", burst: 1.5, status: { kind: "burn", rounds: 3 } },
  "frost+storm": { name: "superconduct", burst: 1.4, status: { kind: "shock", rounds: 2 } },
};

// Statuses that linger on the target.
//   burn  deals a fixed fraction of the triggering hit as damage each round
//   chill reduces the target's effective speed while active
//   shock raises all damage the target takes while active
export const STATUS = {
  burn: { tick_fraction: 0.35 },
  chill: { speed_penalty: 4 },
  shock: { damage_bonus: 0.3 },
};

// The status a "kindle" modifier applies, by the base rune's element. Force has no
// status, so kindle is wasted on a neutral base.
export const KINDLE_STATUS = {
  fire: { kind: "burn", rounds: 3 },
  frost: { kind: "chill", rounds: 3 },
  storm: { kind: "shock", rounds: 2 },
  force: null,
};

export function reactionKey(a, b) {
  return [a, b].sort().join("+");
}

export function lookupReaction(auraElement, incomingElement) {
  if (!auraElement || !incomingElement) return null;
  if (auraElement === "force" || incomingElement === "force") return null;
  if (auraElement === incomingElement) return null;
  return REACTIONS[reactionKey(auraElement, incomingElement)] || null;
}
