// Duelist roster. Each entry lists a school (the signature stance whose forms
// gain a style bonus), the five base stats (vitality, might, guard, speed,
// spirit), and a fixed kit of forms. Your dojo and the gauntlet of challengers
// are both drawn from this roster, so every duelist has a known set of options.
// spirit feeds the ki pool; speed and current ki decide who strikes first.
export const ROSTER = {
  boulder: { name: "boulder", school: "low", base: { vitality: 152, might: 116, guard: 122, speed: 42, spirit: 96 }, forms: ["low_sweep", "low_gash", "low_reave", "mid_thrust"] },
  ironpine: { name: "ironpine", school: "high", base: { vitality: 146, might: 112, guard: 118, speed: 46, spirit: 100 }, forms: ["high_slice", "high_arc", "high_fall", "low_sweep"] },
  stonewall: { name: "stonewall", school: "mid", base: { vitality: 150, might: 104, guard: 128, speed: 40, spirit: 104 }, forms: ["mid_thrust", "mid_drive", "mid_pierce", "high_slice"] },
  oakguard: { name: "oakguard", school: "low", base: { vitality: 158, might: 100, guard: 116, speed: 38, spirit: 92 }, forms: ["low_sweep", "low_gash", "low_reave", "high_arc"] },
  bastion: { name: "bastion", school: "high", base: { vitality: 140, might: 108, guard: 126, speed: 52, spirit: 106 }, forms: ["high_slice", "high_arc", "high_fall", "mid_drive"] },
  riverwind: { name: "riverwind", school: "mid", base: { vitality: 112, might: 120, guard: 92, speed: 86, spirit: 96 }, forms: ["mid_thrust", "mid_drive", "mid_pierce", "low_gash"] },
  crane: { name: "crane", school: "high", base: { vitality: 116, might: 114, guard: 96, speed: 82, spirit: 100 }, forms: ["high_slice", "high_arc", "high_fall", "mid_thrust"] },
  willow: { name: "willow", school: "low", base: { vitality: 120, might: 110, guard: 100, speed: 78, spirit: 102 }, forms: ["low_sweep", "low_gash", "low_reave", "high_slice"] },
  reedcut: { name: "reedcut", school: "mid", base: { vitality: 106, might: 126, guard: 82, speed: 94, spirit: 92 }, forms: ["mid_thrust", "mid_drive", "mid_pierce", "high_arc"] },
  swallow: { name: "swallow", school: "high", base: { vitality: 118, might: 112, guard: 98, speed: 80, spirit: 98 }, forms: ["high_slice", "high_arc", "high_fall", "low_reave"] },
  falcon: { name: "falcon", school: "mid", base: { vitality: 90, might: 122, guard: 66, speed: 128, spirit: 86 }, forms: ["mid_thrust", "mid_drive", "mid_pierce", "high_slice"] },
  swift: { name: "swift", school: "low", base: { vitality: 86, might: 124, guard: 62, speed: 132, spirit: 84 }, forms: ["low_sweep", "low_gash", "low_reave", "mid_thrust"] },
  dart: { name: "dart", school: "high", base: { vitality: 92, might: 118, guard: 70, speed: 120, spirit: 88 }, forms: ["high_slice", "high_arc", "high_fall", "mid_drive"] },
  hornet: { name: "hornet", school: "low", base: { vitality: 82, might: 116, guard: 60, speed: 136, spirit: 82 }, forms: ["low_sweep", "low_gash", "low_reave", "high_slice"] },
  viper: { name: "viper", school: "mid", base: { vitality: 94, might: 120, guard: 68, speed: 124, spirit: 90 }, forms: ["mid_thrust", "mid_drive", "mid_pierce", "low_sweep"] },
  tanuki: { name: "tanuki", school: "high", base: { vitality: 126, might: 118, guard: 94, speed: 72, spirit: 98 }, forms: ["high_slice", "high_arc", "high_fall", "low_gash", "mid_thrust"] },
};

export const ROSTER_IDS = Object.keys(ROSTER);

export function duelistData(id) {
  const entry = ROSTER[id];
  if (!entry) throw new Error(`unknown duelist ${id}`);
  return entry;
}
