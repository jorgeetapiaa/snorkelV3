import { round } from "../util/math.mjs";

export function makeWeekSummary(game, weekTotals, productionResults, sales) {
  return {
    week: game.week,
    score: game.ledger.profit,
    revenue: Math.round(weekTotals.revenue),
    costs: Math.round(
      weekTotals.materialCost +
      weekTotals.samplingCost +
      weekTotals.setupCost +
      weekTotals.holdingCost +
      weekTotals.wasteCost
    ),
    bonuses: Math.round(weekTotals.varietyBonus + weekTotals.consistencyBonus),
    units_sold: weekTotals.unitsSold,
    produced: productionResults.map((item) => ({
      candle_id: item.candle_id,
      size: item.size,
      quality: item.quality,
      output_units: item.output_units,
    })),
    sales: sales.map((item) => ({
      candle_id: item.candle_id,
      sold_units: item.sold_units,
      average_quality: item.average_quality,
      recognition: round(item.recognition, 2),
    })),
  };
}

export function appendHistory(game, summary) {
  game.recentHistory.push(summary);
  if (game.recentHistory.length > 6) game.recentHistory.shift();
  game.lastTurn = summary;
}
