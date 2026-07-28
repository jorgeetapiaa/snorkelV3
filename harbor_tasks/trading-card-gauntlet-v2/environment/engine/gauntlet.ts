// Deterministic trading-card gauntlet engine. A run has two phases. In the
// construct phase the player drafts a legal deck from a seeded card pool. In the
// duel phase the player pilots that fixed deck up a bracket of scaling computer
// opponents. Everything - the pool, every shuffle, and every opponent deck - is a
// pure function of the campaign seed, so a whole run replays identically and a
// planner can foresee it from the seed alone.

import {
  CARDS,
  CREATURE_IDS,
  SPELL_IDS,
  cardById,
  factionBeats,
  type Card,
  type Effect,
  type Faction,
  type Keyword,
} from "./cards.ts";

// ---------------------------------------------------------------------------
// Deterministic position-keyed RNG
// ---------------------------------------------------------------------------

// Mix a small list of integers into a uint32 hash (FNV-1a style with avalanche).
function mix(ints: number[]): number {
  let h = 2166136261 >>> 0;
  for (const value of ints) {
    let x = Number(value) >>> 0;
    for (let b = 0; b < 4; b += 1) {
      h ^= x & 0xff;
      h = Math.imul(h, 16777619) >>> 0;
      x >>>= 8;
    }
  }
  h ^= h >>> 13;
  h = Math.imul(h, 0x5bd1e995) >>> 0;
  h ^= h >>> 15;
  return h >>> 0;
}

// Position-keyed deterministic value in [0, 1). The same coordinates always yield
// the same value regardless of how the run reached them.
function roll(...coords: number[]): number {
  return mix(coords) / 4294967296;
}

// Position-keyed integer in [0, bound) from the same coordinate space.
function rollInt(bound: number, ...coords: number[]): number {
  return Math.floor(roll(...coords) * bound) % bound;
}

// Deterministic Fisher-Yates shuffle of [0, n) keyed to a coordinate prefix.
function shuffledIndices(n: number, ...coords: number[]): number[] {
  const order = Array.from({ length: n }, (_, i) => i);
  for (let i = n - 1; i > 0; i -= 1) {
    const j = Math.floor(roll(...coords, i) * (i + 1)) % (i + 1);
    const tmp = order[i];
    order[i] = order[j];
    order[j] = tmp;
  }
  return order;
}

// ---------------------------------------------------------------------------
// Campaign / public types
// ---------------------------------------------------------------------------

export interface DeckRule {
  deck_size: number;
  min_creatures: number;
  max_copies: number;
}

export interface PoolSpec {
  creature_offers: number;
  spell_offers: number;
  min_cheap: number;
  min_mid: number;
  min_high: number;
  min_bolt: number;
}

export interface OpponentSpec {
  life_base: number;
  life_grow: number;
  deck_size: number;
  opening_hand: number;
  mana_bonus_every: number;
  cost_floor_base: number;
  cost_floor_grow: number;
  cost_ceil_base: number;
  cost_ceil_grow: number;
  creature_ratio: number;
}

export interface Campaign {
  campaign_id: string;
  seed: number;
  minimum_score: number;
  hero_life: number;
  mana_cap: number;
  board_cap: number;
  opening_hand: number;
  turn_cap: number;
  mulligan_min: number;
  mulligan_cost: number;
  duels: number;
  deck_rule: DeckRule;
  pool: PoolSpec;
  opponent: OpponentSpec;
  bounty: { base: number; grow: number };
  score: { life_bonus_weight: number };
}

export type Target = "face" | number;

export interface Move {
  type: "add" | "remove" | "lock" | "play" | "attack" | "end";
  index?: number;
  target?: Target;
}

export interface CardView {
  id: string;
  name: string;
  type: "creature" | "spell";
  cost: number;
  faction: Faction;
  index?: number;
  attack?: number;
  health?: number;
  keyword?: Keyword;
  effect?: Effect;
}

export interface CreatureView {
  uid: number;
  id: string;
  name: string;
  faction: Faction;
  attack: number;
  health: number;
  max_health: number;
  keyword: Keyword;
  shield: boolean;
  sick: boolean;
  has_attacked: boolean;
  can_attack: boolean;
}

export interface HeroSideView {
  life: number;
  max_life: number;
  mana: number;
  max_mana: number;
  fatigue: number;
  deck_count: number;
  hand: CardView[];
  board: CreatureView[];
}

export interface FoeSideView {
  life: number;
  max_life: number;
  mana: number;
  max_mana: number;
  fatigue: number;
  deck_count: number;
  hand_count: number;
  board: CreatureView[];
}

export interface CombatModel {
  faction_triangle: Record<Faction, Faction>;
  faction_bonus: number;
  max_hand: number;
}

