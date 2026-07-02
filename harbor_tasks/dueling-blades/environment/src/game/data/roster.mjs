// Fencer roster. Each entry lists a defensive stance (the class attacks are
// weighed against), a signature line (whose blade actions gain a style bonus),
// the five base stats (vitality, finesse, defense, speed, endurance), and a
// fixed blade-action kit. Squads and opponents are drawn from this roster, so
// every fencer has a known set of options. endurance feeds the composure pool;
// speed and current composure decide who strikes first.
export const ROSTER = {
  bastille: { name: "bastille", stance: "quarte", signature: "thrust", base: { vitality: 150, finesse: 120, defense: 105, speed: 45, endurance: 95 }, blades: ["thrust_probe", "thrust_extend", "thrust_fleche", "cut_slash"] },
  rampart: { name: "rampart", stance: "quarte", signature: "cut", base: { vitality: 140, finesse: 95, defense: 130, speed: 50, endurance: 100 }, blades: ["cut_slash", "cut_draw", "cut_moulinet", "thrust_probe"] },
  lodestone: { name: "lodestone", stance: "quarte", signature: "feint", base: { vitality: 135, finesse: 110, defense: 120, speed: 40, endurance: 110 }, blades: ["feint_flick", "feint_double", "feint_coule"] },
  aegis: { name: "aegis", stance: "sixte", signature: "thrust", base: { vitality: 158, finesse: 100, defense: 110, speed: 38, endurance: 90 }, blades: ["thrust_probe", "thrust_extend", "thrust_fleche", "cut_draw"] },
  keystone: { name: "keystone", stance: "sixte", signature: "cut", base: { vitality: 130, finesse: 105, defense: 125, speed: 55, endurance: 105 }, blades: ["cut_slash", "cut_draw", "cut_moulinet"] },
  sabreur: { name: "sabreur", stance: "sixte", signature: "feint", base: { vitality: 110, finesse: 118, defense: 90, speed: 88, endurance: 95 }, blades: ["feint_flick", "feint_double", "feint_coule", "thrust_probe"] },
  tempo: { name: "tempo", stance: "octave", signature: "thrust", base: { vitality: 115, finesse: 112, defense: 95, speed: 82, endurance: 100 }, blades: ["thrust_probe", "thrust_extend", "thrust_fleche", "cut_slash"] },
  vigil: { name: "vigil", stance: "octave", signature: "cut", base: { vitality: 120, finesse: 108, defense: 100, speed: 76, endurance: 102 }, blades: ["cut_slash", "cut_draw", "cut_moulinet", "thrust_probe"] },
  reprise: { name: "reprise", stance: "octave", signature: "feint", base: { vitality: 105, finesse: 125, defense: 80, speed: 95, endurance: 92 }, blades: ["feint_flick", "feint_double", "feint_coule"] },
  lancet: { name: "lancet", stance: "quarte", signature: "thrust", base: { vitality: 118, finesse: 110, defense: 98, speed: 80, endurance: 98 }, blades: ["thrust_probe", "thrust_extend", "thrust_fleche", "cut_draw"] },
  epee: { name: "epee", stance: "sixte", signature: "thrust", base: { vitality: 88, finesse: 120, defense: 65, speed: 128, endurance: 85 }, blades: ["thrust_probe", "thrust_extend", "thrust_fleche", "cut_slash"] },
  flanc: { name: "flanc", stance: "octave", signature: "cut", base: { vitality: 85, finesse: 122, defense: 60, speed: 132, endurance: 82 }, blades: ["cut_slash", "cut_draw", "cut_moulinet", "thrust_probe"] },
  glissade: { name: "glissade", stance: "quarte", signature: "cut", base: { vitality: 92, finesse: 110, defense: 70, speed: 118, endurance: 88 }, blades: ["cut_slash", "cut_draw", "thrust_probe"] },
  volt: { name: "volt", stance: "sixte", signature: "feint", base: { vitality: 80, finesse: 115, defense: 58, speed: 135, endurance: 80 }, blades: ["feint_flick", "feint_double", "feint_coule", "cut_slash"] },
  stiletto: { name: "stiletto", stance: "octave", signature: "thrust", base: { vitality: 90, finesse: 118, defense: 66, speed: 124, endurance: 86 }, blades: ["thrust_probe", "thrust_extend", "thrust_fleche"] },
  tulwar: { name: "tulwar", stance: "quarte", signature: "feint", base: { vitality: 125, finesse: 120, defense: 92, speed: 70, endurance: 96 }, blades: ["feint_flick", "feint_double", "feint_coule", "thrust_extend"] },
};

export const ROSTER_IDS = Object.keys(ROSTER);

export function fencerData(id) {
  const entry = ROSTER[id];
  if (!entry) throw new Error(`unknown fencer ${id}`);
  return entry;
}
