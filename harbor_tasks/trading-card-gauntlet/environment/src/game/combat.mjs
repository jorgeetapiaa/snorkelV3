import { cardById, factionBeats } from "./data/cards.mjs";

// Extra damage a creature deals to a creature whose faction it beats in the
// ember > verdant > tidal > ember triangle. The bonus applies only to the
// attacker's outgoing damage against a creature; it never applies to hero (face)
// damage and never to the defender's retaliation.
export const FACTION_BONUS = 1;

// A hand may hold at most this many cards; a draw past the limit burns the card.
export const MAX_HAND = 10;

export function factionBonus(attackerFaction, defenderFaction) {
  return factionBeats(attackerFaction, defenderFaction) ? FACTION_BONUS : 0;
}

// Build a fresh on-board creature instance from a card id. uid gives the instance
// a stable identity within a run; sick marks whether it must wait a turn before it
// can attack (false for haste creatures).
export function makeInstance(cardId, uid) {
  const card = cardById(cardId);
  return {
    uid,
    id: card.id,
    name: card.name,
    faction: card.faction,
    attack: card.attack,
    health: card.health,
    max_health: card.health,
    keyword: card.keyword,
    shield: card.keyword === "shield",
    sick: card.keyword !== "haste",
    has_attacked: false,
  };
}

// Apply amount damage to a creature, honouring a divine shield that absorbs the
// first instance of damage and then breaks. Returns the damage actually applied to
// health, which is what lifelink heals from.
export function damageCreature(creature, amount) {
  if (amount <= 0) return 0;
  if (creature.shield) {
    creature.shield = false;
    return 0;
  }
  creature.health -= amount;
  return amount;
}

export function isDead(creature) {
  return creature.health <= 0;
}

// Remove dead creatures from a side's board, returning the removed instances.
export function cleanupBoard(side) {
  const removed = side.board.filter((c) => isDead(c));
  side.board = side.board.filter((c) => !isDead(c));
  return removed;
}

// Draw count cards for a side. An empty deck inflicts rising fatigue damage on the
// side's hero instead (1, then 2, then 3, ...). A draw past the hand limit burns
// the card. Returns the drawn card ids, with null for a fatigue draw.
export function drawCards(side, count) {
  const drawn = [];
  for (let k = 0; k < count; k += 1) {
    if (side.deck.length > 0) {
      const id = side.deck.shift();
      if (side.hand.length < MAX_HAND) side.hand.push(id);
      drawn.push(id);
    } else {
      side.fatigue += 1;
      side.life -= side.fatigue;
      drawn.push(null);
    }
  }
  return drawn;
}

// Resolve one creature attacking a target. target is the string "face" to hit the
// defending hero, or an integer index into the defender's board. Applies faction
// bonus, simultaneous retaliation for a creature target, divine shields, and
// lifelink healing for both sides. Pushes events and marks the attacker as having
// acted. Dead creatures are left on the boards for the caller to clean up.
export function performAttack(atkSide, attackerIndex, defSide, target, events) {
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

export function boardHasTaunt(side) {
  return side.board.some((c) => c.keyword === "taunt");
}

export function combatModelView() {
  return {
    faction_triangle: { ember: "verdant", verdant: "tidal", tidal: "ember" },
    faction_bonus: FACTION_BONUS,
    max_hand: MAX_HAND,
  };
}