export interface Observation {
  type: "gauntlet_observation";
  campaign_id: string;
  seed: number;
  phase: "construct" | "duel";
  status: "active" | "complete";
  end_reason: string | null;
  score: number;
  minimum_score: number;
  duels_total: number;
  duels_won: number;
  duel_index: number;
  combat_model: CombatModel;
  last_events: Event[];
  deck_rule?: DeckRule;
  pool?: CardView[];
  deck?: CardView[];
  deck_summary?: { size: number; creatures: number; spells: number };
  duel?: {
    index: number;
    turn: number;
    turn_cap: number;
    whose: "you" | "foe";
    bounty: number;
    hero: HeroSideView;
    foe: FoeSideView;
  };
}

export interface RunResult {
  status: "complete" | "running";
  end_reason: string | null;
  campaign_id: string;
  score: number;
  minimum_score: number;
  duels_won: number;
  duels_total: number;
  phase: "construct" | "duel";
}

type Event = Record<string, unknown>;

// ---------------------------------------------------------------------------
// Internal run state
// ---------------------------------------------------------------------------

interface Instance {
  uid: number;
  id: string;
  name: string;
  faction: Faction;
  attack: number;
  health: number;
  max_health: number;
  keyword: Keyword;
  shield: boolean;
  sick: boolean;
  has_attacked: boolean;
}

interface Side {
  life: number;
  max_life: number;
  mana: number;
  max_mana: number;
  board: Instance[];
  hand: string[];
  deck: string[];
  fatigue: number;
}

interface Duel {
  index: number;
  turn: number;
  whose: "you" | "foe";
  hero: Side;
  foe: Side;
}

export interface RunState {
  campaign: Campaign;
  phase: "construct" | "duel";
  pool: string[];
  deck: string[];
  duelIndex: number;
  duel: Duel | null;
  nextUid: number;
  score: number;
  duels_won: number;
  status: "active" | "complete";
  end_reason: string | null;
  last_events: Event[];
}

// ---------------------------------------------------------------------------
// Combat constants and helpers
// ---------------------------------------------------------------------------

// Extra damage a creature deals to a creature whose faction it beats in the
// ember > verdant > tidal > ember triangle. Applies only to the attacker's
// outgoing damage against a creature, never to hero (face) damage or retaliation.
const FACTION_BONUS = 1;

// A hand may hold at most this many cards; a draw past the limit burns the card.
const MAX_HAND = 10;

function factionBonus(attacker: Faction, defender: Faction): number {
  return factionBeats(attacker, defender) ? FACTION_BONUS : 0;
}

function makeInstance(cardId: string, uid: number): Instance {
  const card = cardById(cardId);
  return {
    uid,
    id: card.id,
    name: card.name,
    faction: card.faction,
    attack: card.attack ?? 0,
    health: card.health ?? 0,
    max_health: card.health ?? 0,
    keyword: card.keyword ?? null,
    shield: card.keyword === "shield",
    sick: card.keyword !== "haste",
    has_attacked: false,
  };
}

// Apply amount damage to a creature, honouring a divine shield that absorbs the
// first instance of damage and then breaks. Returns damage actually applied to
// health, which is what lifelink heals from.
function damageCreature(creature: Instance, amount: number): number {
  if (amount <= 0) return 0;
  if (creature.shield) {
    creature.shield = false;
    return 0;
  }
  creature.health -= amount;
  return amount;
}

function isDead(creature: Instance): boolean {
  return creature.health <= 0;
}

function cleanupBoard(side: Side): Instance[] {
  const removed = side.board.filter((c) => isDead(c));
  side.board = side.board.filter((c) => !isDead(c));
  return removed;
}

// Draw count cards for a side. An empty deck inflicts rising fatigue damage on the
// side's hero instead (1, then 2, then 3, ...). A draw past the hand limit burns
// the card.
function drawCards(side: Side, count: number): void {
  for (let k = 0; k < count; k += 1) {
    if (side.deck.length > 0) {
      const id = side.deck.shift() as string;
      if (side.hand.length < MAX_HAND) side.hand.push(id);
    } else {
      side.fatigue += 1;
      side.life -= side.fatigue;
    }
  }
}

// Resolve one creature attacking a target. target is "face" to hit the defending
// hero, or an integer index into the defender's board. Applies faction bonus,
// simultaneous retaliation for a creature target, divine shields, and lifelink
// healing for both sides.
function performAttack(
  atkSide: Side,
  attackerIndex: number,
  defSide: Side,
  target: Target,
  events: Event[],
): void {
  const attacker = atkSide.board[attackerIndex];
  attacker.has_attacked = true;
  if (target === "face") {
    const dmg = attacker.attack;
    defSide.life -= dmg;
    if (attacker.keyword === "lifelink") atkSide.life += dmg;
    events.push({ kind: "attack_face", attacker: attacker.id, damage: dmg, defender_life: defSide.life });
    return;
  }
  const defender = defSide.board[target];
  const outgoing = attacker.attack + factionBonus(attacker.faction, defender.faction);
  const retaliate = defender.attack;
  const dealtToDefender = damageCreature(defender, outgoing);
  const dealtToAttacker = damageCreature(attacker, retaliate);
  if (attacker.keyword === "lifelink") atkSide.life += dealtToDefender;
  if (defender.keyword === "lifelink") defSide.life += dealtToAttacker;
  events.push({
    kind: "attack_creature",
    attacker: attacker.id,
    defender: defender.id,
    dealt_to_defender: dealtToDefender,
    dealt_to_attacker: dealtToAttacker,
  });
}

