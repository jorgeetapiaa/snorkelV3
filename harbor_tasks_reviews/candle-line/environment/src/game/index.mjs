import { createRng } from "../util/rng.mjs";
import { createLevelConfig } from "./levels.mjs";
import { actionSchema } from "./schema.mjs";
import { publicState } from "./publicState.mjs";
import { applyWeekToLedger, createLedger, emptyWeekTotals } from "./scoring.mjs";
import { appendHistory, makeWeekSummary } from "./summary.mjs";
import { validateActionPayload } from "./validate.mjs";
import { createCandleCatalog } from "../demand/catalog.mjs";
import { createLineupState, applyConsistencyBonus } from "../production/lineup.mjs";
import { createMarketOffers } from "../market/catalog.mjs";
import { createSeedInventory } from "../market/seedStock.mjs";
import { advanceIncomingShipments } from "../market/arrivals.mjs";
import { advanceCuring } from "../production/curing.mjs";
import { applySales } from "../demand/sales.mjs";
import { observeProfile } from "../scents/observe.mjs";
import { makeId } from "../util/ids.mjs";
import { startProductions } from "../production/batching.mjs";

function purchaseLots(game, payload) {
  const results = [];
  for (const request of payload.purchases || []) {
    const offer = game.marketOffers.find((item) => item.lotId === request.lot_id);
    offer.quantity -= request.units;
    const shipment = {
      shipmentId: makeId("ship", game.nextShipmentId++),
      sourceLotId: offer.lotId,
      displayName: offer.displayName,
      kind: offer.kind,
      waxType: offer.waxType || null,
      family: offer.family,
      role: offer.role,
      supplier: offer.supplier,
      reliability: offer.reliability,
      quantity: request.units,
      arrivalWeeks: offer.arrivalWeeks,
      observedProfile: offer.observedProfile,
      trueProfile: offer.trueProfile,
      uncertainty: offer.uncertainty,
      storageRisk: offer.storageRisk,
      contaminationIndex: offer.contaminationIndex,
      costBasis: offer.costPerUnit,
    };
    game.incomingShipments.push(shipment);
    results.push({
      lot_id: offer.lotId,
      units: request.units,
      arrival_weeks: shipment.arrivalWeeks,
    });
  }
  game.marketOffers = game.marketOffers.filter((offer) => offer.quantity > 0);
  return results;
}

function applySampling(game, payload, weekTotals) {
  const sampled = [];
  for (const lotId of payload.samplers || []) {
    const offer = game.marketOffers.find((item) => item.lotId === lotId);
    const observed = observeProfile(offer.trueProfile, offer.uncertainty, game.rng);
    offer.observedProfile = observed.profile;
    offer.uncertainty = observed.uncertainty;
    weekTotals.samplingCost += Math.max(game.rules.sampleCostFloor, offer.sampleCost);
    sampled.push({
      lot_id: offer.lotId,
      uncertainty: offer.uncertainty,
    });
  }
  return sampled;
}

function applyHoldingCosts(game, weekTotals) {
  for (const lot of game.inventory) {
    lot.ageWeeks += 1;
    weekTotals.holdingCost += Math.round(lot.quantity * game.rules.holdingCostPerUnit * (lot.kind === "wax" ? 0.8 : 1));
  }
  for (const lot of game.finishedInventory) {
    weekTotals.holdingCost += Math.round(lot.units * game.rules.holdingCostPerUnit * 0.7);
  }
  game.finishedInventory = game.finishedInventory.filter((lot) => lot.units > 0);
}

export class CandleLineGame {
  constructor({ level = 1, onTrace = null } = {}) {
    this.level = level;
    this.onTrace = onTrace || (() => {});
    this.rules = createLevelConfig(level);
    this.actionSchema = actionSchema();
    this.catalog = createCandleCatalog();
    this.reset();
  }

  reset() {
    this.seed = null;
    this.turn = 0;
    this.week = 1;
    this.status = "idle";
    this.endReason = null;
    this.rng = null;
    this.ledger = createLedger();
    this.recentHistory = [];
    this.lastTurn = null;
    this.marketOffers = [];
    this.inventory = [];
    this.incomingShipments = [];
    this.curingBatches = [];
    this.finishedInventory = [];
    this.lineup = createLineupState(this.catalog);
    this.lineState = { currentFamily: "neutral", lastPrepUsed: 0 };
    this.nextLotId = 1;
    this.nextShipmentId = 1;
    this.nextInventoryId = 1;
    this.nextBatchId = 1;
    this.nextStockId = 1;
  }

  get counters() {
    return this;
  }

  newGame(seed, serverInfo = {}) {
    this.reset();
    this.seed = Number(seed);
    this.rng = createRng(this.seed);
    this.status = "running";
    this.inventory = createSeedInventory(this.rng, this.counters);
    this.inventory.forEach((lot) => {
      lot.costBasis = lot.costBasis || 0;
    });
    this.marketOffers = createMarketOffers(this.rng, this.counters);
    this.onTrace({
      category: "new_game",
      seed: this.seed,
      market_offers: this.marketOffers.length,
      inventory_lots: this.inventory.length,
    });
    return this.getPublicState(serverInfo);
  }

  getPublicState(serverInfo = {}) {
    return publicState(this, serverInfo);
  }

  act(payload, serverInfo = {}) {
    if (this.status !== "running") throw new Error("game is not running");
    validateActionPayload(payload, this);

    const weekTotals = emptyWeekTotals();
    const sampleResults = applySampling(this, payload, weekTotals);
    const purchaseResults = purchaseLots(this, payload);
    const productionResults = startProductions(this, payload, weekTotals);
    advanceIncomingShipments(this, weekTotals);
    advanceCuring(this, weekTotals);
    const sales = applySales(this, weekTotals);
    applyConsistencyBonus(this, weekTotals);
    applyHoldingCosts(this, weekTotals);
    applyWeekToLedger(this.ledger, weekTotals);
    const summary = makeWeekSummary(this, weekTotals, productionResults, sales);
    appendHistory(this, summary);

    this.turn += 1;
    this.week += 1;
    if (this.turn >= this.rules.horizon) {
      this.status = "complete";
      this.endReason = "horizon";
      this.marketOffers = [];
    } else {
      this.marketOffers = createMarketOffers(this.rng, this.counters);
    }

    this.onTrace({
      category: "action_applied",
      turn: this.turn,
      week: this.week,
      score: this.ledger.profit,
      sampled: sampleResults.length,
      purchased: purchaseResults.length,
      produced: productionResults.length,
    });
    return this.getPublicState(serverInfo);
  }
}
