import {
  chooseCleanStation,
  chooseFeedStation,
  chooseKeeper,
  chooseVetClinic,
  waveVisits,
} from "./strategy.mjs";
import { habitatDistance } from "./zoo.mjs";

function round2(value) {
  return Math.round(value * 100) / 100;
}

function makeKeeperLoads(keepers) {
  return new Map(keepers.map((keeper) => [keeper.id, 0]));
}

function playWave(cfg, wave, strategy) {
  const speciesById = new Map(cfg.species.map((item) => [item.id, item]));
  const ordered = waveVisits(cfg, wave, strategy);
  const keeperLoads = makeKeeperLoads(cfg.keepers);
  const feedLoads = new Map();
  const cleanLoads = new Map();
  const vetLoads = new Map();
  const assignments = [];
  const batchSize = Math.max(1, Number(strategy.rotation_batch_size) || 1);
  let score = 0;
  let hosted = 0;
  let vipOnTime = 0;
  let travelTotal = 0;
  let feedCongestionEvents = 0;
  let cleanCongestionEvents = 0;
  let healthNeglectEvents = 0;
  let lateEvents = 0;

  const groupSize = Math.max(1, Math.min(batchSize, cfg.keepers.length));

  ordered.forEach((visit, index) => {
    const species = speciesById.get(visit.species_id);
    const keeper = chooseKeeper(cfg.keepers, visit, species, keeperLoads, strategy);
    const feed = chooseFeedStation(cfg.feed_stations, species, keeper, strategy);
    const clean = chooseCleanStation(cfg.clean_stations, species, keeper, strategy);
    const vet = chooseVetClinic(cfg.vet_clinics, species, strategy);
    const slot = Math.floor(index / groupSize);
    const feedKey = `${slot}:${feed.id}`;
    const cleanKey = `${slot}:${clean.id}`;
    const vetKey = vet ? `${slot}:${vet.id}` : null;
    const feedLoad = (feedLoads.get(feedKey) ?? 0) + visit.party_size;
    const cleanLoad = (cleanLoads.get(cleanKey) ?? 0) + visit.party_size;
    const vetLoad = vetKey ? (vetLoads.get(vetKey) ?? 0) + visit.party_size : 0;
    feedLoads.set(feedKey, feedLoad);
    cleanLoads.set(cleanKey, cleanLoad);
    if (vetKey) vetLoads.set(vetKey, vetLoad);
    const feedCongestion = Math.max(0, feedLoad - feed.throughput);
    const cleanCongestion = Math.max(0, cleanLoad - clean.throughput);
    const vetCongestion = vet ? Math.max(0, vetLoad - vet.capacity) : 0;
    const travel = habitatDistance(keeper, feed)
      + habitatDistance(feed, clean)
      + (vet ? habitatDistance(clean, vet) : 0)
      + habitatDistance(vet ?? clean, cfg.guest_plaza);
    // A visit only earns its bonuses if a keeper reaches it before its patience
    // deadline. The slot a visit lands in is driven by where the strategy orders
    // it and how the rotation batches keepers, and congestion pushes that start
    // later, so on-time service is what the submitted strategy actually controls.
    const startSlot = slot + feedCongestion + cleanCongestion + (species.needs_vet ? vetCongestion : 0);
    const onTime = startSlot <= visit.viewing_slot;
    const late = onTime ? 0 : 1;
    const neglected = !species.needs_vet || onTime
      ? 0
      : (startSlot - visit.viewing_slot > species.health_slots ? 1 : 0);
    const visitScore = (
      visit.party_size * cfg.scoring.care_bonus
      + (onTime ? cfg.scoring.on_time_bonus : 0)
      + (onTime && visit.vip ? cfg.scoring.vip_bonus : 0)
      + (onTime && visit.channel === "school_group" ? cfg.scoring.guest_bonus : 0)
      - travel * cfg.scoring.travel_cost
      - feedCongestion * cfg.scoring.feed_congestion_penalty
      - cleanCongestion * cfg.scoring.cleanliness_penalty
      - neglected * cfg.scoring.health_penalty
      - late * cfg.scoring.late_penalty
    );
    score += visitScore;
    hosted += visit.party_size;
    vipOnTime += visit.vip && onTime ? 1 : 0;
    travelTotal += travel;
    feedCongestionEvents += feedCongestion;
    cleanCongestionEvents += cleanCongestion;
    healthNeglectEvents += neglected;
    lateEvents += late;
    keeperLoads.set(keeper.id, (keeperLoads.get(keeper.id) ?? 0) + visit.party_size);
    assignments.push({
      visit_id: visit.id,
      tag: visit.tag,
      keeper_id: keeper.id,
      feed_id: feed.id,
      clean_id: clean.id,
      vet_id: vet?.id ?? null,
      habitat: visit.habitat,
      party_size: visit.party_size,
      travel,
      feed_congestion: feedCongestion,
      clean_congestion: cleanCongestion,
      health_neglect: !!neglected,
      late: !!late,
      score: Math.round(visitScore),
    });
  });

  const cleared = lateEvents === 0 && healthNeglectEvents === 0 && ordered.length > 0;
  if (cleared) score += cfg.scoring.wave_clear_bonus;
  return {
    wave: wave.wave,
    cleared,
    visits: ordered.length,
    hosted,
    vip_on_time: vipOnTime,
    travel: travelTotal,
    feed_congestion_events: feedCongestionEvents,
    clean_congestion_events: cleanCongestionEvents,
    health_neglect_events: healthNeglectEvents,
    late_events: lateEvents,
    score: Math.round(score),
    assignments,
  };
}

export function evaluateStrategy(cfg, strategy) {
  const waves = cfg.scheduled_guest_waves.map((wave) => playWave(cfg, wave, strategy));
  const cleared = waves.filter((wave) => wave.cleared).length;
  const score = waves.reduce((sum, wave) => sum + wave.score, 0);
  const hosted = waves.reduce((sum, wave) => sum + wave.hosted, 0);
  const travel = waves.reduce((sum, wave) => sum + wave.travel, 0);
  const feedCongestionEvents = waves.reduce((sum, wave) => sum + wave.feed_congestion_events, 0);
  const cleanCongestionEvents = waves.reduce((sum, wave) => sum + wave.clean_congestion_events, 0);
  const healthNeglectEvents = waves.reduce((sum, wave) => sum + wave.health_neglect_events, 0);
  const guestSatisfaction = round2((hosted * 10 + cleared * 25) / Math.max(1, waves.length));
  return {
    status: "complete",
    end_reason: "submitted_strategy",
    score,
    cleared,
    failed: waves.length - cleared,
    guests_hosted: hosted,
    guest_satisfaction: guestSatisfaction,
    average_travel: round2(travel / Math.max(1, waves.length)),
    feed_congestion_events: feedCongestionEvents,
    clean_congestion_events: cleanCongestionEvents,
    health_neglect_events: healthNeglectEvents,
    waves,
  };
}