function boardHasTaunt(side: Side): boolean {
  return side.board.some((c) => c.keyword === "taunt");
}

function combatModel(): CombatModel {
  return {
    faction_triangle: { ember: "verdant", verdant: "tidal", tidal: "ember" },
    faction_bonus: FACTION_BONUS,
    max_hand: MAX_HAND,
  };
}

// ---------------------------------------------------------------------------
// Deck construction
// ---------------------------------------------------------------------------

const KIND_POOL_CHEAP = 11;
const KIND_POOL_MID = 12;
const KIND_POOL_HIGH = 13;
const KIND_POOL_FILL = 14;
const KIND_POOL_BOLT = 15;
const KIND_POOL_SPELL = 16;
const KIND_DECK_SHUFFLE = 17;
const KIND_OPP_CARD = 21;
const KIND_OPP_SHUFFLE = 22;

function shuffleIds(ids: string[], ...coords: number[]): string[] {
  return shuffledIndices(ids.length, ...coords).map((i) => ids[i]);
}

function takeInto(chosen: string[], source: string[], count: number): void {
  for (const id of source) {
    if (chosen.length >= count) break;
    if (!chosen.includes(id)) chosen.push(id);
  }
}

// Build the seeded card pool for a run. Creature offers are stratified across cost
// tiers (cheap <= 2, mid 3-4, high >= 5) so every seed supports a healthy mana
// curve, and the spell offers always include at least one direct-damage spell. The
// returned order is the stable offer order the player indexes with add: creatures
// first (sorted by cost), then spells (sorted by cost).
function buildPool(seed: number, cfg: Campaign): string[] {
  const s = Number(seed);
  const p = cfg.pool;
  const cheap = shuffleIds(CREATURE_IDS.filter((id) => CARDS[id].cost <= 2), s, KIND_POOL_CHEAP);
  const mid = shuffleIds(CREATURE_IDS.filter((id) => CARDS[id].cost >= 3 && CARDS[id].cost <= 4), s, KIND_POOL_MID);
  const high = shuffleIds(CREATURE_IDS.filter((id) => CARDS[id].cost >= 5), s, KIND_POOL_HIGH);

  const creatures: string[] = [];
  takeInto(creatures, cheap, p.min_cheap);
  takeInto(creatures, mid, creatures.length + p.min_mid);
  takeInto(creatures, high, creatures.length + p.min_high);
  const fill = shuffleIds([...cheap, ...mid, ...high], s, KIND_POOL_FILL);
  takeInto(creatures, fill, p.creature_offers);

  const bolts = shuffleIds(SPELL_IDS.filter((id) => (CARDS[id].effect as Effect).kind === "bolt"), s, KIND_POOL_BOLT);
  const allSpells = shuffleIds(SPELL_IDS, s, KIND_POOL_SPELL);
  const spells: string[] = [];
  takeInto(spells, bolts, p.min_bolt);
  takeInto(spells, allSpells, p.spell_offers);

  creatures.sort((a, b) => CARDS[a].cost - CARDS[b].cost || (a < b ? -1 : 1));
  spells.sort((a, b) => CARDS[a].cost - CARDS[b].cost || (a < b ? -1 : 1));
  return [...creatures, ...spells];
}

function countCreatures(deckIds: string[]): number {
  return deckIds.filter((id) => CARDS[id].type === "creature").length;
}

// Return a list of human-readable reasons the deck is not legal to lock, or an
// empty list when the deck satisfies the rule.
function deckIssues(deckIds: string[], pool: string[], rule: DeckRule): string[] {
  const issues: string[] = [];
  if (deckIds.length !== rule.deck_size) {
    issues.push(`deck must have exactly ${rule.deck_size} cards, has ${deckIds.length}`);
  }
  const creatures = countCreatures(deckIds);
  if (creatures < rule.min_creatures) {
    issues.push(`deck must have at least ${rule.min_creatures} creatures, has ${creatures}`);
  }
  const counts: Record<string, number> = {};
  for (const id of deckIds) counts[id] = (counts[id] || 0) + 1;
  for (const [id, count] of Object.entries(counts)) {
    if (!pool.includes(id)) issues.push(`${id} is not in the pool`);
    if (count > rule.max_copies) issues.push(`too many copies of ${id}: ${count} > ${rule.max_copies}`);
  }
  return issues;
}

// Deterministic per-duel draw order for the locked deck.
function shuffleDeck(deckIds: string[], seed: number, duelIndex: number): string[] {
  const order = shuffledIndices(deckIds.length, Number(seed), KIND_DECK_SHUFFLE, duelIndex);
  return order.map((i) => deckIds[i]);
}

