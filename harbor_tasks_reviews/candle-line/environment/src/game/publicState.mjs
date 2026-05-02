import { round } from "../util/math.mjs";

function publicCatalog(game) {
  return game.catalog.map((target) => ({
    candle_id: target.candleId,
    name: target.name,
    family: target.family,
    target_profile: target.targetProfile,
    price_per_unit: target.pricePerUnit,
    base_demand: target.baseDemand,
    swing: target.swing,
    peak_week: target.peakWeek,
    fragrance_need: target.fragranceNeed,
    preferred_wax: target.preferredWax,
    signature: target.signature,
    recognition: round(game.lineup[target.candleId].recognition, 2),
  }));
}

function publicMarketOffers(game) {
  return game.marketOffers.map((offer) => ({
    lot_id: offer.lotId,
    display_name: offer.displayName,
    kind: offer.kind,
    wax_type: offer.waxType || null,
    family: offer.family,
    role: offer.role,
    supplier: offer.supplier,
    reliability: offer.reliability,
    quantity: offer.quantity,
    cost_per_unit: offer.costPerUnit,
    arrival_weeks: offer.arrivalWeeks,
    sample_cost: offer.sampleCost,
    uncertainty: offer.uncertainty,
    contamination_index: offer.contaminationIndex,
    observed_profile: offer.observedProfile,
  }));
}

function publicInventory(game) {
  return game.inventory.map((lot) => ({
    inventory_lot_id: lot.inventoryLotId,
    source_lot_id: lot.sourceLotId,
    display_name: lot.displayName,
    kind: lot.kind,
    wax_type: lot.waxType || null,
    family: lot.family,
    role: lot.role,
    supplier: lot.supplier,
    reliability: lot.reliability,
    quantity: lot.quantity,
    uncertainty: lot.uncertainty,
    contamination_index: lot.contaminationIndex,
    observed_profile: lot.observedProfile,
    age_weeks: lot.ageWeeks,
    cost_basis: lot.costBasis,
  }));
}

export function publicState(game, serverInfo = {}) {
  return {
    status: game.status,
    end_reason: game.endReason,
    turn: game.turn,
    week: game.week,
    max_turns: game.rules.horizon,
    score: game.ledger.profit,
    catalog: publicCatalog(game),
    market_offers: publicMarketOffers(game),
    inventory: publicInventory(game),
    incoming_shipments: game.incomingShipments.map((shipment) => ({
      shipment_id: shipment.shipmentId,
      source_lot_id: shipment.sourceLotId,
      display_name: shipment.displayName,
      kind: shipment.kind,
      wax_type: shipment.waxType || null,
      family: shipment.family,
      role: shipment.role,
      supplier: shipment.supplier,
      reliability: shipment.reliability,
      quantity: shipment.quantity,
      arrival_weeks: shipment.arrivalWeeks,
      uncertainty: shipment.uncertainty,
      contamination_index: shipment.contaminationIndex,
      observed_profile: shipment.observedProfile,
    })),
    curing_batches: game.curingBatches.map((batch) => ({
      batch_id: batch.batchId,
      candle_id: batch.candleId,
      candle_name: batch.candleName,
      family: batch.family,
      output_units: batch.outputUnits,
      ready_in: batch.readyIn,
      quality_hint: round(batch.quality, 2),
    })),
    finished_inventory: game.finishedInventory.map((lot) => ({
      stock_id: lot.stockId,
      candle_id: lot.candleId,
      candle_name: lot.candleName,
      family: lot.family,
      units: lot.units,
      quality: lot.quality,
      created_week: lot.createdWeek,
    })),
    line_state: {
      current_family: game.lineState.currentFamily,
      last_prep_used: game.lineState.lastPrepUsed,
      max_prep_hours: game.rules.maxPrepHours,
    },
    recent_history: game.recentHistory,
    last_turn: game.lastTurn,
    ledger: game.ledger,
    rules: {
      horizon: game.rules.horizon,
      max_prep_hours: game.rules.maxPrepHours,
      sample_limit: game.rules.maxSamplers,
      production_limit: game.rules.maxProductions,
      purchase_limit: game.rules.maxPurchases,
    },
    action_schema: game.actionSchema,
    server_info: serverInfo,
  };
}
