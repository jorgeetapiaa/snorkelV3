// Unit roster. Each entry lists a cost tier (1 cheap to 5 premium), a combat
// role (front units are targeted before back units), an origin trait, a class
// trait, and the four base stats at one star: hp (life), attack (damage before
// the target's armor), armor (flat damage reduction), and speed (turn order in
// combat). The shop draws units from this roster, so every offer is one of these
// cards. Higher tiers are stronger but rarer in the shop.
export const UNITS = {
  // Tier 1
  ironhide: { name: "ironhide", cost: 1, role: "front", origin: "vanguard", class: "guardian", base: { hp: 650, attack: 38, armor: 40, speed: 80 } },
  cinderpup: { name: "cinderpup", cost: 1, role: "back", origin: "emberkin", class: "ranger", base: { hp: 470, attack: 52, armor: 12, speed: 118 } },
  frostmite: { name: "frostmite", cost: 1, role: "front", origin: "frostborn", class: "brawler", base: { hp: 600, attack: 40, armor: 30, speed: 88 } },
  votary: { name: "votary", cost: 1, role: "back", origin: "hallowed", class: "mystic", base: { hp: 520, attack: 44, armor: 18, speed: 102 } },
  zephyrling: { name: "zephyrling", cost: 1, role: "back", origin: "stormcaller", class: "assassin", base: { hp: 480, attack: 54, armor: 12, speed: 128 } },
  graveling: { name: "graveling", cost: 1, role: "front", origin: "vanguard", class: "brawler", base: { hp: 610, attack: 43, armor: 30, speed: 86 } },

  // Tier 2
  emberward: { name: "emberward", cost: 2, role: "front", origin: "emberkin", class: "guardian", base: { hp: 760, attack: 46, armor: 42, speed: 82 } },
  frostarcher: { name: "frostarcher", cost: 2, role: "back", origin: "frostborn", class: "ranger", base: { hp: 600, attack: 60, armor: 16, speed: 112 } },
  sanctifex: { name: "sanctifex", cost: 2, role: "back", origin: "hallowed", class: "mystic", base: { hp: 660, attack: 52, armor: 22, speed: 100 } },
  stormblade: { name: "stormblade", cost: 2, role: "back", origin: "stormcaller", class: "assassin", base: { hp: 590, attack: 66, armor: 14, speed: 126 } },
  bulwark: { name: "bulwark", cost: 2, role: "front", origin: "vanguard", class: "guardian", base: { hp: 820, attack: 44, armor: 48, speed: 78 } },

  // Tier 3
  magmafist: { name: "magmafist", cost: 3, role: "front", origin: "emberkin", class: "brawler", base: { hp: 900, attack: 62, armor: 38, speed: 90 } },
  rimewarden: { name: "rimewarden", cost: 3, role: "front", origin: "frostborn", class: "guardian", base: { hp: 880, attack: 56, armor: 52, speed: 84 } },
  seraph: { name: "seraph", cost: 3, role: "back", origin: "hallowed", class: "ranger", base: { hp: 720, attack: 78, armor: 20, speed: 116 } },
  tempestcaller: { name: "tempestcaller", cost: 3, role: "back", origin: "stormcaller", class: "mystic", base: { hp: 740, attack: 72, armor: 24, speed: 110 } },
  nightstalker: { name: "nightstalker", cost: 3, role: "back", origin: "vanguard", class: "assassin", base: { hp: 700, attack: 84, armor: 18, speed: 132 } },

  // Tier 4
  infernal: { name: "infernal", cost: 4, role: "front", origin: "emberkin", class: "brawler", base: { hp: 1080, attack: 80, armor: 46, speed: 92 } },
  glacierlord: { name: "glacierlord", cost: 4, role: "front", origin: "frostborn", class: "guardian", base: { hp: 1120, attack: 72, armor: 60, speed: 82 } },
  archseraph: { name: "archseraph", cost: 4, role: "back", origin: "hallowed", class: "mystic", base: { hp: 900, attack: 92, armor: 26, speed: 112 } },
  stormherald: { name: "stormherald", cost: 4, role: "back", origin: "stormcaller", class: "ranger", base: { hp: 880, attack: 100, armor: 22, speed: 120 } },

  // Tier 5
  cataclysm: { name: "cataclysm", cost: 5, role: "front", origin: "emberkin", class: "brawler", base: { hp: 1380, attack: 108, armor: 52, speed: 95 } },
  worldroot: { name: "worldroot", cost: 5, role: "front", origin: "vanguard", class: "guardian", base: { hp: 1480, attack: 96, armor: 66, speed: 80 } },
  voidreaper: { name: "voidreaper", cost: 5, role: "back", origin: "hallowed", class: "assassin", base: { hp: 1080, attack: 140, armor: 28, speed: 138 } },
  skybreaker: { name: "skybreaker", cost: 5, role: "back", origin: "stormcaller", class: "ranger", base: { hp: 1120, attack: 128, armor: 26, speed: 122 } },
};

export const UNIT_IDS = Object.keys(UNITS);

export const UNITS_BY_TIER = (() => {
  const byTier = { 1: [], 2: [], 3: [], 4: [], 5: [] };
  for (const id of UNIT_IDS) byTier[UNITS[id].cost].push(id);
  return byTier;
})();

export function unitData(id) {
  const entry = UNITS[id];
  if (!entry) throw new Error(`unknown unit ${id}`);
  return entry;
}