// ---------------------------------------------------------------------------
// Opponent AI
// ---------------------------------------------------------------------------

function opponentKills(attacker: Instance, defender: Instance): boolean {
  if (defender.shield) return false;
  return attacker.attack + factionBonus(attacker.faction, defender.faction) >= defender.health;
}
function opponentSurvives(attacker: Instance, defender: Instance): boolean {
  if (attacker.shield) return true;
  return attacker.health > defender.attack;
}

// Build the opponent deck for one duel. As the gauntlet deepens the drawn cost
// band rises, so later opponents field bigger, tougher boards. Deterministic in
// the seed and duel index.
function buildOpponentDeck(seed: number, duelIndex: number, cfg: Campaign): string[] {
  const o = cfg.opponent;
  const numericSeed = Number(seed);
  const floor = Math.max(1, Math.round(o.cost_floor_base + duelIndex * o.cost_floor_grow));
  const ceil = Math.min(7, Math.max(floor + 1, Math.round(o.cost_ceil_base + duelIndex * o.cost_ceil_grow)));
  let creatures = CREATURE_IDS.filter((id) => CARDS[id].cost >= floor && CARDS[id].cost <= ceil);
  let spells = SPELL_IDS.filter((id) => CARDS[id].cost <= ceil);
  if (creatures.length === 0) creatures = CREATURE_IDS.slice();
  if (spells.length === 0) spells = SPELL_IDS.slice();
  const size = o.deck_size;
  const creatureCount = Math.round(size * o.creature_ratio);
  const deck: string[] = [];
  for (let slot = 0; slot < size; slot += 1) {
    const pool = slot < creatureCount ? creatures : spells;
    deck.push(pool[rollInt(pool.length, numericSeed, duelIndex, KIND_OPP_CARD, slot)]);
  }
  const order = shuffledIndices(deck.length, numericSeed, KIND_OPP_SHUFFLE, duelIndex);
  return order.map((i) => deck[i]);
}

function opponentPlayable(cardId: string, foe: Side, cfg: Campaign): boolean {
  const card = CARDS[cardId];
  if (card.cost > foe.mana) return false;
  if (card.type === "creature") return foe.board.length < cfg.board_cap;
  if ((card.effect as Effect).kind === "buff") return foe.board.some((c) => c.attack < 6);
  return true;
}

function chooseOpponentPlay(foe: Side, cfg: Campaign): number {
  let best = -1;
  let bestCost = -1;
  let bestCreature = false;
  for (let i = 0; i < foe.hand.length; i += 1) {
    const card = CARDS[foe.hand[i]];
    if (!opponentPlayable(foe.hand[i], foe, cfg)) continue;
    const isCreature = card.type === "creature";
    if (card.cost > bestCost || (card.cost === bestCost && isCreature && !bestCreature)) {
      best = i;
      bestCost = card.cost;
      bestCreature = isCreature;
    }
  }
  return best;
}

function highestAttackIndex(board: Instance[]): number {
  let best = -1;
  let bestAtk = -1;
  board.forEach((c, i) => {
    if (c.attack > bestAtk) {
      bestAtk = c.attack;
      best = i;
    }
  });
  return best;
}

function playOpponentCard(run: RunState, foe: Side, hero: Side, cfg: Campaign, handIndex: number, events: Event[]): void {
  const cardId = foe.hand.splice(handIndex, 1)[0];
  const card = CARDS[cardId];
  foe.mana -= card.cost;
  if (card.type === "creature") {
    run.nextUid += 1;
    foe.board.push(makeInstance(cardId, run.nextUid));
    events.push({ kind: "foe_play_creature", card: cardId });
    return;
  }
  const effect = card.effect as Effect;
  if (effect.kind === "bolt") {
    if (hero.life <= effect.amount) {
      hero.life -= effect.amount;
      events.push({ kind: "foe_bolt_face", card: cardId, amount: effect.amount });
    } else {
      const target = highestAttackIndex(hero.board);
      if (target >= 0) {
        damageCreature(hero.board[target], effect.amount);
        cleanupBoard(hero);
        events.push({ kind: "foe_bolt_creature", card: cardId, amount: effect.amount });
      } else {
        hero.life -= effect.amount;
        events.push({ kind: "foe_bolt_face", card: cardId, amount: effect.amount });
      }
    }
  } else if (effect.kind === "buff") {
    // Buff a modest creature rather than stacking one into an unbeatable threat,
    // which keeps the opponent from snowballing a single blowout body.
    let target = -1;
    let bestAtk = -1;
    foe.board.forEach((c, i) => {
      if (c.attack < 6 && c.attack > bestAtk) {
        bestAtk = c.attack;
        target = i;
      }
    });
    if (target >= 0) {
      foe.board[target].attack += effect.attack;
      foe.board[target].health += effect.health;
      foe.board[target].max_health += effect.health;
      events.push({ kind: "foe_buff", card: cardId });
    }
  } else if (effect.kind === "draw") {
    drawCards(foe, effect.count);
    events.push({ kind: "foe_draw", card: cardId, count: effect.count });
  }
}

