import { HANDOFF_TURNS } from "./constants.mjs";

const LEVELS = {
  1: {
    level: 1,
    width: 24,
    height: 18,
    gate: { x: 12, y: 17 },
    rideCount: 6,
    workers: 28,
    turnsPerDay: 150,
    days: 1,
    guestsPerDay: 360,
    actionLimit: 18,
    softMoveCooldown: 10,
  },
  2: {
    level: 2,
    width: 40,
    height: 28,
    gate: { x: 20, y: 27 },
    rideCount: 12,
    workers: 64,
    turnsPerDay: 300,
    days: 1,
    guestsPerDay: 1100,
    actionLimit: 32,
    softMoveCooldown: 12,
  },
  3: {
    level: 3,
    width: 56,
    height: 36,
    gate: { x: 28, y: 35 },
    rideCount: 20,
    workers: 88,
    turnsPerDay: 400,
    days: 3,
    guestsPerDay: 1800,
    actionLimit: 48,
    softMoveCooldown: 14,
  },
};

export function levelConfig(level) {
  const raw = LEVELS[level] || LEVELS[1];
  return {
    ...raw,
    totalTurns: raw.turnsPerDay * raw.days,
    onboardingTurns: HANDOFF_TURNS,
    staffExponent: raw.level >= 3 ? 0.58 : raw.level === 2 ? 0.66 : 0.68,
    visibleHistoryDays: 3,
  };
}
