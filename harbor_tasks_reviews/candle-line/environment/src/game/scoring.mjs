export function createLedger() {
  return {
    revenue: 0,
    material_cost: 0,
    sampling_cost: 0,
    setup_cost: 0,
    holding_cost: 0,
    waste_cost: 0,
    variety_bonus: 0,
    consistency_bonus: 0,
    units_sold: 0,
    stockouts: 0,
    delayed_shipments: 0,
    completed_batches: 0,
    profit: 0,
  };
}

export function emptyWeekTotals() {
  return {
    revenue: 0,
    materialCost: 0,
    samplingCost: 0,
    setupCost: 0,
    holdingCost: 0,
    wasteCost: 0,
    varietyBonus: 0,
    consistencyBonus: 0,
    unitsSold: 0,
    stockouts: 0,
    delayedShipments: 0,
    completedBatches: 0,
  };
}

export function applyWeekToLedger(ledger, weekTotals) {
  ledger.revenue += Math.round(weekTotals.revenue);
  ledger.material_cost += Math.round(weekTotals.materialCost);
  ledger.sampling_cost += Math.round(weekTotals.samplingCost);
  ledger.setup_cost += Math.round(weekTotals.setupCost);
  ledger.holding_cost += Math.round(weekTotals.holdingCost);
  ledger.waste_cost += Math.round(weekTotals.wasteCost);
  ledger.variety_bonus += Math.round(weekTotals.varietyBonus);
  ledger.consistency_bonus += Math.round(weekTotals.consistencyBonus);
  ledger.units_sold += weekTotals.unitsSold;
  ledger.stockouts += weekTotals.stockouts;
  ledger.delayed_shipments += weekTotals.delayedShipments;
  ledger.completed_batches += weekTotals.completedBatches;
  ledger.profit =
    ledger.revenue +
    ledger.variety_bonus +
    ledger.consistency_bonus -
    ledger.material_cost -
    ledger.sampling_cost -
    ledger.setup_cost -
    ledger.holding_cost -
    ledger.waste_cost;
}
