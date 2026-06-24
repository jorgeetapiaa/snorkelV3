// Mech roster. Each entry lists a chassis class (the defensive class the
// attacker's weapon class is checked against), a specialty weapon class (whose
// weapons gain a targeting-computer bonus), the six base stats (structure, armor,
// firepower, plating, gyro, cooling), and a fixed weapon loadout. Lances and
// enemy mechs are drawn from this roster, so every mech has a known set of
// options. cooling feeds the heat capacity; gyro and current heat decide which
// mech is quicker on the trigger. Heavy chassis hit hard and soak damage but run
// hot and slow; light chassis are fast and cool but fragile.
export const ROSTER = {
  atlas: { name: "atlas", class: "heavy", specialty: "ballistic", base: { structure: 158, armor: 128, firepower: 100, plating: 120, gyro: 40, cooling: 85 }, weapons: ["ballistic_light", "ballistic_heavy", "ballistic_siege", "missile_light"] },
  fortress: { name: "fortress", class: "heavy", specialty: "missile", base: { structure: 150, armor: 130, firepower: 95, plating: 128, gyro: 38, cooling: 88 }, weapons: ["missile_light", "missile_heavy", "missile_barrage", "ballistic_light"] },
  cyclops: { name: "cyclops", class: "heavy", specialty: "energy", base: { structure: 148, armor: 120, firepower: 110, plating: 115, gyro: 45, cooling: 80 }, weapons: ["energy_light", "energy_heavy", "energy_lance"] },
  colossus: { name: "colossus", class: "heavy", specialty: "ballistic", base: { structure: 160, armor: 125, firepower: 105, plating: 118, gyro: 38, cooling: 82 }, weapons: ["ballistic_light", "ballistic_heavy", "ballistic_siege"] },
  warhammer: { name: "warhammer", class: "heavy", specialty: "energy", base: { structure: 145, armor: 118, firepower: 112, plating: 122, gyro: 48, cooling: 84 }, weapons: ["energy_light", "energy_heavy", "energy_lance", "ballistic_light"] },

  centurion: { name: "centurion", class: "medium", specialty: "ballistic", base: { structure: 122, armor: 98, firepower: 108, plating: 100, gyro: 76, cooling: 98 }, weapons: ["ballistic_light", "ballistic_heavy", "ballistic_siege", "energy_light"] },
  hunchback: { name: "hunchback", class: "medium", specialty: "ballistic", base: { structure: 120, armor: 95, firepower: 118, plating: 92, gyro: 72, cooling: 96 }, weapons: ["ballistic_light", "ballistic_heavy", "missile_light"] },
  trebuchet: { name: "trebuchet", class: "medium", specialty: "missile", base: { structure: 118, armor: 92, firepower: 110, plating: 98, gyro: 80, cooling: 102 }, weapons: ["missile_light", "missile_heavy", "missile_barrage"] },
  dervish: { name: "dervish", class: "medium", specialty: "missile", base: { structure: 115, armor: 90, firepower: 112, plating: 95, gyro: 82, cooling: 100 }, weapons: ["missile_light", "missile_heavy", "energy_light"] },
  wolverine: { name: "wolverine", class: "medium", specialty: "energy", base: { structure: 125, armor: 100, firepower: 115, plating: 96, gyro: 70, cooling: 96 }, weapons: ["energy_light", "energy_heavy", "energy_lance", "ballistic_light"] },

  jenner: { name: "jenner", class: "light", specialty: "energy", base: { structure: 88, armor: 68, firepower: 120, plating: 65, gyro: 128, cooling: 108 }, weapons: ["energy_light", "energy_heavy", "energy_lance"] },
  firefly: { name: "firefly", class: "light", specialty: "energy", base: { structure: 85, armor: 64, firepower: 122, plating: 60, gyro: 132, cooling: 110 }, weapons: ["energy_light", "energy_heavy", "missile_light"] },
  spider: { name: "spider", class: "light", specialty: "missile", base: { structure: 90, armor: 66, firepower: 110, plating: 70, gyro: 124, cooling: 106 }, weapons: ["missile_light", "missile_heavy", "missile_barrage"] },
  locust: { name: "locust", class: "light", specialty: "ballistic", base: { structure: 80, armor: 60, firepower: 118, plating: 58, gyro: 135, cooling: 104 }, weapons: ["ballistic_light", "ballistic_heavy", "missile_light"] },
  raven: { name: "raven", class: "light", specialty: "missile", base: { structure: 92, armor: 70, firepower: 108, plating: 66, gyro: 120, cooling: 108 }, weapons: ["missile_light", "missile_heavy", "energy_light"] },
};

export const ROSTER_IDS = Object.keys(ROSTER);

export function mechData(id) {
  const entry = ROSTER[id];
  if (!entry) throw new Error(`unknown mech ${id}`);
  return entry;
}
