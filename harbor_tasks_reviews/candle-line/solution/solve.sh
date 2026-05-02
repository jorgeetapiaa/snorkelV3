#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
cat > "${APP_DIR}/solver.mjs" <<'JS'
const baseUrl = process.argv[2] || process.env.TASK_BASE_URL || "http://127.0.0.1:8780";

const BATCH_SPECS = {
  small: { outputUnits: 42, waxNeed: 20, prepHours: 8 },
  medium: { outputUnits: 66, waxNeed: 30, prepHours: 11 },
  large: { outputUnits: 96, waxNeed: 44, prepHours: 16 },
};

function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

function distance(left, right) {
  let total = 0;
  for (let index = 0; index < left.length; index += 1) {
    const diff = left[index] - right[index];
    total += diff * diff;
  }
  return Math.sqrt(total);
}

function weightedBlend(components) {
  const totalWeight = components.reduce((sum, item) => sum + item.weight, 0);
  const vector = Array.from({ length: components[0]?.profile?.length || 0 }, () => 0);
  for (const item of components) {
    const share = item.weight / totalWeight;
    for (let index = 0; index < vector.length; index += 1) vector[index] += item.profile[index] * share;
  }
  return vector;
}

async function getState() {
  const response = await fetch(`${baseUrl}/state`);
  if (!response.ok) throw new Error(`GET /state failed: ${response.status} ${await response.text()}`);
  return response.json();
}

async function act(payload) {
  const response = await fetch(`${baseUrl}/act`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) throw new Error(`POST /act failed: ${response.status} ${await response.text()}`);
  return response.json();
}

function seasonalFactor(candle, week, horizon) {
  const distanceToPeak = Math.abs(candle.peak_week - week);
  const wrapped = Math.min(distanceToPeak, horizon - distanceToPeak);
  return 1 + candle.swing * Math.cos((wrapped / horizon) * Math.PI * 2);
}

function forecastDemand(candle, state) {
  const recognition = candle.recognition ?? 55;
  const recognitionFactor = clamp(0.78 + (recognition / 100) * 0.52, 0.65, 1.35);
  return Math.max(12, Math.round(candle.base_demand * seasonalFactor(candle, state.week, state.max_turns) * recognitionFactor));
}

function forecastDemandAtWeek(candle, state, week) {
  const recognition = candle.recognition ?? 55;
  const recognitionFactor = clamp(0.78 + (recognition / 100) * 0.52, 0.65, 1.35);
  return Math.max(12, Math.round(candle.base_demand * seasonalFactor(candle, week, state.max_turns) * recognitionFactor));
}

function readyUnitsFor(candleId, state) {
  return state.finished_inventory
    .filter((lot) => lot.candle_id === candleId)
    .reduce((sum, lot) => sum + lot.units, 0);
}

function curingUnitsFor(candleId, state) {
  return state.curing_batches
    .filter((batch) => batch.candle_id === candleId)
    .reduce((sum, batch) => sum + batch.output_units * (batch.ready_in <= 1 ? 0.8 : 0.45), 0);
}

function immediateCuringUnitsFor(candleId, state) {
  return state.curing_batches
    .filter((batch) => batch.candle_id === candleId)
    .reduce((sum, batch) => sum + batch.output_units * (batch.ready_in <= 1 ? 1 : 0), 0);
}

function switchCost(fromFamily, toFamily) {
  const table = {
    neutral: { bright: 0, fruit: 0, green: 0, wood: 0, resin: 0, gourmand: 0, spice: 0 },
    bright: { bright: 0, fruit: 1, green: 1, wood: 4, resin: 5, gourmand: 4, spice: 3 },
    fruit: { bright: 1, fruit: 0, green: 2, wood: 4, resin: 4, gourmand: 3, spice: 3 },
    green: { bright: 1, fruit: 2, green: 0, wood: 3, resin: 4, gourmand: 5, spice: 3 },
    wood: { bright: 4, fruit: 4, green: 3, wood: 0, resin: 2, gourmand: 3, spice: 2 },
    resin: { bright: 5, fruit: 4, green: 4, wood: 2, resin: 0, gourmand: 2, spice: 1 },
    gourmand: { bright: 4, fruit: 3, green: 5, wood: 3, resin: 2, gourmand: 0, spice: 2 },
    spice: { bright: 3, fruit: 3, green: 3, wood: 2, resin: 1, gourmand: 2, spice: 0 },
  };
  return table[fromFamily]?.[toFamily] ?? 3;
}

