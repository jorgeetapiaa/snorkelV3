import { mulberry32, shuffle } from "../util/rng.mjs";

export const HABITATS = ["savanna", "jungle", "wetland", "arctic"];
export const KEEPER_PROFILES = ["keeper", "vet", "guide"];
export const ASSIGNMENT_MODES = [
  "feed_first",
  "clean_first",
  "guest_first",
  "health_first",
  "balanced",
  "rotation_first",
];

const SPECIES_TEMPLATES = [
  { name: "lion", habitat: "savanna", feed_slots: 2, clean_slots: 2, health_slots: 1, charisma: 3 },
  { name: "zebra", habitat: "savanna", feed_slots: 1, clean_slots: 2, health_slots: 1, charisma: 2 },
  { name: "giraffe", habitat: "savanna", feed_slots: 2, clean_slots: 1, health_slots: 1, charisma: 2 },
  { name: "gorilla", habitat: "jungle", feed_slots: 2, clean_slots: 2, health_slots: 2, charisma: 3 },
  { name: "toucan", habitat: "jungle", feed_slots: 1, clean_slots: 1, health_slots: 1, charisma: 2 },
  { name: "python", habitat: "jungle", feed_slots: 1, clean_slots: 2, health_slots: 2, charisma: 1 },
  { name: "otter", habitat: "wetland", feed_slots: 2, clean_slots: 2, health_slots: 1, charisma: 2 },
  { name: "heron", habitat: "wetland", feed_slots: 1, clean_slots: 1, health_slots: 1, charisma: 2 },
  { name: "turtle", habitat: "wetland", feed_slots: 2, clean_slots: 3, health_slots: 1, charisma: 1 },
  { name: "penguin", habitat: "arctic", feed_slots: 2, clean_slots: 2, health_slots: 2, charisma: 3 },
  { name: "seal", habitat: "arctic", feed_slots: 2, clean_slots: 2, health_slots: 1, charisma: 2 },
  { name: "polar_bear", habitat: "arctic", feed_slots: 3, clean_slots: 2, health_slots: 2, charisma: 3 },
];

export function buildZoo(base, seed) {
  const species = shuffle(SPECIES_TEMPLATES, seed + 41)
    .slice(0, base.species_count)
    .map((item, index) => ({
      id: `S${String(index + 1).padStart(3, "0")}`,
      tag: item.name.toUpperCase(),
      habitat: item.habitat,
      feed_slots: item.feed_slots,
      clean_slots: item.clean_slots,
      health_slots: item.health_slots,
      charisma: item.charisma,
      needs_vet: item.health_slots > 1,
    }));
  const feedStations = HABITATS.flatMap((habitat) =>
    Array.from({ length: base.feed_stations_per_habitat }, (_, index) => ({
      id: `F-${habitat}-${index + 1}`,
      habitat,
      throughput: base.feed_throughput,
      x: habitat === "savanna" ? 1 : habitat === "jungle" ? 4 : habitat === "wetland" ? 7 : 10,
      y: index + 1,
    })),
  );
  const cleanStations = HABITATS.flatMap((habitat) =>
    Array.from({ length: base.clean_stations_per_habitat }, (_, index) => ({
      id: `C-${habitat}-${index + 1}`,
      habitat,
      throughput: base.clean_throughput,
      x: habitat === "savanna" ? 2 : habitat === "jungle" ? 5 : habitat === "wetland" ? 8 : 11,
      y: index + 2,
    })),
  );
  const vetClinics = Array.from({ length: base.vet_clinic_count }, (_, index) => ({
    id: `V${index + 1}`,
    habitat: HABITATS[index % HABITATS.length],
    capacity: base.vet_capacity,
    care_rate: base.vet_care_rate,
    x: 13 + index,
    y: 2,
  }));
  const keepers = Array.from({ length: base.keeper_count }, (_, index) => {
    const profile = KEEPER_PROFILES[index % KEEPER_PROFILES.length];
    const station = feedStations[index % feedStations.length];
    return {
      id: `K${index + 1}`,
      profile,
      habitat: station.habitat,
      x: station.x,
      y: station.y,
      pace: profile === "keeper" ? 2 : profile === "vet" ? 1 : 1,
      skill: profile === "guide" ? 3 : profile === "vet" ? 2 : 1,
    };
  });
  const guestPlaza = { id: "PLAZA", x: 15, y: 0, viewing_lanes: base.viewing_lanes };
  return { species, feed_stations: feedStations, clean_stations: cleanStations, vet_clinics: vetClinics, keepers, guest_plaza: guestPlaza };
}

function weightedSpecies(rng, species, waveIndex, visitIndex) {
  const roll = rng();
  const habitatBias = waveIndex % HABITATS.length;
  const habitat = HABITATS[habitatBias];
  const pool = roll < 0.55 ? species.filter((item) => item.habitat === habitat) : species;
  return pool[Math.floor(rng() * pool.length) % pool.length];
}

export function buildGuestWaves(base, species, seed) {
  const rng = mulberry32(seed + 2203);
  return Array.from({ length: base.guest_waves }, (_, waveIndex) => {
    const count = base.visits_per_wave + (rng() < 0.4 ? 1 : 0) + (waveIndex % 5 === 0 ? 1 : 0);
    const visits = Array.from({ length: count }, (_, visitIndex) => {
      const animal = weightedSpecies(rng, species, waveIndex, visitIndex);
      const partySize = 1 + (rng() < 0.2 ? 1 : 0) + (animal.charisma > 2 && rng() < 0.15 ? 1 : 0);
      const vip = rng() < base.vip_rate;
      return {
        id: `W${waveIndex + 1}-V${visitIndex + 1}`,
        species_id: animal.id,
        tag: animal.tag,
        habitat: animal.habitat,
        party_size: partySize,
        vip,
        viewing_slot: vip ? 1 : 2 + Math.floor(rng() * 2),
        channel: vip && rng() < 0.5 ? "school_group" : "general",
      };
    });
    return { wave: waveIndex + 1, visits };
  });
}

export function habitatDistance(a, b) {
  return Math.abs(Number(a.x) - Number(b.x)) + Math.abs(Number(a.y) - Number(b.y));
}

export function publicSpeciesSummary(species) {
  const byHabitat = Object.fromEntries(HABITATS.map((habitat) => [habitat, 0]));
  for (const item of species) byHabitat[item.habitat] += 1;
  return byHabitat;
}
