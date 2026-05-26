import { clone } from "../util/clone.mjs";
import { buildGuestWaves, buildZoo, HABITATS, publicSpeciesSummary } from "./zoo.mjs";

const LEVELS = {
  1: {
    level: 1,
    name: "Morning Safari",
    species_count: 10,
    keeper_count: 3,
    feed_stations_per_habitat: 1,
    clean_stations_per_habitat: 1,
    vet_clinic_count: 2,
    viewing_lanes: 2,
    guest_waves: 12,
    visits_per_wave: 4,
    vip_rate: 0.22,
    feed_throughput: 4,
    clean_throughput: 4,
    vet_capacity: 3,
    vet_care_rate: 2,
    minimum_score: 3200,
    scoring: {
      care_bonus: 80,
      vip_bonus: 38,
      guest_bonus: 18,
      satisfaction_bonus: 15,
      wave_clear_bonus: 110,
      travel_cost: 2,
      feed_congestion_penalty: 28,
      cleanliness_penalty: 24,
      health_penalty: 46,
      late_penalty: 42,
    },
  },
  2: {
    level: 2,
    name: "Afternoon Crowds",
    species_count: 12,
    keeper_count: 5,
    feed_stations_per_habitat: 1,
    clean_stations_per_habitat: 1,
    vet_clinic_count: 3,
    viewing_lanes: 3,
    guest_waves: 16,
    visits_per_wave: 6,
    vip_rate: 0.3,
    feed_throughput: 5,
    clean_throughput: 5,
    vet_capacity: 4,
    vet_care_rate: 2,
    minimum_score: 7200,
    scoring: {
      care_bonus: 86,
      vip_bonus: 46,
      guest_bonus: 20,
      satisfaction_bonus: 17,
      wave_clear_bonus: 145,
      travel_cost: 2,
      feed_congestion_penalty: 40,
      cleanliness_penalty: 34,
      health_penalty: 54,
      late_penalty: 54,
    },
  },
  3: {
    level: 3,
    name: "Holiday Weekend",
    species_count: 12,
    keeper_count: 8,
    feed_stations_per_habitat: 2,
    clean_stations_per_habitat: 2,
    vet_clinic_count: 4,
    viewing_lanes: 4,
    guest_waves: 22,
    visits_per_wave: 8,
    vip_rate: 0.36,
    feed_throughput: 6,
    clean_throughput: 6,
    vet_capacity: 5,
    vet_care_rate: 3,
    minimum_score: 14200,
    scoring: {
      care_bonus: 92,
      vip_bonus: 54,
      guest_bonus: 24,
      satisfaction_bonus: 19,
      wave_clear_bonus: 180,
      travel_cost: 2,
      feed_congestion_penalty: 54,
      cleanliness_penalty: 44,
      health_penalty: 66,
      late_penalty: 68,
    },
  },
};

export function levelConfig(level, seed = 0) {
  const base = LEVELS[Number(level)];
  if (!base) throw new Error(`unknown Zoo Care level ${level}`);
  const cfg = clone(base);
  const zoo = buildZoo(cfg, Number(seed) + cfg.level * 1009);
  Object.assign(cfg, zoo);
  cfg.allowed_habitats = [...HABITATS];
  cfg.species_summary = publicSpeciesSummary(cfg.species);
  cfg.guest_wave_count = cfg.guest_waves;
  cfg.scheduled_guest_waves = buildGuestWaves(cfg, cfg.species, Number(seed) + cfg.level * 7919);
  cfg.visit_count = cfg.scheduled_guest_waves.reduce((sum, wave) => sum + wave.visits.length, 0);
  return cfg;
}
