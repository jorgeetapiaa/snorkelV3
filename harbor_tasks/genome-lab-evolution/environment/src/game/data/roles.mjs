// Role catalogue. Nutrients gathered between generations are spent to grow the
// culture, and each role plays a different part. Collectors drive the research-
// point economy but are fragile and do not fight. Defenders are the fighting body
// of the culture, both its damage and the front line that absorbs casualties.
// Curators are expensive but spawn defenders back into the line mid-trial, buff
// the culture's offense, and hold genetic diversity that staves off inbreeding
// depression once a lineage is committed. A culture that neglects any role falters.
export const ROLES = {
  collector: { nutrient_cost: 1, toughness: 8, value: 2 },
  defender: { nutrient_cost: 1, toughness: 14, value: 3 },
  curator: { nutrient_cost: 3, toughness: 26, value: 8 },
};

export const ROLE_IDS = Object.keys(ROLES);

export const DEFENDER_ATTACK = 5;

export const CURATOR_OFFENSE_PER = 0.05;
export const CURATOR_OFFENSE_CAP = 0.4;
export const CURATOR_REGEN_PER = 0.5;

export function roleData(id) {
  const entry = ROLES[id];
  if (!entry) throw new Error(`unknown role ${id}`);
  return entry;
}

export function cultureValue(roles) {
  return (
    roles.collectors * ROLES.collector.value +
    roles.defenders * ROLES.defender.value +
    roles.curators * ROLES.curator.value
  );
}
