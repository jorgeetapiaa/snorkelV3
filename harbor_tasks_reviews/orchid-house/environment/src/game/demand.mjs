import { MAX_RECENT_SALES } from "./constants.mjs";
import { clamp, roundToStep } from "../util/math.mjs";

function marketPhaseForTurn(marketPlan, turn) {
  const phaseIndex = Math.floor(turn / marketPlan.phaseLength) % marketPlan.phases.length;
  return marketPlan.phases[phaseIndex];
}

function recentCounts(state, orchid) {
  const recent = state.recent_sales.slice(-MAX_RECENT_SALES);
  const sameLine = recent.filter((sale) => sale.orchid_id === orchid.orchid_id).length;
  const sameFamily = recent.filter((sale) => sale.family === orchid.family).length;
  const sameProfile = recent.filter((sale) => sale.profile === orchid.profile).length;
  return { sameLine, sameFamily, sameProfile };
}

export function displaySummary(state) {
  const bloomingPlants = state.plants.filter((plant) => plant.stage === "blooming" && plant.zone_id);
  const families = new Set(bloomingPlants.map((plant) => plant.family));
  const profiles = new Set(bloomingPlants.map((plant) => plant.profile));
  const familyCounts = {};
  const profileCounts = {};
  for (const plant of bloomingPlants) {
    familyCounts[plant.family] = (familyCounts[plant.family] || 0) + 1;
    profileCounts[plant.profile] = (profileCounts[plant.profile] || 0) + 1;
  }
  return {
    blooming_count: bloomingPlants.length,
    unique_families: families.size,
    unique_profiles: profiles.size,
    family_counts: familyCounts,
    profile_counts: profileCounts,
    variety_index: roundToStep((
      families.size * 0.9
      + profiles.size * 0.55
      + Math.max(0, bloomingPlants.length - 2) * 0.15
    ) * 10, 1) / 10,
  };
}

export function currentMarket(state) {
  const phase = marketPhaseForTurn(state.marketPlan, state.turn);
  const turnsRemaining = state.marketPlan.phaseLength - (state.turn % state.marketPlan.phaseLength);
  return {
    phase: phase.name,
    turns_remaining: turnsRemaining,
  };
}

export function lineValueAtSale(state, orchid, plant) {
  const phase = marketPhaseForTurn(state.marketPlan, state.turn);
  const summary = displaySummary(state);
  const recent = recentCounts(state, orchid);
  const counts = summary.family_counts;
  const familyShare = summary.blooming_count > 0 ? (counts[orchid.family] || 0) / summary.blooming_count : 0;
  let phaseBoost = 1;
  for (const [tag, weight] of Object.entries(phase.tag_weights)) {
    phaseBoost += (orchid.hidden.demand_signature[tag] || 0) * weight;
  }

  const varietyBoost = 0.8
    + Math.min(summary.unique_families, 6) * 0.09
    + Math.min(summary.unique_profiles, 6) * 0.05;
  const novelty = clamp(
    1.08 - recent.sameLine * 0.12 - recent.sameFamily * 0.04 - recent.sameProfile * 0.03,
    0.55,
    1.08,
  );
  const sharePenalty = clamp(1 - Math.max(0, familyShare - 0.34) * state.levelSpec.sharePenalty, 0.55, 1);
  const quality = clamp(
    0.58
      + plant.bloom_quality * 0.46
      + plant.health / 220
      - plant.stress / 260,
    0.4,
    1.45,
  );
  const willingness = orchid.hidden.base_value * phaseBoost * varietyBoost * novelty * sharePenalty * quality;
  const price = state.priceByOrchidId.get(orchid.orchid_id) || orchid.reference_price;
  const fit = clamp(1 - Math.abs(price - willingness) / Math.max(40, willingness * 1.1), 0.3, 1);
  return {
    phase: phase.name,
    price,
    willingness: roundToStep(willingness, 5),
    sale_value: roundToStep(willingness * fit, 5),
    variety_index: summary.variety_index,
  };
}
