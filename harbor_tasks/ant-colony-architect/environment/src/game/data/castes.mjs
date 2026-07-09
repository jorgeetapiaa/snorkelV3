// Brood catalogue. Food gathered between raids is spent to raise brood, and each
// caste plays a different role. Foragers drive the economy, gathering the food the
// colony grows on and the forage it digs with, but they are fragile and do not
// fight. Soldiers are the fighting body of the colony, both its damage and the
// front line that absorbs casualties. Majors are expensive but shield the queen,
// spawn fresh soldiers back into the line mid-battle, and buff the colony's
// offense. A colony that neglects any caste falters: too few soldiers and the line
// breaks onto the queen, too few foragers and it starves, too few majors and it
// cannot sustain its numbers.
export const CASTES = {
  forager: { food_cost: 1, toughness: 8, value: 2 },
  soldier: { food_cost: 1, toughness: 14, value: 3 },
  major: { food_cost: 3, toughness: 26, value: 8 },
};

export const CASTE_IDS = Object.keys(CASTES);

// Base attack contributed by each soldier before chemical and major buffs.
export const SOLDIER_ATTACK = 5;

// Each major adds this much to the colony's offense multiplier, up to the cap, and
// spawns this many soldiers back into the line at the end of each combat round.
export const MAJOR_OFFENSE_PER = 0.05;
export const MAJOR_OFFENSE_CAP = 0.4;
export const MAJOR_REGEN_PER = 0.5;

export function casteData(id) {
  const entry = CASTES[id];
  if (!entry) throw new Error(`unknown caste ${id}`);
  return entry;
}

export function colonyValue(castes) {
  return (
    castes.foragers * CASTES.forager.value +
    castes.soldiers * CASTES.soldier.value +
    castes.majors * CASTES.major.value
  );
}