function estimatedQuality(candle, waxLot, scentEntries, fromFamily) {
  const waxPenalty = waxLot.wax_type === candle.preferred_wax ? 0 : 4.5;
  const scentWeight = scentEntries.reduce((sum, entry) => sum + entry.units, 0);
  const blend = weightedBlend([
    { profile: waxLot.observed_profile, weight: 7 },
    ...scentEntries.map((entry) => ({
      profile: entry.lot.observed_profile,
      weight: (entry.units / scentWeight) * candle.fragrance_need,
    })),
  ]);
  const drift = distance(blend, candle.target_profile);
  const uncertaintyPenalty = scentEntries.reduce((sum, entry) => sum + entry.lot.uncertainty * 6, 0);
  const contaminationPenalty = switchCost(fromFamily, candle.family) * 1.4 + scentEntries.reduce((sum, entry) => sum + (entry.lot.contamination_index || 0) * 1.8, 0);
  const supplierPenalty = scentEntries.reduce((sum, entry) => sum + (1 - entry.lot.reliability) * 2.1, 0);
  const complexityPenalty = Math.max(0, scentEntries.length - 2) * 1.7;
  return clamp(100 - drift * 34 - waxPenalty - uncertaintyPenalty - contaminationPenalty - supplierPenalty - complexityPenalty, 42, 97);
}

function batchOutput(size, quality) {
  const spec = BATCH_SPECS[size];
  return Math.round(spec.outputUnits * clamp(0.84 + quality / 140, 0.8, 1.04));
}

function revenueEstimate(candle, quality, recognition, units) {
  const factor = clamp(0.52 + quality / 100 * 0.78 + recognition / 100 * 0.18, 0.45, 1.45);
  return units * candle.price_per_unit * factor;
}

function lotUsefulness(lot, candle) {
  const d = distance(lot.observed_profile, candle.target_profile);
  const familyBonus = lot.family === candle.family ? 0.18 : 0;
  const reliabilityBonus = lot.reliability * 0.2;
  const uncertaintyPenalty = lot.uncertainty * 0.12;
  return 1.45 - d + familyBonus + reliabilityBonus - uncertaintyPenalty;
}

function ingredientPool(state) {
  return {
    wax: state.inventory.filter((lot) => lot.kind === "wax"),
    scent: state.inventory.filter((lot) => lot.kind === "scent"),
  };
}

function chooseSize(shortage) {
  if (shortage >= 125) return "large";
  if (shortage >= 72) return "medium";
  return "small";
}

function projectedNeed(candle, state) {
  const now = forecastDemandAtWeek(candle, state, state.week);
  const next = forecastDemandAtWeek(candle, state, Math.min(state.max_turns, state.week + 1));
  const later = forecastDemandAtWeek(candle, state, Math.min(state.max_turns, state.week + 2));
  const continuityWeight = candle.recognition >= 45 ? 1.12 : candle.recognition >= 32 ? 1.04 : 0.96;
  return (now * 1.05 + next * 0.82 + later * 0.48) * continuityWeight;
}

function coverageFor(candleId, state) {
  return readyUnitsFor(candleId, state) + curingUnitsFor(candleId, state);
}

function immediateCoverageFor(candleId, state) {
  return readyUnitsFor(candleId, state) + immediateCuringUnitsFor(candleId, state);
}

function candidateReadyIn(size, waxLot) {
  return (waxLot.wax_type === "coconut" ? 1 : 2) + (size === "large" ? 1 : 0);
}

function candlePriority(candle, state) {
  const need = projectedNeed(candle, state);
  const coverage = coverageFor(candle.candle_id, state);
  const deficit = need - coverage;
  const continuity = candle.recognition >= 50 ? 900 : candle.recognition >= 38 ? 520 : 0;
  const signature = candle.signature ? 280 : 0;
  return deficit * candle.price_per_unit + continuity + signature;
}

function projectedActiveCount(state, additions = new Map()) {
  let count = 0;
  for (const candle of state.catalog) {
    const add = additions.get(candle.candle_id) || 0;
    const units = immediateCoverageFor(candle.candle_id, state) + add;
    if (units >= Math.max(18, forecastDemand(candle, state) * 0.22)) count += 1;
  }
  return count;
}

