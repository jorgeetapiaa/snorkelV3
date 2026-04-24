import { GUEST_QUEUE, GUEST_RIDING } from "../game/constants.mjs";
import { finalizeGuest } from "./satisfaction.mjs";

function boardGuests(game, ride, capacity) {
  let boarded = 0;
  while (capacity > 0 && ride.queue.length > 0) {
    const guestId = ride.queue.shift();
    const guest = game.guestById.get(guestId);
    if (!guest || guest.status !== GUEST_QUEUE) continue;
    guest.status = GUEST_RIDING;
    guest.queue_ride_id = null;
    guest.ride_id = ride.ride_id;
    guest.remainingRide = ride.rideDuration;
    guest.worstWait = Math.max(guest.worstWait, guest.currentQueueWait);
    ride.riders.push(guest.guest_id);
    boarded += 1;
    capacity -= 1;
  }
  return boarded;
}

export function processRideQueues(game) {
  let boardedTotal = 0;
  let ejected = 0;
  const turnInDay = game.turn % game.config.turnsPerDay;
  const progress = turnInDay / Math.max(1, game.config.turnsPerDay - 1);
  for (const ride of game.rides) {
    const queueBefore = ride.queue.length;
    const staff = game.workers.filter((worker) => worker.status === "stationed" && worker.ride_id === ride.ride_id).length;
    const throughput = staff > 0 ? ride.baseRate * (staff ** game.config.staffExponent) : 0;
    ride.serviceCarry += throughput;
    const capacity = Math.floor(ride.serviceCarry);
    ride.serviceCarry -= capacity;
    ride.lastThroughput = throughput;
    ride.lastEstimate = throughput;
    const boarded = boardGuests(game, ride, capacity);
    ride.recentBoarded = boarded;
    ride.recentWaitPain = 0;
    ride.dayBoarded += boarded;
    boardedTotal += boarded;
    const nextQueue = [];
    for (const guestId of ride.queue) {
      const guest = game.guestById.get(guestId);
      if (!guest || guest.status !== GUEST_QUEUE) continue;
      guest.currentQueueWait += 1;
      guest.totalWait += 1;
      ride.dayWaitTotal += 1;
      const lateFactor = progress > 0.68 ? 1.28 : progress > 0.5 ? 1.14 : 1;
      const stretch = guest.currentQueueWait > 5 ? 1 + (guest.currentQueueWait - 5) * 0.09 : 1;
      const waitPain = lateFactor * stretch;
      guest.waitPain += waitPain;
      ride.recentWaitPain += waitPain;
      if (guest.currentQueueWait > guest.patience) {
        finalizeGuest(game, guest, "queue_bail");
        ejected += 1;
        continue;
      }
      nextQueue.push(guestId);
    }
    ride.queue = nextQueue;
    ride.queueDelta = ride.queue.length - queueBefore;
    ride.previousQueueSize = queueBefore;
    ride.dayMaxQueue = Math.max(ride.dayMaxQueue, ride.queue.length);
  }
  game.ledger.total_queue_bails += ejected;
  game.ledger.total_wait += game.rides.reduce((sum, ride) => sum + ride.queue.length, 0);
  return { boarded: boardedTotal, ejected };
}