function opponentAttackPhase(foe: Side, hero: Side, events: Event[]): void {
  const attackerUids = foe.board
    .filter((c) => !c.sick && !c.has_attacked && c.attack > 0)
    .map((c) => c.uid);
  for (const uid of attackerUids) {
    const index = foe.board.findIndex((c) => c.uid === uid);
    if (index < 0) continue;
    const attacker = foe.board[index];
    if (attacker.has_attacked) continue;
    let target: Target = "face";
    if (boardHasTaunt(hero)) {
      let best = -1;
      let bestHealth = Infinity;
      hero.board.forEach((c, i) => {
        if (c.keyword !== "taunt") return;
        if (opponentKills(attacker, c) && opponentSurvives(attacker, c)) {
          if (best < 0 || c.attack > hero.board[best].attack) best = i;
        }
      });
      if (best < 0) {
        hero.board.forEach((c, i) => {
          if (c.keyword === "taunt" && c.health < bestHealth) {
            bestHealth = c.health;
            best = i;
          }
        });
      }
      target = best;
    }
    performAttack(foe, index, hero, target, events);
    cleanupBoard(hero);
    cleanupBoard(foe);
    if (hero.life <= 0) break;
  }
}

// Resolve the opponent's entire turn: ramp its mana, draw, play its curve, and
// attack. A pure function of the run state, so a planner mirroring the game
// locally can foresee exactly how the opponent responds.
function opponentTurn(run: RunState, cfg: Campaign): Event[] {
  const duel = run.duel as Duel;
  const foe = duel.foe;
  const hero = duel.hero;
  const events: Event[] = [];
  foe.max_mana = Math.min(cfg.mana_cap, foe.max_mana + 1);
  foe.mana = foe.max_mana;
  for (const c of foe.board) {
    c.sick = false;
    c.has_attacked = false;
  }
  drawCards(foe, 1);
  if (foe.life <= 0) return events;
  let guard = 0;
  while (guard < 32) {
    guard += 1;
    const index = chooseOpponentPlay(foe, cfg);
    if (index < 0) break;
    playOpponentCard(run, foe, hero, cfg, index, events);
    if (hero.life <= 0) return events;
  }
  opponentAttackPhase(foe, hero, events);
  return events;
}

// ---------------------------------------------------------------------------
// Campaign validation and run lifecycle
// ---------------------------------------------------------------------------

function integer(value: unknown, minimum: number, label: string): number {
  if (typeof value !== "number" || !Number.isInteger(value) || value < minimum) {
    throw new Error(`${label} must be an integer of at least ${minimum}`);
  }
  return value;
}

function object(value: unknown, label: string): Record<string, unknown> {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    throw new Error(`${label} must be an object`);
  }
  return value as Record<string, unknown>;
}

export function validateCampaign(raw: unknown): Campaign {
  const value = object(raw, "campaign");
  if (typeof value.campaign_id !== "string" || !value.campaign_id) {
    throw new Error("campaign_id must be a nonempty string");
  }
  integer(value.seed, 0, "seed");
  integer(value.minimum_score, 0, "minimum_score");
  integer(value.hero_life, 1, "hero_life");
  integer(value.mana_cap, 1, "mana_cap");
  integer(value.board_cap, 1, "board_cap");
  integer(value.opening_hand, 0, "opening_hand");
  integer(value.turn_cap, 1, "turn_cap");
  integer(value.mulligan_min, 0, "mulligan_min");
  integer(value.mulligan_cost, 0, "mulligan_cost");
  integer(value.duels, 1, "duels");
  const rule = object(value.deck_rule, "deck_rule");
  integer(rule.deck_size, 1, "deck_rule.deck_size");
  integer(rule.min_creatures, 0, "deck_rule.min_creatures");
  integer(rule.max_copies, 1, "deck_rule.max_copies");
  object(value.pool, "pool");
  object(value.opponent, "opponent");
  object(value.bounty, "bounty");
  object(value.score, "score");
  return structuredClone(value) as unknown as Campaign;
}

function freshSide(life: number, deck: string[], startMaxMana: number): Side {
  return {
    life,
    max_life: life,
    mana: 0,
    max_mana: startMaxMana,
    board: [],
    hand: [],
    deck: deck.slice(),
    fatigue: 0,
  };
}

export function createRun(rawCampaign: unknown): RunState {
  const campaign = validateCampaign(rawCampaign);
  const pool = buildPool(campaign.seed, campaign);
  return {
    campaign,
    phase: "construct",
    pool,
    deck: [],
    duelIndex: 0,
    duel: null,
    nextUid: 0,
    score: 0,
    duels_won: 0,
    status: "active",
    end_reason: null,
    last_events: [],
  };
}

