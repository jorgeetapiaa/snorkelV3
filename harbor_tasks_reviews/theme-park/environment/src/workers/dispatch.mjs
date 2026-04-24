import { manhattan } from "../util/math.mjs";
import { WORKER_GATE, WORKER_STATIONED, WORKER_TRANSIT } from "../game/constants.mjs";

function sourcePosition(game, from) {
  if (from === "gate") return game.config.gate;
  return game.rideById.get(from) || null;
}

function collectWorkers(game, from) {
  if (from === "gate") {
    return game.workers.filter((worker) => worker.status === WORKER_GATE);
  }
  return game.workers.filter((worker) => worker.status === WORKER_STATIONED && worker.ride_id === from);
}

export function applyMoves(game, moves) {
  let accepted = 0;
  let invalid = 0;
  for (const move of moves) {
    const fromPosition = sourcePosition(game, move.from);
    const toRide = game.rideById.get(move.to);
    if (!fromPosition || !toRide || move.from === move.to) {
      invalid += 1;
      continue;
    }
    const available = collectWorkers(game, move.from).slice(0, move.count);
    if (available.length === 0) {
      invalid += 1;
      continue;
    }
    if (available.length < move.count) invalid += 1;
    const travel = manhattan(fromPosition, toRide) + game.config.onboardingTurns;
    for (const worker of available) {
      worker.status = WORKER_TRANSIT;
      worker.x = fromPosition.x;
      worker.y = fromPosition.y;
      worker.ride_id = null;
      worker.target_ride_id = toRide.ride_id;
      worker.eta_remaining = travel;
      worker.from = move.from;
      worker.to = toRide.ride_id;
      accepted += 1;
    }
  }
  game.ledger.moves_accepted += accepted;
  game.ledger.invalid_actions += invalid;
  return { accepted, invalid };
}

export function advanceTransit(game) {
  let arrivals = 0;
  for (const worker of game.workers) {
    if (worker.status !== WORKER_TRANSIT) continue;
    worker.eta_remaining -= 1;
    if (worker.eta_remaining > 0) continue;
    const ride = game.rideById.get(worker.target_ride_id);
    if (!ride) {
      worker.status = WORKER_GATE;
      worker.x = game.config.gate.x;
      worker.y = game.config.gate.y;
      worker.target_ride_id = null;
      worker.to = null;
      continue;
    }
    worker.status = WORKER_STATIONED;
    worker.ride_id = ride.ride_id;
    worker.target_ride_id = null;
    worker.x = ride.x;
    worker.y = ride.y;
    worker.eta_remaining = 0;
    worker.to = null;
    arrivals += 1;
  }
  return arrivals;
}
