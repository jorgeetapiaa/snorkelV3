// Move catalogue. Each move has a type, a category (physical or special),
// base power, accuracy (percent), power points, and an optional secondary
// status effect with a proc chance. Status moves use category "status" with
// power 0. The data is intentionally compact but faithful to the real moves.
export const MOVES = {
  tackle: { name: "tackle", type: "normal", category: "physical", power: 40, accuracy: 100, pp: 35 },
  body_slam: { name: "body_slam", type: "normal", category: "physical", power: 85, accuracy: 100, pp: 15, status: { kind: "paralysis", chance: 30 } },
  hyper_beam: { name: "hyper_beam", type: "normal", category: "special", power: 150, accuracy: 90, pp: 5 },
  ember: { name: "ember", type: "fire", category: "special", power: 40, accuracy: 100, pp: 25, status: { kind: "burn", chance: 10 } },
  flamethrower: { name: "flamethrower", type: "fire", category: "special", power: 90, accuracy: 100, pp: 15, status: { kind: "burn", chance: 10 } },
  fire_punch: { name: "fire_punch", type: "fire", category: "physical", power: 75, accuracy: 100, pp: 15, status: { kind: "burn", chance: 10 } },
  water_gun: { name: "water_gun", type: "water", category: "special", power: 40, accuracy: 100, pp: 25 },
  surf: { name: "surf", type: "water", category: "special", power: 90, accuracy: 100, pp: 15 },
  aqua_tail: { name: "aqua_tail", type: "water", category: "physical", power: 90, accuracy: 90, pp: 10 },
  thunder_shock: { name: "thunder_shock", type: "electric", category: "special", power: 40, accuracy: 100, pp: 30, status: { kind: "paralysis", chance: 10 } },
  thunderbolt: { name: "thunderbolt", type: "electric", category: "special", power: 90, accuracy: 100, pp: 15, status: { kind: "paralysis", chance: 10 } },
  vine_whip: { name: "vine_whip", type: "grass", category: "physical", power: 45, accuracy: 100, pp: 25 },
  energy_ball: { name: "energy_ball", type: "grass", category: "special", power: 90, accuracy: 100, pp: 10 },
  ice_beam: { name: "ice_beam", type: "ice", category: "special", power: 90, accuracy: 100, pp: 10 },
  ice_shard: { name: "ice_shard", type: "ice", category: "physical", power: 40, accuracy: 100, pp: 30 },
  karate_chop: { name: "karate_chop", type: "fighting", category: "physical", power: 50, accuracy: 100, pp: 25 },
  brick_break: { name: "brick_break", type: "fighting", category: "physical", power: 75, accuracy: 100, pp: 15 },
  sludge_bomb: { name: "sludge_bomb", type: "poison", category: "special", power: 90, accuracy: 100, pp: 10, status: { kind: "poison", chance: 30 } },
  poison_jab: { name: "poison_jab", type: "poison", category: "physical", power: 80, accuracy: 100, pp: 20, status: { kind: "poison", chance: 30 } },
  earthquake: { name: "earthquake", type: "ground", category: "physical", power: 100, accuracy: 100, pp: 10 },
  mud_shot: { name: "mud_shot", type: "ground", category: "special", power: 55, accuracy: 95, pp: 15 },
  wing_attack: { name: "wing_attack", type: "flying", category: "physical", power: 60, accuracy: 100, pp: 35 },
  air_slash: { name: "air_slash", type: "flying", category: "special", power: 75, accuracy: 95, pp: 15 },
  psychic: { name: "psychic", type: "psychic", category: "special", power: 90, accuracy: 100, pp: 10 },
  confusion: { name: "confusion", type: "psychic", category: "special", power: 50, accuracy: 100, pp: 25 },
  bug_bite: { name: "bug_bite", type: "bug", category: "physical", power: 60, accuracy: 100, pp: 20 },
  rock_slide: { name: "rock_slide", type: "rock", category: "physical", power: 75, accuracy: 90, pp: 10 },
  rock_throw: { name: "rock_throw", type: "rock", category: "physical", power: 50, accuracy: 90, pp: 15 },
  shadow_ball: { name: "shadow_ball", type: "ghost", category: "special", power: 80, accuracy: 100, pp: 15 },
  dragon_claw: { name: "dragon_claw", type: "dragon", category: "physical", power: 80, accuracy: 100, pp: 15 },
  dragon_pulse: { name: "dragon_pulse", type: "dragon", category: "special", power: 85, accuracy: 100, pp: 10 },
  crunch: { name: "crunch", type: "dark", category: "physical", power: 80, accuracy: 100, pp: 15 },
  iron_head: { name: "iron_head", type: "steel", category: "physical", power: 80, accuracy: 100, pp: 15 },
  flash_cannon: { name: "flash_cannon", type: "steel", category: "special", power: 80, accuracy: 100, pp: 10 },
  moonblast: { name: "moonblast", type: "fairy", category: "special", power: 95, accuracy: 100, pp: 15 },
  play_rough: { name: "play_rough", type: "fairy", category: "physical", power: 90, accuracy: 90, pp: 10 },
  struggle: { name: "struggle", type: "normal", category: "physical", power: 50, accuracy: 100, pp: 1 },
};

export function moveData(id) {
  const move = MOVES[id];
  if (!move) throw new Error(`unknown move ${id}`);
  return move;
}
