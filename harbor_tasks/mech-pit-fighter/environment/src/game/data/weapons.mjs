// Weapon catalogue. Each weapon has a class, base damage, accuracy (percent), and
// the heat it adds to the mech when fired. Heavier weapons hit harder but spike
// heat; light weapons let a mech keep firing while it cools. Energy weapons run
// the hottest and missiles the coolest for the same damage band. A weapon can
// always be fired (unless the mech is shut down), but firing past the heat cap
// forces a shutdown next turn (see combat.mjs).
export const WEAPONS = {
  // ballistic
  ballistic_light: { name: "ballistic_light", class: "ballistic", damage: 46, accuracy: 100, heat: 14 },
  ballistic_heavy: { name: "ballistic_heavy", class: "ballistic", damage: 78, accuracy: 100, heat: 30 },
  ballistic_siege: { name: "ballistic_siege", class: "ballistic", damage: 112, accuracy: 90, heat: 44 },
  // energy
  energy_light: { name: "energy_light", class: "energy", damage: 46, accuracy: 100, heat: 18 },
  energy_heavy: { name: "energy_heavy", class: "energy", damage: 76, accuracy: 100, heat: 34 },
  energy_lance: { name: "energy_lance", class: "energy", damage: 110, accuracy: 90, heat: 50 },
  // missile
  missile_light: { name: "missile_light", class: "missile", damage: 46, accuracy: 100, heat: 12 },
  missile_heavy: { name: "missile_heavy", class: "missile", damage: 76, accuracy: 95, heat: 24 },
  missile_barrage: { name: "missile_barrage", class: "missile", damage: 110, accuracy: 90, heat: 38 },
};

export function weaponData(id) {
  const weapon = WEAPONS[id];
  if (!weapon) throw new Error(`unknown weapon ${id}`);
  return weapon;
}
