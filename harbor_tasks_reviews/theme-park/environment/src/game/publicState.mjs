import { roundTo } from "../util/math.mjs";
import { workerSummary } from "../workers/status.mjs";

function rideState(game, ride) {
  const stationed = game.workers.filter((worker) => worker.status === "stationed" && worker.ride_id === ride.ride_id).length;
  const inbound = game.workers.filter((worker) => worker.status === "transit" && worker.target_ride_id === ride.ride_id).length;
  return {
    ride_id: ride.ride_id,
    name: ride.name,
    style: ride.theme,
    x: ride.x,
    y: ride.y,
    quality: ride.quality,
    popularity_rank: ride.popularityRank,
    base_rate: ride.baseRate,
    ride_duration: ride.rideDuration,
    queue_size: ride.queue.length,
    active_workers: stationed,
    inbound_workers: inbound,
    throughput_estimate: roundTo(ride.lastEstimate, 2),
    queue_delta: ride.queueDelta,
    recent_boarded: ride.recentBoarded,
    recent_wait_pain: roundTo(ride.recentWaitPain, 2),
    completed_today: ride.dayCompleted,
    average_wait_today: ride.dayBoarded
      ? roundTo(ride.dayWaitTotal / ride.dayBoarded, 2)
      : 0,
    max_queue_today: ride.dayMaxQueue,
  };
}

export function publicState(game) {
  const guestsInPark = game.guests.filter((guest) => guest.status !== "exited");
  return {
    level: game.config.level,
    status: game.status,
    end_reason: game.endReason,
    score: game.score,
    turn: game.turn,
    total_turns: game.config.totalTurns,
    day: Math.min(game.config.days - 1, Math.floor(game.turn / game.config.turnsPerDay)),
    turns_per_day: game.config.turnsPerDay,
    turn_in_day: game.turn % game.config.turnsPerDay,
    gate: { ...game.config.gate },
    rules: {
      max_moves_per_turn: game.config.actionLimit,
      onboarding_turns: game.config.onboardingTurns,
      move_schema: { moves: [{ from: "gate", to: "R01", count: 3 }] },
    },
    rides: game.rides.map((ride) => rideState(game, ride)),
    workers: game.workers.map((worker) => ({
      worker_id: worker.worker_id,
      status: worker.status,
      x: worker.x,
      y: worker.y,
      ride_id: worker.ride_id,
      target_ride_id: worker.target_ride_id,
      eta_remaining: worker.eta_remaining,
    })),
    workers_summary: workerSummary(game),
    park: {
      guests_entered: game.guests.length,
      guests_in_park: guestsInPark.length,
      guests_walking: guestsInPark.filter((guest) => guest.status === "walking").length,
      guests_queueing: guestsInPark.filter((guest) => guest.status === "queue").length,
      guests_riding: guestsInPark.filter((guest) => guest.status === "riding").length,
      guests_idle: guestsInPark.filter((guest) => guest.status === "idle").length,
    },
    last_turn: game.lastTurn,
    daily_history: game.dailyHistory.slice(-game.config.visibleHistoryDays),
    ledger: { ...game.ledger },
  };
}
