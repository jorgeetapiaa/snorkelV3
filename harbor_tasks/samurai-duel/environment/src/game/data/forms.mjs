// Form catalogue. Each form is a strike thrown from one of the three stances,
// with a base power, accuracy (percent), and ki cost. There are three forms per
// stance: a light form that is cheap and always connects, a driving form, and a
// heavy finisher that hits hardest but costs the most ki and is less accurate. A
// form can always be selected, but throwing it with less ki than its cost lands
// a rushed, weakened strike (see combat.mjs).
export const FORMS = {
  // high stance
  high_slice: { name: "high_slice", stance: "high", power: 45, accuracy: 100, ki_cost: 12 },
  high_arc: { name: "high_arc", stance: "high", power: 75, accuracy: 100, ki_cost: 22 },
  high_fall: { name: "high_fall", stance: "high", power: 110, accuracy: 90, ki_cost: 40 },
  // mid stance
  mid_thrust: { name: "mid_thrust", stance: "mid", power: 45, accuracy: 100, ki_cost: 12 },
  mid_drive: { name: "mid_drive", stance: "mid", power: 75, accuracy: 100, ki_cost: 22 },
  mid_pierce: { name: "mid_pierce", stance: "mid", power: 105, accuracy: 95, ki_cost: 36 },
  // low stance
  low_sweep: { name: "low_sweep", stance: "low", power: 45, accuracy: 100, ki_cost: 12 },
  low_gash: { name: "low_gash", stance: "low", power: 75, accuracy: 100, ki_cost: 22 },
  low_reave: { name: "low_reave", stance: "low", power: 110, accuracy: 90, ki_cost: 38 },
};

export function formData(id) {
  const form = FORMS[id];
  if (!form) throw new Error(`unknown form ${id}`);
  return form;
}
