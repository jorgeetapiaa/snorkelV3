// Chemistry catalogue. Every player carries a conference and a position group.
// A chemistry bonus activates when enough distinct starters share the tag, and
// the highest reached breakpoint applies flat rating bonuses to every starter
// holding that tag.
export const CONFERENCES = ["metro", "coastal", "frontier", "legacy", "global"];
export const POSITIONS = ["anchor", "scorer", "facilitator", "wing", "rim"];

export const CHEMISTRY = {
  metro: { kind: "conference", breakpoints: { 2: { hp: 150 }, 4: { hp: 400 } } },
  coastal: { kind: "conference", breakpoints: { 2: { attack: 12 }, 4: { attack: 34 } } },
  frontier: { kind: "conference", breakpoints: { 2: { speed: 10 }, 4: { speed: 26 } } },
  legacy: { kind: "conference", breakpoints: { 2: { armor: 16 }, 4: { armor: 38 } } },
  global: { kind: "conference", breakpoints: { 2: { attack: 8, speed: 6 }, 4: { attack: 22, speed: 16 } } },
  anchor: { kind: "position", breakpoints: { 2: { armor: 20 }, 3: { armor: 36 }, 5: { armor: 72, hp: 280 } } },
  scorer: { kind: "position", breakpoints: { 2: { attack: 16 }, 4: { attack: 44 } } },
  facilitator: { kind: "position", breakpoints: { 2: { speed: 12 }, 4: { speed: 30 } } },
  wing: { kind: "position", breakpoints: { 2: { attack: 10, speed: 8 }, 4: { attack: 26, speed: 20 } } },
  rim: { kind: "position", breakpoints: { 2: { hp: 200 }, 4: { hp: 520 } } },
};

export function chemistryData(id) {
  const entry = CHEMISTRY[id];
  if (!entry) throw new Error(`unknown chemistry tag ${id}`);
  return entry;
}

export function activeBonus(tagId, count) {
  const tag = chemistryData(tagId);
  let best = null;
  let bestThreshold = 0;
  for (const [threshold, bonus] of Object.entries(tag.breakpoints)) {
    const t = Number(threshold);
    if (count >= t && t > bestThreshold) {
      bestThreshold = t;
      best = bonus;
    }
  }
  return best ? { threshold: bestThreshold, bonus: best } : null;
}

// Offense beats tempo, tempo beats defense, defense beats offense.
export const STYLE_BEATS = {
  offense: "tempo",
  tempo: "defense",
  defense: "offense",
};

export function styleMultiplier(attackerStyle, opponentDominantStyle) {
  if (STYLE_BEATS[attackerStyle] === opponentDominantStyle) return 1.28;
  if (STYLE_BEATS[opponentDominantStyle] === attackerStyle) return 0.82;
  return 1.0;
}