function enumerateRecipes(candle, state, pools, familyBefore) {
  const need = projectedNeed(candle, state);
  const shortage = need - coverageFor(candle.candle_id, state);
  if (shortage < 18) return [];
  const preferredSize = chooseSize(shortage);
  const sizeOrder = preferredSize === "large" ? ["large", "medium", "small"] : preferredSize === "medium" ? ["medium", "small", "large"] : ["small", "medium"];
  const scentCandidates = pools.scent
    .filter((lot) => lot.quantity > 0)
    .sort((a, b) => lotUsefulness(b, candle) - lotUsefulness(a, candle))
    .slice(0, 7);

  const recipes = [];
  const unitPatterns = candle.fragrance_need >= 11
    ? [[candle.fragrance_need], [7, candle.fragrance_need - 7], [6, candle.fragrance_need - 6], [5, 3, candle.fragrance_need - 8]]
    : [[candle.fragrance_need], [6, candle.fragrance_need - 6], [5, candle.fragrance_need - 5], [4, 3, candle.fragrance_need - 7]];

  for (const size of sizeOrder) {
    const spec = BATCH_SPECS[size];
    const waxCandidates = pools.wax
      .filter((lot) => lot.quantity >= spec.waxNeed)
      .sort((a, b) => {
        const aScore = (a.wax_type === candle.preferred_wax ? 2.2 : 0) + a.reliability - a.cost_basis * 0.05;
        const bScore = (b.wax_type === candle.preferred_wax ? 2.2 : 0) + b.reliability - b.cost_basis * 0.05;
        return bScore - aScore;
      })
      .slice(0, 3);
    for (const waxLot of waxCandidates) {
      for (let i = 0; i < scentCandidates.length; i += 1) {
        for (let j = i; j < scentCandidates.length; j += 1) {
          for (let k = j; k < scentCandidates.length; k += 1) {
            const trio = [scentCandidates[i], scentCandidates[j], scentCandidates[k]];
            const uniqueLots = [...new Map(trio.map((lot) => [lot.inventory_lot_id, lot])).values()];
            for (const pattern of unitPatterns) {
              if (pattern.length !== uniqueLots.length) continue;
              const scentEntries = uniqueLots.map((lot, index) => ({ lot, units: pattern[index] }));
              if (scentEntries.some((entry) => entry.lot.quantity < entry.units)) continue;
              const quality = estimatedQuality(candle, waxLot, scentEntries, familyBefore);
              const outputUnits = batchOutput(size, quality);
              const readyIn = candidateReadyIn(size, waxLot);
              const basePrep = BATCH_SPECS[size].prepHours + scentEntries.length;
              const prep = basePrep + switchCost(familyBefore, candle.family);
              const materialCost = waxLot.cost_basis * spec.waxNeed + scentEntries.reduce((sum, entry) => sum + entry.lot.cost_basis * entry.units, 0);
              const targetUnits = Math.min(outputUnits, Math.max(shortage, forecastDemand(candle, state) * 0.65));
              const revenue = revenueEstimate(candle, quality, candle.recognition, targetUnits);
              const continuityBonus = candle.recognition >= 50 ? 850 : candle.recognition >= 36 ? 420 : candle.signature ? 220 : 0;
              const qualityBonus = Math.max(0, quality - 78) * 38 + (quality >= 82 && candle.recognition >= 46 ? 420 : 0);
              const readinessBonus = readyIn <= 1 ? 460 : readyIn === 2 ? 180 : 40;
              const activationBonus = immediateCoverageFor(candle.candle_id, state) < 12 ? (readyIn <= 1 ? 720 : 280) : 0;
              const overstockPenalty = Math.max(0, coverageFor(candle.candle_id, state) + outputUnits * (readyIn <= 1 ? 0.92 : 0.62) - need * 1.22) * candle.price_per_unit * 0.28;
              const score = revenue - materialCost - prep * 31 + continuityBonus + qualityBonus + readinessBonus + activationBonus - overstockPenalty;
              recipes.push({
                candle,
                size,
                waxLot,
                scentEntries,
                quality,
                outputUnits,
                readyIn,
                basePrep,
                prep,
                score,
                uses: [
                  { lotId: waxLot.inventory_lot_id, quantity: spec.waxNeed },
                  ...scentEntries.map((entry) => ({ lotId: entry.lot.inventory_lot_id, quantity: entry.units })),
                ],
              });
            }
          }
        }
      }
    }
  }

  recipes.sort((a, b) => b.score - a.score);
  return recipes.slice(0, 10);
}

function cloneInventoryLots(state) {
  return state.inventory.map((lot) => ({ ...lot }));
}

