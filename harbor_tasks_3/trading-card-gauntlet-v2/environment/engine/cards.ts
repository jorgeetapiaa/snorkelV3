// The card catalogue. Every card has a stable id, a mana cost, a faction, and a
// type. Creatures carry attack, health, and an optional keyword; spells carry an
// effect. Keywords:
//   taunt    - the enemy must attack this creature before the hero or other creatures
//   haste    - can attack the turn it is played (no summoning sickness)
//   shield   - the first instance of damage it would take is ignored, then the shield breaks
//   lifelink - when it deals combat or spell damage, its controller's hero heals that much
// Spell effects:
//   { kind: "bolt", amount }          deal amount damage to a chosen target (enemy creature or the enemy hero)
//   { kind: "buff", attack, health }  permanently add stats to a friendly creature
//   { kind: "draw", count }           draw count cards from your deck
//
// Factions form a triangle: ember beats verdant, verdant beats tidal, tidal beats
// ember. When a creature attacks a creature whose faction it beats, it deals a
// bonus of extra damage (see gauntlet.ts). The triangle does not apply to hero
// (face) damage, because the hero has no faction.

export type Faction = "ember" | "verdant" | "tidal";
export type Keyword = "taunt" | "haste" | "shield" | "lifelink" | null;

export type Effect =
  | { kind: "bolt"; amount: number }
  | { kind: "buff"; attack: number; health: number }
  | { kind: "draw"; count: number };

export interface Card {
  id: string;
  name: string;
  type: "creature" | "spell";
  cost: number;
  faction: Faction;
  attack?: number;
  health?: number;
  keyword?: Keyword;
  effect?: Effect;
}

export const FACTIONS: Faction[] = ["ember", "verdant", "tidal"];

const BEATS: Record<Faction, Faction> = {
  ember: "verdant",
  verdant: "tidal",
  tidal: "ember",
};

export function factionBeats(attacker: Faction, defender: Faction): boolean {
  return BEATS[attacker] === defender;
}

export const CARDS: Record<string, Card> = {
  // ---- one-drops ----
  emberwhelp: { id: "emberwhelp", name: "Ember Whelp", type: "creature", cost: 1, faction: "ember", attack: 2, health: 1, keyword: "haste" },
  cinderrat: { id: "cinderrat", name: "Cinder Rat", type: "creature", cost: 1, faction: "ember", attack: 1, health: 2, keyword: null },
  sproutling: { id: "sproutling", name: "Sproutling", type: "creature", cost: 1, faction: "verdant", attack: 1, health: 2, keyword: null },
  tidepup: { id: "tidepup", name: "Tide Pup", type: "creature", cost: 1, faction: "tidal", attack: 2, health: 1, keyword: null },

  // ---- two-drops ----
  emberpike: { id: "emberpike", name: "Ember Pike", type: "creature", cost: 2, faction: "ember", attack: 3, health: 2, keyword: null },
  thornguard: { id: "thornguard", name: "Thorn Guard", type: "creature", cost: 2, faction: "verdant", attack: 2, health: 3, keyword: "taunt" },
  tideguard: { id: "tideguard", name: "Tide Guard", type: "creature", cost: 2, faction: "tidal", attack: 1, health: 4, keyword: "taunt" },
  verdantcub: { id: "verdantcub", name: "Verdant Cub", type: "creature", cost: 2, faction: "verdant", attack: 3, health: 2, keyword: null },

  // ---- three-drops ----
  ashwarden: { id: "ashwarden", name: "Ash Warden", type: "creature", cost: 3, faction: "ember", attack: 3, health: 4, keyword: null },
  grovekeeper: { id: "grovekeeper", name: "Grove Keeper", type: "creature", cost: 3, faction: "verdant", attack: 2, health: 5, keyword: "taunt" },
  wavecaller: { id: "wavecaller", name: "Wave Caller", type: "creature", cost: 3, faction: "tidal", attack: 4, health: 3, keyword: null },
  emberknight: { id: "emberknight", name: "Ember Knight", type: "creature", cost: 3, faction: "ember", attack: 3, health: 4, keyword: "lifelink" },

  // ---- four-drops ----
  sentinel: { id: "sentinel", name: "Grove Sentinel", type: "creature", cost: 4, faction: "verdant", attack: 4, health: 6, keyword: "taunt" },
  tidelord: { id: "tidelord", name: "Tide Lord", type: "creature", cost: 4, faction: "tidal", attack: 5, health: 5, keyword: null },
  emberbrute: { id: "emberbrute", name: "Ember Brute", type: "creature", cost: 4, faction: "ember", attack: 6, health: 4, keyword: null },
  lifewarden: { id: "lifewarden", name: "Tide Warden", type: "creature", cost: 4, faction: "tidal", attack: 4, health: 5, keyword: "lifelink" },
  shieldbearer: { id: "shieldbearer", name: "Shield Bearer", type: "creature", cost: 4, faction: "verdant", attack: 4, health: 4, keyword: "shield" },

  // ---- five-drops ----
  warcaptain: { id: "warcaptain", name: "War Captain", type: "creature", cost: 5, faction: "ember", attack: 6, health: 6, keyword: null },
  ancient: { id: "ancient", name: "Elder Ancient", type: "creature", cost: 5, faction: "verdant", attack: 5, health: 8, keyword: "taunt" },

  // ---- big drops ----
  leviathan: { id: "leviathan", name: "Leviathan", type: "creature", cost: 6, faction: "tidal", attack: 7, health: 7, keyword: null },
  emberdrake: { id: "emberdrake", name: "Ember Drake", type: "creature", cost: 6, faction: "ember", attack: 6, health: 6, keyword: "shield" },
  worldtree: { id: "worldtree", name: "World Tree", type: "creature", cost: 7, faction: "verdant", attack: 6, health: 10, keyword: "taunt" },

  // ---- spells ----
  firebolt: { id: "firebolt", name: "Firebolt", type: "spell", cost: 1, faction: "ember", effect: { kind: "bolt", amount: 3 } },
  emberrush: { id: "emberrush", name: "Ember Rush", type: "spell", cost: 2, faction: "ember", effect: { kind: "buff", attack: 3, health: 1 } },
  wildgrowth: { id: "wildgrowth", name: "Wild Growth", type: "spell", cost: 2, faction: "verdant", effect: { kind: "buff", attack: 2, health: 2 } },
  foretell: { id: "foretell", name: "Foretell", type: "spell", cost: 2, faction: "tidal", effect: { kind: "draw", count: 2 } },
  tidalwave: { id: "tidalwave", name: "Tidal Wave", type: "spell", cost: 3, faction: "tidal", effect: { kind: "bolt", amount: 5 } },
  scorch: { id: "scorch", name: "Scorch", type: "spell", cost: 4, faction: "ember", effect: { kind: "bolt", amount: 6 } },
};

export const CARD_IDS: string[] = Object.keys(CARDS);
export const CREATURE_IDS: string[] = CARD_IDS.filter((id) => CARDS[id].type === "creature");
export const SPELL_IDS: string[] = CARD_IDS.filter((id) => CARDS[id].type === "spell");

export function cardById(id: string): Card {
  const card = CARDS[id];
  if (!card) throw new Error(`unknown card id ${id}`);
  return card;
}
