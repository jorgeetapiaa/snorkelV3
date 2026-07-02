// Attack lines and defensive stances form a small rock-paper-scissors triangle.
// Each stance is beaten by exactly one line and resists exactly one, so picking
// a blade action whose line beats the opponent's stance (and reading the
// opponent's line with the right parry stance) is the core matchup decision.
export const LINES = ["thrust", "cut", "feint"];
export const STANCES = ["quarte", "sixte", "octave"];

// Attacking-line multiplier against a defending stance.
// thrust beats octave, cut beats quarte, feint beats sixte.
const CHART = {
  thrust: { quarte: 0.5, sixte: 1.0, octave: 1.5 },
  cut: { quarte: 1.5, sixte: 0.5, octave: 1.0 },
  feint: { quarte: 1.0, sixte: 1.5, octave: 0.5 },
};

export function lineMultiplier(line, stance) {
  const row = CHART[line];
  if (!row) throw new Error(`unknown line ${line}`);
  const mult = row[stance];
  if (mult === undefined) throw new Error(`unknown stance ${stance}`);
  return mult;
}

// A parry stance reads a line when that stance resists the line (0.5 multiplier),
// i.e. the parry catches the blade cleanly. A correct read negates the hit and
// earns a riposte.
export function stanceReads(stance, line) {
  return lineMultiplier(line, stance) === 0.5;
}
