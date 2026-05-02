import { clamp } from "../util/math.mjs";

export function createLineupState(catalog) {
  return Object.fromEntries(
    catalog.map((target) => [
      target.candleId,
      {
        recognition: target.signature ? 58 : 46,
        absenceStreak: 0,
        lastAverageQuality: 0,
        lastDemand: 0,
        lastSold: 0,
        lastProducedWeek: 0,
      },
    ]),
  );
}

export function applyConsistencyBonus(game, monthTotals) {
  for (const target of game.catalog) {
    const lineupState = game.lineup[target.candleId];
    if (lineupState.lastSold <= 0) continue;
    const quality = lineupState.lastAverageQuality;
    if (quality >= 80 && lineupState.recognition >= 68) {
      monthTotals.consistencyBonus += Math.round(420 * target.consistencyWeight);
      lineupState.recognition = clamp(lineupState.recognition + 0.5, 20, 100);
    }
  }
}
