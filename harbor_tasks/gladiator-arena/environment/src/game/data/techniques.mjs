// Technique catalogue. Each technique has a weapon damage type, base power,
// accuracy (percent), and a stamina cost. Heavier techniques hit harder but cost
// more stamina; cheap techniques let a gladiator keep swinging while stamina is
// low. A technique can always be selected, but swinging it without enough
// stamina lands a weakened, fatigued blow (see combat.mjs).
export const TECHNIQUES = {
  // slash
  slash_cut: { name: "slash_cut", weapon: "slash", power: 45, accuracy: 100, stamina_cost: 12 },
  slash_rend: { name: "slash_rend", weapon: "slash", power: 75, accuracy: 100, stamina_cost: 22 },
  slash_cleave: { name: "slash_cleave", weapon: "slash", power: 110, accuracy: 90, stamina_cost: 38 },
  // pierce
  pierce_jab: { name: "pierce_jab", weapon: "pierce", power: 45, accuracy: 100, stamina_cost: 12 },
  pierce_thrust: { name: "pierce_thrust", weapon: "pierce", power: 75, accuracy: 100, stamina_cost: 22 },
  pierce_lunge: { name: "pierce_lunge", weapon: "pierce", power: 105, accuracy: 95, stamina_cost: 36 },
  // blunt
  blunt_bash: { name: "blunt_bash", weapon: "blunt", power: 45, accuracy: 100, stamina_cost: 12 },
  blunt_hammer: { name: "blunt_hammer", weapon: "blunt", power: 75, accuracy: 100, stamina_cost: 22 },
  blunt_crush: { name: "blunt_crush", weapon: "blunt", power: 110, accuracy: 90, stamina_cost: 40 },
};

export function techniqueData(id) {
  const technique = TECHNIQUES[id];
  if (!technique) throw new Error(`unknown technique ${id}`);
  return technique;
}