// Deterministic opening-hand smoothing (a mulligan): guarantee the opening hand
// holds at least mulligan_min cheap cards (cost <= mulligan_cost) when the deck can
// supply them. Applied symmetrically to both sides so it never favours either
// player, only cutting draw-screw variance.
function smoothOpening(side: Side, cfg: Campaign): void {
  const need = cfg.mulligan_min ?? 1;
  const maxCost = cfg.mulligan_cost ?? 2;
  const isCheap = (id: string): boolean => CARDS[id].cost <= maxCost;
  let deficit = need - side.hand.filter(isCheap).length;
  let guard = 0;
  while (deficit > 0 && guard < 20) {
    guard += 1;
    const deckIndex = side.deck.findIndex(isCheap);
    if (deckIndex < 0) break;
    let hi = -1;
    let hc = -1;
    side.hand.forEach((id, i) => {
      if (CARDS[id].cost > hc) {
        hc = CARDS[id].cost;
        hi = i;
      }
    });
    if (hi < 0) break;
    const cheap = side.deck.splice(deckIndex, 1)[0];
    const dumped = side.hand[hi];
    side.hand[hi] = cheap;
    side.deck.push(dumped);
    deficit -= 1;
  }
}

function startPlayerTurn(run: RunState, cfg: Campaign): void {
  const hero = (run.duel as Duel).hero;
  hero.max_mana = Math.min(cfg.mana_cap, hero.max_mana + 1);
  hero.mana = hero.max_mana;
  for (const c of hero.board) {
    c.sick = false;
    c.has_attacked = false;
  }
  drawCards(hero, 1);
  (run.duel as Duel).whose = "you";
  if (hero.life <= 0) loseDuel(run, "defeated");
}

function startDuel(run: RunState, cfg: Campaign, index: number): void {
  const heroDeck = shuffleDeck(run.deck, cfg.seed, index);
  const foeDeck = buildOpponentDeck(cfg.seed, index, cfg);
  const foeLife = cfg.opponent.life_base + index * cfg.opponent.life_grow;
  const foeStartMana = Math.floor(index / cfg.opponent.mana_bonus_every);
  run.duel = {
    index,
    turn: 1,
    whose: "you",
    hero: freshSide(cfg.hero_life, heroDeck, 0),
    foe: freshSide(foeLife, foeDeck, foeStartMana),
  };
  drawCards(run.duel.hero, cfg.opening_hand);
  drawCards(run.duel.foe, cfg.opponent.opening_hand);
  smoothOpening(run.duel.hero, cfg);
  smoothOpening(run.duel.foe, cfg);
  startPlayerTurn(run, cfg);
}

function winDuel(run: RunState, cfg: Campaign): void {
  const index = (run.duel as Duel).index;
  const bounty = cfg.bounty.base + index * cfg.bounty.grow;
  const lifeBonus = Math.max(0, (run.duel as Duel).hero.life) * cfg.score.life_bonus_weight;
  run.score += bounty + lifeBonus;
  run.duels_won += 1;
  if (index + 1 >= cfg.duels) {
    run.status = "complete";
    run.end_reason = "gauntlet_cleared";
    return;
  }
  run.duelIndex = index + 1;
  startDuel(run, cfg, run.duelIndex);
}

function loseDuel(run: RunState, reason: string): void {
  run.status = "complete";
  run.end_reason = reason;
}

// ---------------------------------------------------------------------------
// Move validation and resolution
// ---------------------------------------------------------------------------

const MOVE_TYPES = new Set(["add", "remove", "lock", "play", "attack", "end"]);
const MAX_INDEX = 4095;

function requireIndex(value: unknown, name: string): number {
  if (typeof value !== "number" || !Number.isInteger(value) || value < 0 || value > MAX_INDEX) {
    throw new Error(`${name} must be a non-negative integer`);
  }
  return value;
}

function normalizeTarget(value: unknown): Target {
  if (value === "face") return "face";
  if (typeof value === "number" && Number.isInteger(value) && value >= 0 && value <= MAX_INDEX) return value;
  throw new Error('target must be "face" or a non-negative board index');
}

function validateMove(raw: unknown): Move {
  const value = object(raw, "move");
  const type = value.type;
  if (typeof type !== "string" || !MOVE_TYPES.has(type)) {
    throw new Error('move.type must be "add", "remove", "lock", "play", "attack", or "end"');
  }
  if (type === "lock" || type === "end") return { type } as Move;
  if (type === "add" || type === "remove") {
    return { type, index: requireIndex(value.index, `${type}.index`) } as Move;
  }
  if (type === "play") {
    const move: Move = { type: "play", index: requireIndex(value.index, "play.index") };
    if (value.target !== undefined) move.target = normalizeTarget(value.target);
    return move;
  }
  return {
    type: "attack",
    index: requireIndex(value.index, "attack.index"),
    target: normalizeTarget(value.target),
  };
}

