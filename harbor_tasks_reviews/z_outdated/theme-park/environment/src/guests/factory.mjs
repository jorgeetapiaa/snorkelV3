import { GUEST_IDLE } from "../game/constants.mjs";
import { RNG, mixSeed } from "../util/rng.mjs";

function preferenceFor(theme, rng) {
  const base = {
    thrill: 1 + rng.range(-0.18, 0.22),
    family: 1 + rng.range(-0.18, 0.22),
    water: 1 + rng.range(-0.18, 0.22),
    scenic: 1 + rng.range(-0.18, 0.22),
  };
  base[theme] += rng.range(0.18, 0.45);
  return base;
}

export function spawnGuests(game, count) {
  const spawned = [];
  for (let i = 0; i < count; i += 1) {
    const guestId = game.nextGuestId;
    game.nextGuestId += 1;
    const rng = new RNG(mixSeed(game.privateRunValue, `guest:${game.turn}:${guestId}`));
    const favoriteTheme = rng.pick(["thrill", "family", "water", "scenic"]);
    const guest = {
      guest_id: `G${String(guestId).padStart(5, "0")}`,
      day: Math.floor(game.turn / game.config.turnsPerDay),
      arrivalTurn: game.turn,
      status: GUEST_IDLE,
      x: game.config.gate.x,
      y: game.config.gate.y,
      target_ride_id: null,
      queue_ride_id: null,
      ride_id: null,
      remainingTravel: 0,
      remainingRide: 0,
      decisionCooldown: 0,
      ridesCompleted: 0,
      qualityTotal: 0,
      bestQuality: 0,
      totalWait: 0,
      waitPain: 0,
      worstWait: 0,
      currentQueueWait: 0,
      totalWalk: 0,
      recentRides: [],
      finalScore: null,
      preference: preferenceFor(favoriteTheme, rng),
      patience: Math.round(rng.range(18, 42)),
      exitBias: rng.range(0.1, 1.1),
      maxRides: Math.round(rng.range(2.4, 5.4)),
    };
    game.guests.push(guest);
    spawned.push(guest);
  }
  game.ledger.guests_entered += spawned.length;
  return spawned;
}
