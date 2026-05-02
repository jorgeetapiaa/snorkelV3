import { clamp, round } from "../util/math.mjs";
import { targetDemand } from "./demand.mjs";

function qualityRevenueFactor(quality, recognition) {
  return clamp(0.52 + quality / 100 * 0.78 + recognition / 100 * 0.18, 0.45, 1.45);
}

export function applySales(game, monthTotals) {
  const sales = [];
  const candlesSold = [];
  for (const target of game.catalog) {
    const lineupState = game.lineup[target.candleId];
    const demand = targetDemand(target, lineupState, game.week, game.rules.horizon);
    const readyLots = game.finishedInventory
      .filter((lot) => lot.candleId === target.candleId && lot.units > 0)
      .sort((left, right) => right.quality - left.quality);
    let remainingDemand = demand;
    let soldUnits = 0;
    let revenue = 0;
    let weightedQuality = 0;
    for (const lot of readyLots) {
      if (remainingDemand <= 0) break;
      const units = Math.min(remainingDemand, lot.units);
      lot.units -= units;
      remainingDemand -= units;
      soldUnits += units;
      weightedQuality += units * lot.quality;
      revenue += units * target.pricePerUnit * qualityRevenueFactor(lot.quality, lineupState.recognition);
    }
    const averageQuality = soldUnits > 0 ? weightedQuality / soldUnits : 0;
    if (soldUnits > 0) candlesSold.push(target.candleId);
    lineupState.lastDemand = demand;
    lineupState.lastSold = soldUnits;
    lineupState.lastAverageQuality = round(averageQuality, 2);
    if (soldUnits > 0) {
      const qualityBoost = averageQuality >= 84 ? 3.6 : averageQuality >= 76 ? 2.1 : averageQuality >= 68 ? 0.7 : -3.2;
      const fillRateBoost = soldUnits >= demand * 0.82 ? 1.6 : soldUnits >= demand * 0.45 ? 0.4 : -2.6;
      lineupState.recognition = clamp(lineupState.recognition + qualityBoost + fillRateBoost, 20, 100);
      lineupState.absenceStreak = 0;
      lineupState.lastProducedWeek = game.week;
    } else {
      lineupState.absenceStreak += 1;
      lineupState.recognition = clamp(lineupState.recognition - (target.signature ? 3.2 : 1.9), 20, 100);
      monthTotals.stockouts += 1;
    }
    monthTotals.revenue += Math.round(revenue);
    monthTotals.unitsSold += soldUnits;
    sales.push({
      candle_id: target.candleId,
      demand,
      sold_units: soldUnits,
      revenue: Math.round(revenue),
      average_quality: round(averageQuality, 2),
      recognition: round(lineupState.recognition, 2),
    });
  }

  const distinctCount = candlesSold.length;
  if (distinctCount >= 3) monthTotals.varietyBonus += 1800 + distinctCount * 220;
  return sales;
}
