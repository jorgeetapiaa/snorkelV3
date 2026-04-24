import { RIDE_TEMPLATES } from "./constants.mjs";
import { buildPopularityWeights } from "./popularity.mjs";

const BASE_RATE_BY_THEME = {
  thrill: [2, 3, 4],
  family: [3, 4, 5],
  water: [2, 3, 4],
  scenic: [1, 2, 3],
};

const DURATION_BY_THEME = {
  thrill: [7, 8, 9],
  family: [5, 6, 7],
  water: [6, 7, 8],
  scenic: [4, 5, 6],
};

export function buildRides(config, layout, rng) {
  const templates = RIDE_TEMPLATES.slice(0, config.rideCount);
  const popularity = buildPopularityWeights(config.rideCount);
  const shuffled = templates
    .map((value) => ({ value, sortKey: rng.next() }))
    .sort((a, b) => a.sortKey - b.sortKey)
    .map((row) => row.value);

  return shuffled.map(([name, theme], index) => {
    const rankRow = popularity[index];
    const qualityBase = theme === "thrill" ? 72 : theme === "scenic" ? 68 : 64;
    const quality = Math.round(
      qualityBase + 20 / Math.sqrt(rankRow.rank) + rng.range(-5.5, 5.5),
    );
    const baseOptions = BASE_RATE_BY_THEME[theme];
    const durationOptions = DURATION_BY_THEME[theme];
    return {
      ride_id: `R${String(index + 1).padStart(2, "0")}`,
      name,
      theme,
      x: layout[index].x,
      y: layout[index].y,
      quality,
      baseRate: baseOptions[index % baseOptions.length],
      rideDuration: durationOptions[index % durationOptions.length],
      popularityRank: rankRow.rank,
      popularityWeight: rankRow.weight,
      queue: [],
      riders: [],
      serviceCarry: 0,
      lastThroughput: 0,
      lastEstimate: 0,
      previousQueueSize: 0,
      queueDelta: 0,
      recentBoarded: 0,
      recentWaitPain: 0,
      dayCompleted: 0,
      dayBoarded: 0,
      dayWaitTotal: 0,
      dayMaxQueue: 0,
    };
  });
}

export function resetRideDayState(ride) {
  ride.queue = [];
  ride.riders = [];
  ride.serviceCarry = 0;
  ride.lastThroughput = 0;
  ride.lastEstimate = 0;
  ride.previousQueueSize = 0;
  ride.queueDelta = 0;
  ride.recentBoarded = 0;
  ride.recentWaitPain = 0;
  ride.dayCompleted = 0;
  ride.dayBoarded = 0;
  ride.dayWaitTotal = 0;
  ride.dayMaxQueue = 0;
}