function playSpell(run: RunState, cfg: Campaign, hero: Side, foe: Side, move: Move, card: Card, events: Event[]): void {
  const effect = card.effect as Effect;
  if (effect.kind === "bolt") {
    const target = move.target;
    if (target === undefined) throw new Error('bolt requires a target: "face" or an enemy board index');
    if (target === "face") {
      foe.life -= effect.amount;
      events.push({ kind: "bolt_face", card: card.id, amount: effect.amount });
    } else {
      if (target < 0 || target >= foe.board.length) throw new Error("bolt target out of range");
      damageCreature(foe.board[target], effect.amount);
      events.push({ kind: "bolt_creature", card: card.id, amount: effect.amount });
    }
    return;
  }
  if (effect.kind === "buff") {
    const target = move.target;
    if (target === "face" || target === undefined) throw new Error("buff requires a friendly board index target");
    if (target < 0 || target >= hero.board.length) throw new Error("buff target out of range");
    hero.board[target].attack += effect.attack;
    hero.board[target].health += effect.health;
    hero.board[target].max_health += effect.health;
    events.push({ kind: "buff", card: card.id });
    return;
  }
  if (effect.kind === "draw") {
    drawCards(hero, effect.count);
    events.push({ kind: "draw", card: card.id, count: effect.count });
    return;
  }
  throw new Error("unknown spell effect");
}

function resolveConstruct(run: RunState, cfg: Campaign, move: Move, events: Event[]): void {
  const rule = cfg.deck_rule;
  if (move.type === "add") {
    const index = move.index as number;
    if (index < 0 || index >= run.pool.length) throw new Error("pool index out of range");
    if (run.deck.length >= rule.deck_size) throw new Error("the deck is already full");
    const id = run.pool[index];
    const copies = run.deck.filter((c) => c === id).length;
    if (copies >= rule.max_copies) throw new Error(`already at ${rule.max_copies} copies of ${id}`);
    run.deck.push(id);
    events.push({ kind: "add", card: id, deck_size: run.deck.length });
    return;
  }
  if (move.type === "remove") {
    const index = move.index as number;
    if (index < 0 || index >= run.deck.length) throw new Error("deck index out of range");
    const [id] = run.deck.splice(index, 1);
    events.push({ kind: "remove", card: id, deck_size: run.deck.length });
    return;
  }
  if (move.type === "lock") {
    const issues = deckIssues(run.deck, run.pool, rule);
    if (issues.length) throw new Error(`deck is not legal: ${issues.join("; ")}`);
    run.phase = "duel";
    run.duelIndex = 0;
    startDuel(run, cfg, 0);
    events.push({ kind: "lock", duel: 0 });
    return;
  }
  throw new Error("that move is not available during the construct phase");
}

function resolveDuel(run: RunState, cfg: Campaign, move: Move, events: Event[]): void {
  const duel = run.duel as Duel;
  const hero = duel.hero;
  const foe = duel.foe;

  if (move.type === "play") {
    const index = move.index as number;
    if (index < 0 || index >= hero.hand.length) throw new Error("hand index out of range");
    const cardId = hero.hand[index];
    const card = CARDS[cardId];
    if (card.cost > hero.mana) throw new Error("not enough mana to play that card");
    if (card.type === "creature") {
      if (hero.board.length >= cfg.board_cap) throw new Error("your board is full");
      hero.mana -= card.cost;
      hero.hand.splice(index, 1);
      run.nextUid += 1;
      hero.board.push(makeInstance(cardId, run.nextUid));
      events.push({ kind: "play_creature", card: cardId });
    } else {
      playSpell(run, cfg, hero, foe, move, card, events);
      hero.mana -= card.cost;
      hero.hand.splice(index, 1);
      cleanupBoard(foe);
      cleanupBoard(hero);
    }
    if (foe.life <= 0) winDuel(run, cfg);
    return;
  }

  if (move.type === "attack") {
    const index = move.index as number;
    if (index < 0 || index >= hero.board.length) throw new Error("attacker index out of range");
    const attacker = hero.board[index];
    if (attacker.sick) throw new Error("that creature is summoning sick and cannot attack yet");
    if (attacker.has_attacked) throw new Error("that creature has already attacked this turn");
    if (attacker.attack <= 0) throw new Error("that creature has no attack");
    const target = move.target as Target;
    if (boardHasTaunt(foe)) {
      if (target === "face") throw new Error("you must attack a taunt creature first");
      if (!foe.board[target] || foe.board[target].keyword !== "taunt") {
        throw new Error("you must attack a taunt creature first");
      }
    }
    if (target !== "face") {
      if (!Number.isInteger(target) || target < 0 || target >= foe.board.length) {
        throw new Error("attack target out of range");
      }
    }
    performAttack(hero, index, foe, target, events);
    cleanupBoard(foe);
    cleanupBoard(hero);
    if (foe.life <= 0) winDuel(run, cfg);
    return;
  }

  if (move.type === "end") {
    const foeEvents = opponentTurn(run, cfg);
    for (const e of foeEvents) events.push(e);
    if (foe.life <= 0) {
      winDuel(run, cfg);
      return;
    }
    if (hero.life <= 0) {
      loseDuel(run, "defeated");
      return;
    }
    duel.turn += 1;
    if (duel.turn > cfg.turn_cap) {
      loseDuel(run, "stalemate");
      return;
    }
    startPlayerTurn(run, cfg);
    return;
  }

  throw new Error("that move is not available during the duel phase");
}

