// Species roster. Each entry lists the typing, the six base stats
// (hp, atk, def, spa, spd, spe), and a fixed four-move set. Teams and enemy
// encounters are drawn from this roster, so every battler has a known kit.
export const SPECIES = {
  emberwing: { name: "emberwing", types: ["fire", "flying"], base: { hp: 78, atk: 84, def: 78, spa: 109, spd: 85, spe: 100 }, moves: ["flame_stream", "air_cleave", "dragon_wave", "shatter"] },
  tideguard: { name: "tideguard", types: ["water"], base: { hp: 79, atk: 83, def: 100, spa: 85, spd: 105, spe: 78 }, moves: ["tidal_wave", "frost_ray", "steel_beam", "body_crush"] },
  thornback: { name: "thornback", types: ["grass", "poison"], base: { hp: 80, atk: 82, def: 83, spa: 100, spd: 100, spe: 80 }, moves: ["nature_orb", "toxin_ball", "quake", "body_crush"] },
  sparkling: { name: "sparkling", types: ["electric"], base: { hp: 35, atk: 55, def: 40, spa: 50, spd: 50, spe: 90 }, moves: ["bolt_burst", "iron_rush", "shatter", "tidal_wave"] },
  shadeveil: { name: "shadeveil", types: ["ghost", "poison"], base: { hp: 60, atk: 65, def: 60, spa: 130, spd: 75, spe: 110 }, moves: ["shadow_orb", "toxin_ball", "mind_blast", "bolt_burst"] },
  ironfist: { name: "ironfist", types: ["fighting"], base: { hp: 90, atk: 130, def: 80, spa: 65, spd: 85, spe: 55 }, moves: ["shatter", "rockfall", "crunch", "quake"] },
  mindweaver: { name: "mindweaver", types: ["psychic"], base: { hp: 55, atk: 50, def: 45, spa: 135, spd: 95, spe: 120 }, moves: ["mind_blast", "shadow_orb", "nature_orb", "dragon_wave"] },
  stormserpent: { name: "stormserpent", types: ["water", "flying"], base: { hp: 95, atk: 125, def: 79, spa: 60, spd: 100, spe: 81 }, moves: ["tail_slam", "crunch", "quake", "frost_shard"] },
  skywyrm: { name: "skywyrm", types: ["dragon", "flying"], base: { hp: 91, atk: 134, def: 95, spa: 100, spd: 100, spe: 80 }, moves: ["dragon_slash", "fire_strike", "quake", "wing_strike"] },
  bulkram: { name: "bulkram", types: ["normal"], base: { hp: 160, atk: 110, def: 65, spa: 65, spd: 110, spe: 30 }, moves: ["body_crush", "crunch", "quake", "fire_strike"] },
  blazehound: { name: "blazehound", types: ["fire"], base: { hp: 90, atk: 110, def: 80, spa: 100, spd: 80, spe: 95 }, moves: ["flame_stream", "fire_strike", "crunch", "wing_strike"] },
  frostfin: { name: "frostfin", types: ["water", "ice"], base: { hp: 130, atk: 85, def: 80, spa: 85, spd: 95, spe: 60 }, moves: ["tidal_wave", "frost_ray", "body_crush", "mind_blast"] },
  venomhorn: { name: "venomhorn", types: ["poison", "ground"], base: { hp: 81, atk: 102, def: 77, spa: 85, spd: 75, spe: 85 }, moves: ["quake", "toxin_jab", "frost_ray", "flame_stream"] },
  bladeclaw: { name: "bladeclaw", types: ["bug", "steel"], base: { hp: 70, atk: 130, def: 100, spa: 55, spd: 80, spe: 65 }, moves: ["iron_rush", "bug_nip", "shatter", "frost_shard"] },
  stonefang: { name: "stonefang", types: ["rock", "dark"], base: { hp: 100, atk: 134, def: 110, spa: 95, spd: 100, spe: 61 }, moves: ["crunch", "rockfall", "quake", "fire_strike"] },
  auracaster: { name: "auracaster", types: ["psychic", "fairy"], base: { hp: 68, atk: 65, def: 65, spa: 125, spd: 115, spe: 80 }, moves: ["lunar_blast", "mind_blast", "shadow_orb", "nature_orb"] },
  skypiercer: { name: "skypiercer", types: ["rock", "flying"], base: { hp: 80, atk: 105, def: 65, spa: 60, spd: 75, spe: 130 }, moves: ["rockfall", "wing_strike", "crunch", "fire_strike"] },
  riverspirit: { name: "riverspirit", types: ["water"], base: { hp: 130, atk: 65, def: 60, spa: 110, spd: 95, spe: 65 }, moves: ["tidal_wave", "frost_ray", "shadow_orb", "body_crush"] },
  voltwalker: { name: "voltwalker", types: ["electric"], base: { hp: 65, atk: 65, def: 60, spa: 110, spd: 95, spe: 130 }, moves: ["bolt_burst", "shadow_orb", "air_cleave", "body_crush"] },
  ironpulse: { name: "ironpulse", types: ["electric", "steel"], base: { hp: 70, atk: 70, def: 115, spa: 130, spd: 90, spe: 60 }, moves: ["bolt_burst", "steel_beam", "frost_ray", "body_crush"] },
};

export const SPECIES_IDS = Object.keys(SPECIES);

export function speciesData(id) {
  const entry = SPECIES[id];
  if (!entry) throw new Error(`unknown species ${id}`);
  return entry;
}
