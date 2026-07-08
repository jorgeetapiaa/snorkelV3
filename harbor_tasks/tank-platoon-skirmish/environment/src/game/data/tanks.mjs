// Player tank templates. A platoon is assembled from these classes. Each tank has
// a hull armor value (its exposed profile in the open) and a thicker turret armor
// value (all the enemy can hit while the tank is hull-down), a gun penetration and
// separate armor-piercing and high-explosive damage, an accuracy, optics that
// improve spotting, a gun cooldown in turns between shots, and a limited load of
// AP, HE, and smoke rounds. The medium is an all-rounder, the heavy has the armor
// and the penetration to trade with anything but reloads slowly, and the scout is
// fast and sharp-eyed with a weak gun that cannot punch through heavy frontal
// plate.
export const TANK_CLASSES = {
  medium: {
    class: "medium",
    hp: 120,
    hull_armor: 70,
    turret_armor: 145,
    gun_pen: 135,
    ap_damage: 55,
    he_damage: 42,
    accuracy: 0.78,
    optics: 0.15,
    gun_cooldown: 1,
    ammo: { ap: 16, he: 8, smoke: 4 },
  },
  heavy: {
    class: "heavy",
    hp: 170,
    hull_armor: 110,
    turret_armor: 230,
    gun_pen: 200,
    ap_damage: 80,
    he_damage: 45,
    accuracy: 0.72,
    optics: 0.1,
    gun_cooldown: 2,
    ammo: { ap: 14, he: 6, smoke: 3 },
  },
  scout: {
    class: "scout",
    hp: 80,
    hull_armor: 40,
    turret_armor: 85,
    gun_pen: 100,
    ap_damage: 38,
    he_damage: 35,
    accuracy: 0.8,
    optics: 0.35,
    gun_cooldown: 1,
    ammo: { ap: 18, he: 10, smoke: 5 },
  },
};

export function tankTemplate(cls) {
  const entry = TANK_CLASSES[cls];
  if (!entry) throw new Error(`unknown tank class ${cls}`);
  return entry;
}
