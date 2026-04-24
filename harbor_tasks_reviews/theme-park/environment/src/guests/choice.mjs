import { clamp, manhattan, weightedChoice } from "../util/math.mjs";
import { RNG, mixSeed } from "../util/rng.mjs";
import { rideDemandForTurn, styleDemandForTurn } from "../game/arrivals.mjs";

function turnsLeft(game) {
  const day = Math.floor(game.turn / game.config.turnsPerDay);
  const turnInDay = game.turn % game.config.turnsPerDay;
  return game.config.turnsPerDay - turnInDay;
}

export function chooseRideForGuest(game, guest) {
  const day = Math.floor(game.turn / game.config.turnsPerDay);
  const turnInDay = game.turn % game.config.turnsPerDay;
  const dailyDemand = game.dayPlans[day]?.rideDemand || {};
  const remaining = turnsLeft(game);
  const rng = new RNG(mixSeed(game.privateRunValue, `choice:${game.turn}:${guest.guest_id}`));
  const candidates = game.rides
    .map((ride) => {
      const distance = manhattan(guest, ride);
      const throughput = Math.max(0.75, ride.lastEstimate || ride.baseRate);
      const perceivedWait = ride.queue.length / throughput + ride.rideDuration * 0.55 + rng.range(-0.9, 0.9);
      const preference = guest.preference[ride.theme] || 1;
      const styleDemand = styleDemandForTurn(game, day, turnInDay, ride.theme);
      const rideTurnDemand = rideDemandForTurn(game, day, turnInDay, ride.ride_id);
      const popularity = (game.rides.length - ride.popularityRank + 1) * 1.8;
      const recentPenalty = guest.recentRides.includes(ride.ride_id) ? 14 : 0;
      const closePenalty = remaining < distance + ride.rideDuration + 4 ? 30 : 0;
      const fatiguePenalty = guest.ridesCompleted >= guest.maxRides ? 40 : 0;
      const utility =
        ride.quality * 0.58 +
        popularity +
        preference * (11.5 + styleDemand * 2.2) +
        ((dailyDemand[ride.ride_id] || 1) - 1) * 20 -
        ((rideTurnDemand || 1) - 1) * 18 -
        Math.max(0, styleDemand - 1) * 9 +
        perceivedWait * -2.85 -
        distance * 0.92 -
        recentPenalty -
        closePenalty -
        fatiguePenalty;
      return {
        ride,
        weight: clamp(Math.exp((utility - 28) / 18), 0, 250),
      };
    })
    .filter((row) => row.weight > 0.01);
  return weightedChoice(candidates, rng, (row) => row.weight)?.ride ?? null;
}