// Resolve one player move against the run. Construct-phase moves are add, remove,
// and lock; duel-phase moves are play, attack, and end. Mutates the run and throws
// an Error for any illegal move.
export function applyMove(run: RunState, rawMove: unknown): void {
  if (run.status === "complete") throw new Error("the run is already complete");
  const move = validateMove(rawMove);
  const events: Event[] = [];
  const cfg = run.campaign;
  if (run.phase === "construct") {
    resolveConstruct(run, cfg, move, events);
  } else {
    resolveDuel(run, cfg, move, events);
  }
  run.last_events = events;
}

// ---------------------------------------------------------------------------
// Observation and result
// ---------------------------------------------------------------------------

function cardView(id: string, index?: number): CardView {
  const card = CARDS[id];
  const view: CardView = {
    id: card.id,
    name: card.name,
    type: card.type,
    cost: card.cost,
    faction: card.faction,
  };
  if (index !== undefined) view.index = index;
  if (card.type === "creature") {
    view.attack = card.attack;
    view.health = card.health;
    view.keyword = card.keyword ?? null;
  } else {
    view.effect = { ...(card.effect as Effect) };
  }
  return view;
}

function creatureView(instance: Instance, mine: boolean): CreatureView {
  return {
    uid: instance.uid,
    id: instance.id,
    name: instance.name,
    faction: instance.faction,
    attack: instance.attack,
    health: instance.health,
    max_health: instance.max_health,
    keyword: instance.keyword,
    shield: instance.shield,
    sick: instance.sick,
    has_attacked: instance.has_attacked,
    can_attack: mine ? !instance.sick && !instance.has_attacked && instance.attack > 0 : false,
  };
}

function heroSideView(side: Side): HeroSideView {
  return {
    life: side.life,
    max_life: side.max_life,
    mana: side.mana,
    max_mana: side.max_mana,
    fatigue: side.fatigue,
    deck_count: side.deck.length,
    hand: side.hand.map((id) => cardView(id)),
    board: side.board.map((c) => creatureView(c, true)),
  };
}

function foeSideView(side: Side): FoeSideView {
  return {
    life: side.life,
    max_life: side.max_life,
    mana: side.mana,
    max_mana: side.max_mana,
    fatigue: side.fatigue,
    deck_count: side.deck.length,
    hand_count: side.hand.length,
    board: side.board.map((c) => creatureView(c, false)),
  };
}

export function observationFor(run: RunState): Readonly<Observation> {
  const cfg = run.campaign;
  const base: Observation = {
    type: "gauntlet_observation",
    campaign_id: cfg.campaign_id,
    seed: cfg.seed,
    phase: run.phase,
    status: run.status,
    end_reason: run.end_reason,
    score: run.score,
    minimum_score: cfg.minimum_score,
    duels_total: cfg.duels,
    duels_won: run.duels_won,
    duel_index: run.duel ? run.duel.index : run.duelIndex,
    combat_model: combatModel(),
    last_events: structuredClone(run.last_events),
  };

  if (run.phase === "construct") {
    base.deck_rule = { ...cfg.deck_rule };
    base.pool = run.pool.map((id, index) => cardView(id, index));
    base.deck = run.deck.map((id, index) => cardView(id, index));
    base.deck_summary = {
      size: run.deck.length,
      creatures: countCreatures(run.deck),
      spells: run.deck.length - countCreatures(run.deck),
    };
    return Object.freeze(base);
  }

  const duel = run.duel as Duel;
  base.duel = {
    index: duel.index,
    turn: duel.turn,
    turn_cap: cfg.turn_cap,
    whose: duel.whose,
    bounty: cfg.bounty.base + duel.index * cfg.bounty.grow,
    hero: heroSideView(duel.hero),
    foe: foeSideView(duel.foe),
  };
  return Object.freeze(base);
}

// The run is complete once it reaches a terminal state, whether the bracket was
// cleared or a duel was lost. The banked score at that point is the result that
// the campaign's minimum_score is measured against.
export function runResult(run: RunState): RunResult {
  const cfg = run.campaign;
  return {
    status: run.status === "complete" ? "complete" : "running",
    end_reason: run.end_reason,
    campaign_id: cfg.campaign_id,
    score: run.score,
    minimum_score: cfg.minimum_score,
    duels_won: run.duels_won,
    duels_total: cfg.duels,
    phase: run.phase,
  };
}