function comboScore(combo, state) {
  const additions = new Map();
  let score = combo.reduce((sum, candidate) => sum + candidate.score, 0);
  let familyBefore = state.line_state.current_family;
  let actualPrep = 0;
  for (const candidate of combo) {
    actualPrep += candidate.basePrep + switchCost(familyBefore, candidate.candle.family);
    familyBefore = candidate.candle.family;
  }
  score -= actualPrep * 2.5;
  for (const candidate of combo) {
    const prior = additions.get(candidate.candle.candle_id) || 0;
    const weight = candidate.readyIn <= 1 ? 1 : candidate.readyIn === 2 ? 0.7 : 0.45;
    additions.set(candidate.candle.candle_id, prior + candidate.outputUnits * weight);
  }

  const activeCount = projectedActiveCount(state, additions);
  if (activeCount >= 3) score += 2050 + activeCount * 260;
  else if (activeCount === 2) score -= 180;
  else score -= 900;

  if (combo.length === 2 && combo[0].candle.candle_id !== combo[1].candle.candle_id) score += 260;
  if (combo.length === 2 && combo[0].candle.candle_id === combo[1].candle.candle_id) score -= 720;
  if (combo.length === 2 && combo[0].candle.family !== combo[1].candle.family) score += 120;

  for (const candle of state.catalog) {
    const projectedCoverage = immediateCoverageFor(candle.candle_id, state) + (additions.get(candle.candle_id) || 0);
    const demand = forecastDemand(candle, state);
    if (candle.recognition >= 48 && projectedCoverage < demand * 0.48) score -= 900;
    else if (candle.recognition >= 36 && projectedCoverage < demand * 0.35) score -= 360;
  }

  return score;
}

function comboFeasible(combo, inventory, prepLimit, startFamily) {
  let prepUsed = 0;
  const usage = new Map();
  let familyBefore = startFamily;
  for (const candidate of combo) {
    prepUsed += candidate.basePrep + switchCost(familyBefore, candidate.candle.family);
    if (prepUsed > prepLimit) return false;
    familyBefore = candidate.candle.family;
    for (const use of candidate.uses) {
      usage.set(use.lotId, (usage.get(use.lotId) || 0) + use.quantity);
    }
  }
  for (const [lotId, quantity] of usage.entries()) {
    const lot = inventory.find((item) => item.inventory_lot_id === lotId);
    if (!lot || quantity > lot.quantity) return false;
  }
  return true;
}

function allocateProductions(state) {
  const inventory = cloneInventoryLots(state);
  const pools = ingredientPool({ ...state, inventory });
  const candleOrder = state.catalog
    .map((candle) => ({ candle, priority: candlePriority(candle, state) }))
    .sort((a, b) => b.priority - a.priority)
    .slice(0, 5)
    .map((entry) => entry.candle);

  const candidates = candleOrder
    .flatMap((candle) => enumerateRecipes(candle, state, pools, state.line_state.current_family))
    .sort((a, b) => b.score - a.score)
    .slice(0, 18);

  let bestCombo = [];
  let bestScore = -Infinity;
  for (const candidate of candidates) {
    if (!comboFeasible([candidate], inventory, state.line_state.max_prep_hours, state.line_state.current_family)) continue;
    const score = comboScore([candidate], state);
    if (score > bestScore) {
      bestScore = score;
      bestCombo = [candidate];
    }
  }
  for (let i = 0; i < candidates.length; i += 1) {
    for (let j = 0; j < candidates.length; j += 1) {
      if (i === j) continue;
      const combo = [candidates[i], candidates[j]];
      if (!comboFeasible(combo, inventory, state.line_state.max_prep_hours, state.line_state.current_family)) continue;
      const score = comboScore(combo, state);
      if (score > bestScore) {
        bestScore = score;
        bestCombo = combo;
      }
    }
  }

  return bestCombo.filter((candidate) => candidate.score > 250);
}

function incomingUnitsByKind(state, kind, matcher = () => true) {
  return state.incoming_shipments
    .filter((shipment) => shipment.kind === kind && matcher(shipment))
    .reduce((sum, shipment) => sum + shipment.quantity, 0);
}

