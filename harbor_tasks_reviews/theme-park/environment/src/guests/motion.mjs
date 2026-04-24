import {
  GUEST_IDLE,
  GUEST_QUEUE,
  GUEST_RIDING,
  GUEST_WALKING,
} from "../game/constants.mjs";
import { chooseRideForGuest } from "./choice.mjs";
import { finalizeGuest } from "./satisfaction.mjs";
import { manhattan } from "../util/math.mjs";

function joinQueue(ride, guest) {
  guest.status = GUEST_QUEUE;
  guest.queue_ride_id = ride.ride_id;
  guest.target_ride_id = ride.ride_id;
  guest.x = ride.x;
  guest.y = ride.y;
  guest.currentQueueWait = 0;
  ride.queue.push(guest.guest_id);
}

export function advanceWalkingGuests(game) {
  for (const guest of game.guests) {
    if (guest.status !== GUEST_WALKING) continue;
    guest.remainingTravel -= 1;
    if (guest.remainingTravel <= 0) {
      const ride = game.rideById.get(guest.target_ride_id);
      if (!ride) {
        finalizeGuest(game, guest, "missing_target");
        continue;
      }
      joinQueue(ride, guest);
    }
  }
}

export function advanceRidingGuests(game) {
  for (const ride of game.rides) {
    const keep = [];
    for (const guestId of ride.riders) {
      const guest = game.guestById.get(guestId);
      if (!guest || guest.status !== GUEST_RIDING) continue;
      guest.remainingRide -= 1;
      if (guest.remainingRide > 0) {
        keep.push(guestId);
        continue;
      }
      guest.status = GUEST_IDLE;
      guest.ride_id = null;
      guest.queue_ride_id = null;
      guest.target_ride_id = null;
      guest.decisionCooldown = 1;
      guest.ridesCompleted += 1;
      guest.qualityTotal += ride.quality;
      guest.bestQuality = Math.max(guest.bestQuality, ride.quality);
      guest.recentRides = [ride.ride_id, ...guest.recentRides].slice(0, 3);
      ride.dayCompleted += 1;
      game.ledger.rides_completed += 1;
    }
    ride.riders = keep;
  }
}

export function advanceIdleGuests(game) {
  const day = Math.floor(game.turn / game.config.turnsPerDay);
  const turnInDay = game.turn % game.config.turnsPerDay;
  const turnsRemaining = game.config.turnsPerDay - turnInDay;
  for (const guest of game.guests) {
    if (guest.status !== GUEST_IDLE) continue;
    if (guest.decisionCooldown > 0) {
      guest.decisionCooldown -= 1;
      continue;
    }
    if (guest.ridesCompleted >= guest.maxRides) {
      finalizeGuest(game, guest, "finished_day");
      continue;
    }
    if (turnsRemaining <= 6 + guest.exitBias * 3) {
      finalizeGuest(game, guest, "late_day");
      continue;
    }
    const ride = chooseRideForGuest(game, guest);
    if (!ride) {
      finalizeGuest(game, guest, "no_viable_ride");
      continue;
    }
    const distance = manhattan(guest, ride);
    guest.target_ride_id = ride.ride_id;
    guest.totalWalk += distance;
    if (distance <= 0) {
      joinQueue(ride, guest);
      continue;
    }
    guest.status = GUEST_WALKING;
    guest.remainingTravel = distance;
    guest.day = day;
  }
}
