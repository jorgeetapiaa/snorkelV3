import { makeId } from "../util/ids.mjs";

export function advanceCuring(game, monthTotals) {
  const remaining = [];
  for (const batch of game.curingBatches) {
    batch.readyIn -= 1;
    if (batch.readyIn > 0) {
      remaining.push(batch);
      continue;
    }
    game.finishedInventory.push({
      stockId: makeId("stock", game.nextStockId++),
      candleId: batch.candleId,
      candleName: batch.candleName,
      family: batch.family,
      units: batch.outputUnits,
      quality: batch.quality,
      createdWeek: game.week,
    });
    monthTotals.completedBatches += 1;
  }
  game.curingBatches = remaining;
}
