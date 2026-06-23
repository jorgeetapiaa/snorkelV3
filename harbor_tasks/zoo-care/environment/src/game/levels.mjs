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
    visits_per_wave: 10,
    vip_rate: 0.28,
    feed_throughput: 3,
    clean_throughput: 3,
    vet_capacity: 2,
    vet_care_rate: 2,
    minimum_score: 2800,
    scoring: {
      care_bonus: 10,
      on_time_bonus: 55,
      vip_bonus: 40,
      guest_bonus: 30,
      wave_clear_bonus: 160,
      travel_cost: 2,
      feed_congestion_penalty: 40,
      cleanliness_penalty: 35,
      health_penalty: 60,
      late_penalty: 50,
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
    visits_per_wave: 10,
    vip_rate: 0.3,
    feed_throughput: 3,
    clean_throughput: 3,
    vet_capacity: 3,
    vet_care_rate: 2,
    minimum_score: 3300,
    scoring: {
      care_bonus: 10,
      on_time_bonus: 40,
      vip_bonus: 40,
      guest_bonus: 30,
      wave_clear_bonus: 150,
      travel_cost: 2,
      feed_congestion_penalty: 45,
      cleanliness_penalty: 40,
      health_penalty: 70,
      late_penalty: 55,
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
    visits_per_wave: 13,
    vip_rate: 0.36,
    feed_throughput: 4,
    clean_throughput: 4,
    vet_capacity: 4,
    vet_care_rate: 3,
    minimum_score: 10800,
    scoring: {
      care_bonus: 10,
      on_time_bonus: 40,
      vip_bonus: 40,
      guest_bonus: 30,
      wave_clear_bonus: 180,
      travel_cost: 2,
      feed_congestion_penalty: 50,
      cleanliness_penalty: 45,
      health_penalty: 80,
      late_penalty: 60,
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
