// Trait catalogue. Every unit carries exactly two traits: one origin and one
// class. A trait is "active" for a side when the number of distinct fielded
// unit ids that hold the trait reaches one of its breakpoints. The highest
// reached breakpoint applies, and its stat bonuses are added to every fielded
// unit that holds the trait (not the whole board). Bonuses are flat additions to
// the named effective stats (hp, attack, armor, speed) applied after star
// scaling. Synergies are the core board-building lever: stacking a trait to its
// breakpoints is what turns a pile of units into a squad.
export const ORIGINS = ["vanguard", "emberkin", "frostborn", "hallowed", "stormcaller"];
export const CLASSES = ["guardian", "brawler", "ranger", "mystic", "assassin"];

export const TRAITS = {
  // Origins
  vanguard: { kind: "origin", breakpoints: { 2: { hp: 160 }, 4: { hp: 420 } } },
  emberkin: { kind: "origin", breakpoints: { 2: { attack: 14 }, 4: { attack: 36 } } },
  frostborn: { kind: "origin", breakpoints: { 2: { armor: 18 }, 4: { armor: 42 } } },
  hallowed: { kind: "origin", breakpoints: { 2: { hp: 140, attack: 8 }, 4: { hp: 340, attack: 22 } } },
  stormcaller: { kind: "origin", breakpoints: { 2: { attack: 10, speed: 8 }, 4: { attack: 28, speed: 20 } } },
  // Classes
  guardian: { kind: "class", breakpoints: { 2: { armor: 22 }, 3: { armor: 40 }, 6: { armor: 80, hp: 300 } } },
  brawler: { kind: "class", breakpoints: { 2: { hp: 220 }, 4: { hp: 560 } } },
  ranger: { kind: "class", breakpoints: { 2: { attack: 18 }, 4: { attack: 48 } } },
  mystic: { kind: "class", breakpoints: { 2: { armor: 14, attack: 10 }, 4: { armor: 34, attack: 26 } } },
  assassin: { kind: "class", breakpoints: { 2: { attack: 22 }, 4: { attack: 58 } } },
};

export function traitData(id) {
  const trait = TRAITS[id];
  if (!trait) throw new Error(`unknown trait ${id}`);
  return trait;
}

// Highest reached breakpoint bonus for a trait given a fielded count, or null.
export function activeBonus(traitId, count) {
  const trait = traitData(traitId);
  let best = null;
  let bestThreshold = 0;
  for (const [threshold, bonus] of Object.entries(trait.breakpoints)) {
    const t = Number(threshold);
    if (count >= t && t > bestThreshold) {
      bestThreshold = t;
      best = bonus;
    }
  }
  return best ? { threshold: bestThreshold, bonus: best } : null;
}
