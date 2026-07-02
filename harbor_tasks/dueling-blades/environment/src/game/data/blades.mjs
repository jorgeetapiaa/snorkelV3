// Blade-action catalogue. Each action has an attack line, base power, accuracy
// (percent), and an effort cost drawn from the composure pool. Heavier actions
// hit harder but cost more composure; cheap actions let a fencer keep pressing
// while winded. An action can always be selected, but lunging without enough
// composure lands a fatigued, weakened touch (see combat.mjs).
export const BLADES = {
  // thrust
  thrust_probe: { name: "thrust_probe", line: "thrust", power: 45, accuracy: 100, effort_cost: 12 },
  thrust_extend: { name: "thrust_extend", line: "thrust", power: 75, accuracy: 100, effort_cost: 22 },
  thrust_fleche: { name: "thrust_fleche", line: "thrust", power: 105, accuracy: 95, effort_cost: 36 },
  // cut
  cut_slash: { name: "cut_slash", line: "cut", power: 45, accuracy: 100, effort_cost: 12 },
  cut_draw: { name: "cut_draw", line: "cut", power: 75, accuracy: 100, effort_cost: 22 },
  cut_moulinet: { name: "cut_moulinet", line: "cut", power: 110, accuracy: 90, effort_cost: 38 },
  // feint
  feint_flick: { name: "feint_flick", line: "feint", power: 45, accuracy: 100, effort_cost: 12 },
  feint_double: { name: "feint_double", line: "feint", power: 75, accuracy: 100, effort_cost: 22 },
  feint_coule: { name: "feint_coule", line: "feint", power: 110, accuracy: 90, effort_cost: 40 },
};

export function bladeData(id) {
  const blade = BLADES[id];
  if (!blade) throw new Error(`unknown blade action ${id}`);
  return blade;
}
