import { ASSIGNMENT_MODES, HABITATS, habitatDistance } from "./zoo.mjs";

function num(weights, name, fallback) {
  const value = weights?.[name];
  return Number.isFinite(value) ? value : fallback;
}

function habitatRank(strategy, habitat) {
  const priority = Array.isArray(strategy.habitat_priority) ? strategy.habitat_priority : [];
  const index = priority.indexOf(habitat);
  return index === -1 ? HABITATS.length : index;
}

function visitScore(visit, species, strategy) {
  const weights = strategy.weights ?? {};
  return (
    (visit.vip ? num(weights, "vip_guest_bonus", 30) : 0)
    + (visit.channel === "school_group" ? num(weights, "guest_bonus", 20) : 0)
    + species.charisma * num(weights, "feed_bonus", 14)
    - habitatRank(strategy, visit.habitat) * 10
    - species.feed_slots * 2
    - species.clean_slots
  );
}

export function waveVisits(cfg, wave, strategy) {
  const speciesById = new Map(cfg.species.map((item) => [item.id, item]));
  return [...wave.visits].sort((a, b) => {
    const scoreDelta = visitScore(b, speciesById.get(b.species_id), strategy)
      - visitScore(a, speciesById.get(a.species_id), strategy);
    return scoreDelta || a.id.localeCompare(b.id);
  });
}

function modeFor(strategy, keeper) {
  const mode = strategy.keeper_assignments?.[keeper.profile];
  return ASSIGNMENT_MODES.includes(mode)
    ? mode
    : (keeper.profile === "vet" ? "health_first" : keeper.profile === "guide" ? "guest_first" : "feed_first");
}

export function keeperSuitability(keeper, visit, species, loads, strategy) {
  const weights = strategy.weights ?? {};
  const mode = modeFor(strategy, keeper);
  let score = 0;
  if (mode === "feed_first") score += species.feed_slots * 8;
  if (mode === "clean_first") score += species.clean_slots * 8;
  if (mode === "guest_first" && visit.vip) score += 42;
  if (mode === "health_first" && species.needs_vet) score += species.health_slots * 10;
  if (mode === "rotation_first") score += keeper.pace * 6 + keeper.skill * 4;
  if (mode === "balanced") score += keeper.skill * 6 + keeper.pace * 4;
  score += keeper.habitat === species.habitat ? 20 : -12;
  score -= (loads.get(keeper.id) ?? 0) * 5;
  score -= habitatRank(strategy, species.habitat) * 4;
  score += num(weights, "feed_bonus", 14) / 10;
  return score;
}

export function chooseKeeper(keepers, visit, species, loads, strategy) {
  return [...keepers].sort((a, b) => (
    keeperSuitability(b, visit, species, loads, strategy)
    - keeperSuitability(a, visit, species, loads, strategy)
  ) || a.id.localeCompare(b.id))[0];
}

export function chooseFeedStation(stations, species, from, strategy) {
  const preferred = strategy.weights?.feed_bonus ?? 14;
  const pool = stations.filter((station) => station.habitat === species.habitat);
  const candidates = pool.length ? pool : stations;
  return [...candidates].sort((a, b) => {
    const scoreA = habitatDistance(from, a) - preferred / 15;
    const scoreB = habitatDistance(from, b) - preferred / 15;
    return scoreA - scoreB || a.id.localeCompare(b.id);
  })[0];
}

export function chooseCleanStation(stations, species, from, strategy) {
  const preferred = strategy.weights?.cleanliness_penalty ?? 24;
  const pool = stations.filter((station) => station.habitat === species.habitat);
  const candidates = pool.length ? pool : stations;
  return [...candidates].sort((a, b) => {
    const scoreA = habitatDistance(from, a) - preferred / 20;
    const scoreB = habitatDistance(from, b) - preferred / 20;
    return scoreA - scoreB || a.id.localeCompare(b.id);
  })[0];
}

export function chooseVetClinic(clinics, species, strategy) {
  if (!species.needs_vet) return null;
  const preferred = strategy.weights?.health_penalty ?? 26;
  const pool = clinics.filter((clinic) => clinic.habitat === species.habitat || clinic.habitat === "savanna");
  const candidates = pool.length ? pool : clinics;
  return [...candidates].sort((a, b) => {
    const scoreA = a.capacity * 4 - preferred / 10;
    const scoreB = b.capacity * 4 - preferred / 10;
    return scoreB - scoreA || a.id.localeCompare(b.id);
  })[0];
}
