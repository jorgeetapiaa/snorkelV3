import { shuffledIndices } from "../util/rng.mjs";
import { CARDS, CREATURE_IDS, SPELL_IDS } from "./data/cards.mjs";

const KIND_POOL_CHEAP = 11;
const KIND_POOL_MID = 12;
const KIND_POOL_HIGH = 13;
const KIND_POOL_FILL = 14;
const KIND_POOL_BOLT = 15;
const KIND_POOL_SPELL = 16;
const KIND_DECK_SHUFFLE = 17;

function shuffleIds(ids, ...coords) {
  return shuffledIndices(ids.length, ...coords).map((i) => ids[i]);
}

// Deterministically take `count` ids from `source` that are not already chosen,
// appending them to `chosen`. Assumes `source` is already shuffled.
function takeInto(chosen, source, count) {
  for (const id of source) {
    if (chosen.length >= count) break;
    if (!chosen.includes(id)) chosen.push(id);
  }
}

// Build the seeded card pool for a run. Creature offers are stratified across
// cost tiers (cheap <= 2, mid 3-4, high >= 5) so every seed supports a healthy
// mana curve, and the spell offers always include at least one direct-damage
// spell. The returned array order is the stable offer order the player indexes
// with add: creatures first (sorted by cost), then spells (sorted by cost).
export function buildPool(seed, cfg) {
  const s = Number(seed);
  const p = cfg.pool;
  const cheap = shuffleIds(CREATURE_IDS.filter((id) => CARDS[id].cost <= 2), s, KIND_POOL_CHEAP);
  const mid = shuffleIds(CREATURE_IDS.filter((id) => CARDS[id].cost >= 3 && CARDS[id].cost <= 4), s, KIND_POOL_MID);
  const high = shuffleIds(CREATURE_IDS.filter((id) => CARDS[id].cost >= 5), s, KIND_POOL_HIGH);

  const creatures = [];
  takeInto(creatures, cheap, p.min_cheap);
  takeInto(creatures, mid, creatures.length + p.min_mid);
  takeInto(creatures, high, creatures.length + p.min_high);
  const fill = shuffleIds([...cheap, ...mid, ...high], s, KIND_POOL_FILL);
  takeInto(creatures, fill, p.creature_offers);

  const bolts = shuffleIds(SPELL_IDS.filter((id) => CARDS[id].effect.kind === "bolt"), s, KIND_POOL_BOLT);
  const allSpells = shuffleIds(SPELL_IDS, s, KIND_POOL_SPELL);
  const spells = [];
  takeInto(spells, bolts, p.min_bolt);
  takeInto(spells, allSpells, p.spell_offers);

  creatures.sort((a, b) => CARDS[a].cost - CARDS[b].cost || (a < b ? -1 : 1));
  spells.sort((a, b) => CARDS[a].cost - CARDS[b].cost || (a < b ? -1 : 1));
  return [...creatures, ...spells];
}

export function countCreatures(deckIds) {
  return deckIds.filter((id) => CARDS[id].type === "creature").length;
}

// Return a list of human-readable reasons the deck is not legal to lock, or an
// empty list when the deck satisfies the rule. A deck is legal when it has exactly
// deck_size cards, at least min_creatures creatures, no card beyond max_copies, and
// every card comes from the seeded pool.
export function deckIssues(deckIds, pool, rule) {
  const issues = [];
  if (deckIds.length !== rule.deck_size) {
    issues.push(`deck must have exactly ${rule.deck_size} cards, has ${deckIds.length}`);
  }
  const creatures = countCreatures(deckIds);
  if (creatures < rule.min_creatures) {
    issues.push(`deck must have at least ${rule.min_creatures} creatures, has ${creatures}`);
  }
  const counts = {};
  for (const id of deckIds) counts[id] = (counts[id] || 0) + 1;
  for (const [id, count] of Object.entries(counts)) {
    if (!pool.includes(id)) issues.push(`${id} is not in the pool`);
    if (count > rule.max_copies) issues.push(`too many copies of ${id}: ${count} > ${rule.max_copies}`);
  }
  return issues;
}

// Deterministic per-duel draw order for the locked deck. The same (deck, seed,
// duelIndex) always yields the same order, so a planner can foresee every draw.
export function shuffleDeck(deckIds, seed, duelIndex) {
  const order = shuffledIndices(deckIds.length, Number(seed), KIND_DECK_SHUFFLE, duelIndex);
  return order.map((i) => deckIds[i]);
}