function offerValue(offer, focusCandles, state) {
  const bestFit = Math.max(...focusCandles.map((candle) => {
    const d = distance(offer.observed_profile, candle.target_profile);
    const familyBonus = offer.family === candle.family ? 0.25 : 0;
    const arrivalPenalty = offer.arrival_weeks * 0.1;
    const continuityBonus = candle.recognition >= 42 ? 0.18 : 0;
    return 1.5 - d + familyBonus + continuityBonus + offer.reliability * 0.2 - offer.uncertainty * 0.14 - arrivalPenalty;
  }));
  if (offer.kind === "wax") {
    const waxOnHand = state.inventory
      .filter((lot) => lot.kind === "wax" && lot.wax_type === offer.wax_type)
      .reduce((sum, lot) => sum + lot.quantity, 0);
    const waxIncoming = incomingUnitsByKind(state, "wax", (shipment) => shipment.wax_type === offer.wax_type);
    const deficitBonus = waxOnHand + waxIncoming < 55 ? 0.55 : waxOnHand + waxIncoming < 85 ? 0.24 : 0;
    const preferredBonus = Math.max(...focusCandles.map((candle) => (offer.wax_type === candle.preferred_wax ? 0.52 : 0)));
    return bestFit + preferredBonus + deficitBonus - offer.cost_per_unit * 0.028;
  }
  const familyOnHand = state.inventory
    .filter((lot) => lot.kind === "scent" && lot.family === offer.family)
    .reduce((sum, lot) => sum + lot.quantity, 0);
  const familyIncoming = incomingUnitsByKind(state, "scent", (shipment) => shipment.family === offer.family);
  const familyGapBonus = familyOnHand + familyIncoming < 18 ? 0.34 : familyOnHand + familyIncoming < 30 ? 0.14 : 0;
  return bestFit + familyGapBonus - offer.cost_per_unit * 0.03;
}

function choosePurchases(state, plannedProductions) {
  const totalWax = state.inventory.filter((lot) => lot.kind === "wax").reduce((sum, lot) => sum + lot.quantity, 0)
    + incomingUnitsByKind(state, "wax");
  const totalScent = state.inventory.filter((lot) => lot.kind === "scent").reduce((sum, lot) => sum + lot.quantity, 0)
    + incomingUnitsByKind(state, "scent");
  const focusCandles = state.catalog
    .map((candle) => ({
      ...candle,
      pressure: candlePriority(candle, state),
    }))
    .sort((a, b) => b.pressure - a.pressure)
    .slice(0, 5);

  const purchases = [];
  const offers = state.market_offers
    .map((offer) => ({ offer, score: offerValue(offer, focusCandles, state) }))
    .sort((a, b) => b.score - a.score);

  for (const item of offers) {
    if (purchases.length >= state.rules.purchase_limit) break;
    const { offer, score } = item;
    if (offer.kind === "wax") {
      if (totalWax >= 150 && score < 0.18) continue;
      if (score < -0.05) continue;
      const units = Math.min(offer.quantity, offer.arrival_weeks === 0 ? 34 : 22);
      if (units >= 12) purchases.push({ lot_id: offer.lot_id, units });
    } else {
      if (totalScent >= 92 && score < 0.2) continue;
      if (score < 0.08) continue;
      const units = Math.min(offer.quantity, offer.arrival_weeks === 0 ? 10 : 7);
      if (units >= 4) purchases.push({ lot_id: offer.lot_id, units });
    }
  }

  const plannedFamilies = new Set(plannedProductions.map((item) => item.candle.family));
  const extra = offers.find((item) => item.offer.kind === "scent" && !plannedFamilies.has(item.offer.family) && item.score > 0.22);
  if (extra && purchases.length < state.rules.purchase_limit && !purchases.some((purchase) => purchase.lot_id === extra.offer.lot_id)) {
    purchases.push({ lot_id: extra.offer.lot_id, units: Math.min(extra.offer.quantity, 7) });
  }
  return purchases;
}

function chooseSamplers(state, purchases) {
  return purchases
    .map((purchase) => state.market_offers.find((offer) => offer.lot_id === purchase.lot_id))
    .filter((offer) => offer && offer.kind === "scent" && offer.uncertainty >= 0.145)
    .sort((a, b) => b.uncertainty - a.uncertainty)
    .slice(0, state.rules.sample_limit)
    .map((offer) => offer.lot_id);
}

function buildPayload(state) {
  const plannedProductions = allocateProductions(state);
  const purchases = choosePurchases(state, plannedProductions);
  const samplers = chooseSamplers(state, purchases);
  const productions = plannedProductions.map((item) => ({
    candle_id: item.candle.candle_id,
    size: item.size,
    wax_lot_id: item.waxLot.inventory_lot_id,
    fragrance: item.scentEntries.map((entry) => ({
      lot_id: entry.lot.inventory_lot_id,
      units: entry.units,
    })),
  }));
  return { samplers, purchases, productions };
}

async function main() {
  let state = await getState();
  while (state.status === "running") {
    const payload = buildPayload(state);
    state = await act(payload);
  }
  if (state.status !== "complete") throw new Error(`unexpected final status: ${state.status}`);
}

await main();
JS
