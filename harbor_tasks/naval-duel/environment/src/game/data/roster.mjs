// Ship roster. Each entry lists a hull rate, a specialty shot family (whose
// loadouts gain a gun-deck style bonus), the five base stats (hull, gunnery,
// timbers, helm, discipline), and a fixed battery loadout. Squadrons and enemy
// ships are drawn from this roster, so every ship has a known set of options.
// discipline feeds the crew pool; helm and current crew decide which ship works
// its sails fastest and fires first.
export const ROSTER = {
  leviathan: { name: "leviathan", rate: "heavy", specialty: "round", base: { hull: 150, gunnery: 120, timbers: 105, helm: 45, discipline: 95 }, batteries: ["round_light", "round_heavy", "round_double", "bar_light"] },
  rampart: { name: "rampart", rate: "heavy", specialty: "grape", base: { hull: 140, gunnery: 95, timbers: 130, helm: 50, discipline: 100 }, batteries: ["grape_light", "grape_heavy", "grape_double", "round_light"] },
  basilisk: { name: "basilisk", rate: "heavy", specialty: "round", base: { hull: 135, gunnery: 110, timbers: 120, helm: 40, discipline: 110 }, batteries: ["round_light", "round_heavy", "round_double"] },
  goliath: { name: "goliath", rate: "heavy", specialty: "bar", base: { hull: 158, gunnery: 100, timbers: 110, helm: 38, discipline: 90 }, batteries: ["bar_light", "bar_heavy", "bar_double", "round_heavy"] },
  citadel: { name: "citadel", rate: "heavy", specialty: "grape", base: { hull: 130, gunnery: 105, timbers: 125, helm: 55, discipline: 105 }, batteries: ["grape_light", "grape_heavy", "grape_double"] },
  privateer: { name: "privateer", rate: "medium", specialty: "bar", base: { hull: 110, gunnery: 118, timbers: 90, helm: 88, discipline: 95 }, batteries: ["bar_light", "bar_heavy", "bar_double", "grape_light"] },
  corsair: { name: "corsair", rate: "medium", specialty: "grape", base: { hull: 115, gunnery: 112, timbers: 95, helm: 82, discipline: 100 }, batteries: ["grape_light", "grape_heavy", "grape_double", "round_light"] },
  marauder: { name: "marauder", rate: "medium", specialty: "round", base: { hull: 120, gunnery: 108, timbers: 100, helm: 76, discipline: 102 }, batteries: ["round_light", "round_heavy", "round_double", "bar_light"] },
  reaver: { name: "reaver", rate: "medium", specialty: "bar", base: { hull: 105, gunnery: 125, timbers: 80, helm: 95, discipline: 92 }, batteries: ["bar_light", "bar_heavy", "bar_double"] },
  raider: { name: "raider", rate: "medium", specialty: "grape", base: { hull: 118, gunnery: 110, timbers: 98, helm: 80, discipline: 98 }, batteries: ["grape_light", "grape_heavy", "grape_double", "bar_heavy"] },
  swiftsure: { name: "swiftsure", rate: "light", specialty: "grape", base: { hull: 88, gunnery: 120, timbers: 65, helm: 128, discipline: 85 }, batteries: ["grape_light", "grape_heavy", "grape_double", "bar_light"] },
  harrier: { name: "harrier", rate: "light", specialty: "bar", base: { hull: 85, gunnery: 122, timbers: 60, helm: 132, discipline: 82 }, batteries: ["bar_light", "bar_heavy", "bar_double", "grape_light"] },
  nimbus: { name: "nimbus", rate: "light", specialty: "bar", base: { hull: 92, gunnery: 110, timbers: 70, helm: 118, discipline: 88 }, batteries: ["bar_light", "bar_heavy", "grape_light"] },
  spindrift: { name: "spindrift", rate: "light", specialty: "round", base: { hull: 80, gunnery: 115, timbers: 58, helm: 135, discipline: 80 }, batteries: ["round_light", "round_heavy", "round_double", "bar_light"] },
  wasp: { name: "wasp", rate: "light", specialty: "grape", base: { hull: 90, gunnery: 118, timbers: 66, helm: 124, discipline: 86 }, batteries: ["grape_light", "grape_heavy", "grape_double"] },
  tempest: { name: "tempest", rate: "medium", specialty: "round", base: { hull: 125, gunnery: 120, timbers: 92, helm: 70, discipline: 96 }, batteries: ["round_light", "round_heavy", "round_double", "grape_heavy"] },
};

export const ROSTER_IDS = Object.keys(ROSTER);

export function shipData(id) {
  const entry = ROSTER[id];
  if (!entry) throw new Error(`unknown ship ${id}`);
  return entry;
}
