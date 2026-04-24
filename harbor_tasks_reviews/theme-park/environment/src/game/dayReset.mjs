import { finalizeGuest } from "../guests/satisfaction.mjs";
import { resetRideDayState } from "./rides.mjs";
import { resetWorkersToGate } from "../workers/status.mjs";

function summarizeDay(game, day) {
  const finished = game.guests.filter((guest) => guest.day === day);
  const totalScore = finished.reduce((sum, guest) => sum + (guest.finalScore ?? 0), 0);
  const completed = finished.filter((guest) => guest.ridesCompleted > 0).length;
  return {
    day,
    guests_entered: finished.length,
    average_score: finished.length ? Math.round((totalScore / finished.length) * 100) / 100 : 0,
    completed_guest_count: completed,
    rides: game.rides.map((ride) => ({
      ride_id: ride.ride_id,
      completed: ride.dayCompleted,
      boarded: ride.dayBoarded,
      max_queue: ride.dayMaxQueue,
      average_wait: ride.dayBoarded ? Math.round((ride.dayWaitTotal / ride.dayBoarded) * 100) / 100 : 0,
    })),
  };
}

export function closeDay(game, day) {
  for (const guest of game.guests) {
    if (guest.day === day && guest.status !== "exited") {
      finalizeGuest(game, guest, "park_closed");
    }
  }
  game.dailyHistory.push(summarizeDay(game, day));
  for (const ride of game.rides) resetRideDayState(ride);
  resetWorkersToGate(game);
}
