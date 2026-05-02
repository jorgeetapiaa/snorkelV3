import { familySwitchCost } from "./contamination.mjs";
import { evaluateRecipe } from "./quality.mjs";
import { clamp } from "../util/math.mjs";
import { makeId } from "../util/ids.mjs";

const BATCH_SPECS = {
  small: { outputUnits: 42, waxNeed: 20, prepHours: 8 },
  medium: { outputUnits: 66, waxNeed: 30, prepHours: 11 },
  large: { outputUnits: 96, waxNeed: 44, prepHours: 16 },
};

export function batchSpecs(size) {
  return BATCH_SPECS[size];
}

function useInventoryLot(lot, quantity) {
  lot.quantity -= quantity;
}

function removeEmptyLots(inventory) {
  return inventory.filter((lot) => lot.quantity > 0);
}

export function startProductions(game, payload, monthTotals) {
  const results = [];
  let prepUsed = 0;
  let activeFamily = game.lineState.currentFamily;
  for (const order of payload.productions || []) {
    const target = game.catalog.find((item) => item.candleId === order.candle_id);
    const spec = batchSpecs(order.size);
    const waxLot = game.inventory.find((lot) => lot.inventoryLotId === order.wax_lot_id);
    const scentLots = order.fragrance.map((entry) => ({
      lot: game.inventory.find((lot) => lot.inventoryLotId === entry.lot_id),
      units: entry.units,
    }));
    const switchPenalty = familySwitchCost(activeFamily, target.family);
    const prepHours = spec.prepHours + switchPenalty + scentLots.length;
    if (prepUsed + prepHours > game.rules.maxPrepHours) {
      throw new Error("production prep exceeds available hours");
    }
    prepUsed += prepHours;
    useInventoryLot(waxLot, spec.waxNeed);
    for (const entry of scentLots) useInventoryLot(entry.lot, entry.units);
    const evalResult = evaluateRecipe({ target, waxLot, scentLots, switchPenalty });
    const outputUnits = Math.round(spec.outputUnits * clamp(0.84 + evalResult.quality / 140, 0.8, 1.04));
    game.curingBatches.push({
      batchId: makeId("batch", game.nextBatchId++),
      candleId: target.candleId,
      candleName: target.name,
      family: target.family,
      readyIn: (waxLot.waxType === "coconut" ? 1 : 2) + (order.size === "large" ? 1 : 0),
      outputUnits,
      quality: evalResult.quality,
    });
    activeFamily = target.family;
    monthTotals.setupCost += prepHours * game.rules.prepHourCost;
    monthTotals.materialCost += waxLot.costBasis * spec.waxNeed;
    for (const entry of scentLots) monthTotals.materialCost += entry.lot.costBasis * entry.units;
    results.push({
      candle_id: target.candleId,
      size: order.size,
      quality: evalResult.quality,
      output_units: outputUnits,
      ready_in: (waxLot.waxType === "coconut" ? 1 : 2) + (order.size === "large" ? 1 : 0),
    });
  }
  game.inventory = removeEmptyLots(game.inventory);
  game.lineState.currentFamily = activeFamily;
  game.lineState.lastPrepUsed = prepUsed;
  return results;
}
