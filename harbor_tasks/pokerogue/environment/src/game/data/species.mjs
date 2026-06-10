// Species roster. Each entry lists the typing, the six base stats
// (hp, atk, def, spa, spd, spe), and a fixed four-move set. Teams and enemy
// encounters are drawn from this roster, so every battler has a known kit.
export const SPECIES = {
  charizard: { name: "charizard", types: ["fire", "flying"], base: { hp: 78, atk: 84, def: 78, spa: 109, spd: 85, spe: 100 }, moves: ["flamethrower", "air_slash", "dragon_pulse", "brick_break"] },
  blastoise: { name: "blastoise", types: ["water"], base: { hp: 79, atk: 83, def: 100, spa: 85, spd: 105, spe: 78 }, moves: ["surf", "ice_beam", "flash_cannon", "body_slam"] },
  venusaur: { name: "venusaur", types: ["grass", "poison"], base: { hp: 80, atk: 82, def: 83, spa: 100, spd: 100, spe: 80 }, moves: ["energy_ball", "sludge_bomb", "earthquake", "body_slam"] },
  pikachu: { name: "pikachu", types: ["electric"], base: { hp: 35, atk: 55, def: 40, spa: 50, spd: 50, spe: 90 }, moves: ["thunderbolt", "iron_head", "brick_break", "surf"] },
  gengar: { name: "gengar", types: ["ghost", "poison"], base: { hp: 60, atk: 65, def: 60, spa: 130, spd: 75, spe: 110 }, moves: ["shadow_ball", "sludge_bomb", "psychic", "thunderbolt"] },
  machamp: { name: "machamp", types: ["fighting"], base: { hp: 90, atk: 130, def: 80, spa: 65, spd: 85, spe: 55 }, moves: ["brick_break", "rock_slide", "crunch", "earthquake"] },
  alakazam: { name: "alakazam", types: ["psychic"], base: { hp: 55, atk: 50, def: 45, spa: 135, spd: 95, spe: 120 }, moves: ["psychic", "shadow_ball", "energy_ball", "dragon_pulse"] },
  gyarados: { name: "gyarados", types: ["water", "flying"], base: { hp: 95, atk: 125, def: 79, spa: 60, spd: 100, spe: 81 }, moves: ["aqua_tail", "crunch", "earthquake", "ice_shard"] },
  dragonite: { name: "dragonite", types: ["dragon", "flying"], base: { hp: 91, atk: 134, def: 95, spa: 100, spd: 100, spe: 80 }, moves: ["dragon_claw", "fire_punch", "earthquake", "wing_attack"] },
  snorlax: { name: "snorlax", types: ["normal"], base: { hp: 160, atk: 110, def: 65, spa: 65, spd: 110, spe: 30 }, moves: ["body_slam", "crunch", "earthquake", "fire_punch"] },
  arcanine: { name: "arcanine", types: ["fire"], base: { hp: 90, atk: 110, def: 80, spa: 100, spd: 80, spe: 95 }, moves: ["flamethrower", "fire_punch", "crunch", "wing_attack"] },
  lapras: { name: "lapras", types: ["water", "ice"], base: { hp: 130, atk: 85, def: 80, spa: 85, spd: 95, spe: 60 }, moves: ["surf", "ice_beam", "body_slam", "psychic"] },
  nidoking: { name: "nidoking", types: ["poison", "ground"], base: { hp: 81, atk: 102, def: 77, spa: 85, spd: 75, spe: 85 }, moves: ["earthquake", "poison_jab", "ice_beam", "flamethrower"] },
  scizor: { name: "scizor", types: ["bug", "steel"], base: { hp: 70, atk: 130, def: 100, spa: 55, spd: 80, spe: 65 }, moves: ["iron_head", "bug_bite", "brick_break", "ice_shard"] },
  tyranitar: { name: "tyranitar", types: ["rock", "dark"], base: { hp: 100, atk: 134, def: 110, spa: 95, spd: 100, spe: 61 }, moves: ["crunch", "rock_slide", "earthquake", "fire_punch"] },
  gardevoir: { name: "gardevoir", types: ["psychic", "fairy"], base: { hp: 68, atk: 65, def: 65, spa: 125, spd: 115, spe: 80 }, moves: ["moonblast", "psychic", "shadow_ball", "energy_ball"] },
  aerodactyl: { name: "aerodactyl", types: ["rock", "flying"], base: { hp: 80, atk: 105, def: 65, spa: 60, spd: 75, spe: 130 }, moves: ["rock_slide", "wing_attack", "crunch", "fire_punch"] },
  vaporeon: { name: "vaporeon", types: ["water"], base: { hp: 130, atk: 65, def: 60, spa: 110, spd: 95, spe: 65 }, moves: ["surf", "ice_beam", "shadow_ball", "body_slam"] },
  jolteon: { name: "jolteon", types: ["electric"], base: { hp: 65, atk: 65, def: 60, spa: 110, spd: 95, spe: 130 }, moves: ["thunderbolt", "shadow_ball", "air_slash", "body_slam"] },
  magnezone: { name: "magnezone", types: ["electric", "steel"], base: { hp: 70, atk: 70, def: 115, spa: 130, spd: 90, spe: 60 }, moves: ["thunderbolt", "flash_cannon", "ice_beam", "body_slam"] },
};

export const SPECIES_IDS = Object.keys(SPECIES);

export function speciesData(id) {
  const entry = SPECIES[id];
  if (!entry) throw new Error(`unknown species ${id}`);
  return entry;
}
