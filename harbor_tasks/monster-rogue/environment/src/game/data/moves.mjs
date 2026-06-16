// Move catalogue. Each move has a type, a category (physical or special),
// base power, accuracy (percent), power points, and an optional secondary
// status effect with a proc chance. Status moves use category "status" with
// power 0.
export const MOVES = {
  ram: { name: "ram", type: "normal", category: "physical", power: 40, accuracy: 100, pp: 35 },
  body_crush: { name: "body_crush", type: "normal", category: "physical", power: 85, accuracy: 100, pp: 15, status: { kind: "paralysis", chance: 30 } },
  overbeam: { name: "overbeam", type: "normal", category: "special", power: 150, accuracy: 90, pp: 5 },
  spark: { name: "spark", type: "fire", category: "special", power: 40, accuracy: 100, pp: 25, status: { kind: "burn", chance: 10 } },
  flame_stream: { name: "flame_stream", type: "fire", category: "special", power: 90, accuracy: 100, pp: 15, status: { kind: "burn", chance: 10 } },
  fire_strike: { name: "fire_strike", type: "fire", category: "physical", power: 75, accuracy: 100, pp: 15, status: { kind: "burn", chance: 10 } },
  water_jet: { name: "water_jet", type: "water", category: "special", power: 40, accuracy: 100, pp: 25 },
  tidal_wave: { name: "tidal_wave", type: "water", category: "special", power: 90, accuracy: 100, pp: 15 },
  tail_slam: { name: "tail_slam", type: "water", category: "physical", power: 90, accuracy: 90, pp: 10 },
  static_zap: { name: "static_zap", type: "electric", category: "special", power: 40, accuracy: 100, pp: 30, status: { kind: "paralysis", chance: 10 } },
  bolt_burst: { name: "bolt_burst", type: "electric", category: "special", power: 90, accuracy: 100, pp: 15, status: { kind: "paralysis", chance: 10 } },
  vine_lash: { name: "vine_lash", type: "grass", category: "physical", power: 45, accuracy: 100, pp: 25 },
  nature_orb: { name: "nature_orb", type: "grass", category: "special", power: 90, accuracy: 100, pp: 10 },
  frost_ray: { name: "frost_ray", type: "ice", category: "special", power: 90, accuracy: 100, pp: 10 },
  frost_shard: { name: "frost_shard", type: "ice", category: "physical", power: 40, accuracy: 100, pp: 30 },
  chop: { name: "chop", type: "fighting", category: "physical", power: 50, accuracy: 100, pp: 25 },
  shatter: { name: "shatter", type: "fighting", category: "physical", power: 75, accuracy: 100, pp: 15 },
  toxin_ball: { name: "toxin_ball", type: "poison", category: "special", power: 90, accuracy: 100, pp: 10, status: { kind: "poison", chance: 30 } },
  toxin_jab: { name: "toxin_jab", type: "poison", category: "physical", power: 80, accuracy: 100, pp: 20, status: { kind: "poison", chance: 30 } },
  quake: { name: "quake", type: "ground", category: "physical", power: 100, accuracy: 100, pp: 10 },
  mud_bolt: { name: "mud_bolt", type: "ground", category: "special", power: 55, accuracy: 95, pp: 15 },
  wing_strike: { name: "wing_strike", type: "flying", category: "physical", power: 60, accuracy: 100, pp: 35 },
  air_cleave: { name: "air_cleave", type: "flying", category: "special", power: 75, accuracy: 95, pp: 15 },
  mind_blast: { name: "mind_blast", type: "psychic", category: "special", power: 90, accuracy: 100, pp: 10 },
  mind_pulse: { name: "mind_pulse", type: "psychic", category: "special", power: 50, accuracy: 100, pp: 25 },
  bug_nip: { name: "bug_nip", type: "bug", category: "physical", power: 60, accuracy: 100, pp: 20 },
  rockfall: { name: "rockfall", type: "rock", category: "physical", power: 75, accuracy: 90, pp: 10 },
  rock_toss: { name: "rock_toss", type: "rock", category: "physical", power: 50, accuracy: 90, pp: 15 },
  shadow_orb: { name: "shadow_orb", type: "ghost", category: "special", power: 80, accuracy: 100, pp: 15 },
  dragon_slash: { name: "dragon_slash", type: "dragon", category: "physical", power: 80, accuracy: 100, pp: 15 },
  dragon_wave: { name: "dragon_wave", type: "dragon", category: "special", power: 85, accuracy: 100, pp: 10 },
  crunch: { name: "crunch", type: "dark", category: "physical", power: 80, accuracy: 100, pp: 15 },
  iron_rush: { name: "iron_rush", type: "steel", category: "physical", power: 80, accuracy: 100, pp: 15 },
  steel_beam: { name: "steel_beam", type: "steel", category: "special", power: 80, accuracy: 100, pp: 10 },
  lunar_blast: { name: "lunar_blast", type: "fairy", category: "special", power: 95, accuracy: 100, pp: 15 },
  rough_play: { name: "rough_play", type: "fairy", category: "physical", power: 90, accuracy: 90, pp: 10 },
  struggle: { name: "struggle", type: "normal", category: "physical", power: 50, accuracy: 100, pp: 1 },
};

export function moveData(id) {
  const move = MOVES[id];
  if (!move) throw new Error(`unknown move ${id}`);
  return move;
}
