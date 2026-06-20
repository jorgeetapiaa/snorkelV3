// Gladiator roster. Each entry lists an armor class, a signature weapon (whose
// techniques gain a style bonus), the five base stats (vigor, power, guard,
// speed, grit), and a fixed technique kit. Troupes and opponents are drawn from
// this roster, so every fighter has a known set of options. grit feeds the
// stamina pool; speed and current stamina decide who strikes first.
export const ROSTER = {
  ironjaw: { name: "ironjaw", armor: "heavy", signature: "blunt", base: { vigor: 150, power: 120, guard: 105, speed: 45, grit: 95 }, techniques: ["blunt_bash", "blunt_hammer", "blunt_crush", "slash_cut"] },
  bulwark: { name: "bulwark", armor: "heavy", signature: "pierce", base: { vigor: 140, power: 95, guard: 130, speed: 50, grit: 100 }, techniques: ["pierce_jab", "pierce_thrust", "pierce_lunge", "blunt_bash"] },
  granitus: { name: "granitus", armor: "heavy", signature: "blunt", base: { vigor: 135, power: 110, guard: 120, speed: 40, grit: 110 }, techniques: ["blunt_bash", "blunt_hammer", "blunt_crush"] },
  oxhide: { name: "oxhide", armor: "heavy", signature: "slash", base: { vigor: 158, power: 100, guard: 110, speed: 38, grit: 90 }, techniques: ["slash_cut", "slash_rend", "slash_cleave", "blunt_hammer"] },
  bastion: { name: "bastion", armor: "heavy", signature: "pierce", base: { vigor: 130, power: 105, guard: 125, speed: 55, grit: 105 }, techniques: ["pierce_jab", "pierce_thrust", "pierce_lunge"] },
  vanguard: { name: "vanguard", armor: "medium", signature: "slash", base: { vigor: 110, power: 118, guard: 90, speed: 88, grit: 95 }, techniques: ["slash_cut", "slash_rend", "slash_cleave", "pierce_jab"] },
  centurion: { name: "centurion", armor: "medium", signature: "pierce", base: { vigor: 115, power: 112, guard: 95, speed: 82, grit: 100 }, techniques: ["pierce_jab", "pierce_thrust", "pierce_lunge", "blunt_bash"] },
  warden: { name: "warden", armor: "medium", signature: "blunt", base: { vigor: 120, power: 108, guard: 100, speed: 76, grit: 102 }, techniques: ["blunt_bash", "blunt_hammer", "blunt_crush", "slash_cut"] },
  reaver: { name: "reaver", armor: "medium", signature: "slash", base: { vigor: 105, power: 125, guard: 80, speed: 95, grit: 92 }, techniques: ["slash_cut", "slash_rend", "slash_cleave"] },
  legionary: { name: "legionary", armor: "medium", signature: "pierce", base: { vigor: 118, power: 110, guard: 98, speed: 80, grit: 98 }, techniques: ["pierce_jab", "pierce_thrust", "pierce_lunge", "slash_rend"] },
  duelist: { name: "duelist", armor: "light", signature: "pierce", base: { vigor: 88, power: 120, guard: 65, speed: 128, grit: 85 }, techniques: ["pierce_jab", "pierce_thrust", "pierce_lunge", "slash_cut"] },
  swiftblade: { name: "swiftblade", armor: "light", signature: "slash", base: { vigor: 85, power: 122, guard: 60, speed: 132, grit: 82 }, techniques: ["slash_cut", "slash_rend", "slash_cleave", "pierce_jab"] },
  skirmisher: { name: "skirmisher", armor: "light", signature: "slash", base: { vigor: 92, power: 110, guard: 70, speed: 118, grit: 88 }, techniques: ["slash_cut", "slash_rend", "blunt_bash"] },
  flurry: { name: "flurry", armor: "light", signature: "blunt", base: { vigor: 80, power: 115, guard: 58, speed: 135, grit: 80 }, techniques: ["blunt_bash", "blunt_hammer", "blunt_crush", "slash_cut"] },
  stinger: { name: "stinger", armor: "light", signature: "pierce", base: { vigor: 90, power: 118, guard: 66, speed: 124, grit: 86 }, techniques: ["pierce_jab", "pierce_thrust", "pierce_lunge"] },
  bruiser: { name: "bruiser", armor: "medium", signature: "blunt", base: { vigor: 125, power: 120, guard: 92, speed: 70, grit: 96 }, techniques: ["blunt_bash", "blunt_hammer", "blunt_crush", "pierce_thrust"] },
};

export const ROSTER_IDS = Object.keys(ROSTER);

export function gladiatorData(id) {
  const entry = ROSTER[id];
  if (!entry) throw new Error(`unknown gladiator ${id}`);
  return entry;
}
