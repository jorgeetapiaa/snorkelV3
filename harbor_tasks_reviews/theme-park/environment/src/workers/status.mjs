import { WORKER_GATE, WORKER_STATIONED, WORKER_TRANSIT } from "../game/constants.mjs";

export function createWorkers(config) {
  return Array.from({ length: config.workers }, (_, index) => ({
    worker_id: `W${String(index + 1).padStart(3, "0")}`,
    status: WORKER_GATE,
    x: config.gate.x,
    y: config.gate.y,
    ride_id: null,
    target_ride_id: null,
    eta_remaining: 0,
    from: WORKER_GATE,
    to: null,
  }));
}

export function resetWorkersToGate(game) {
  for (const worker of game.workers) {
    worker.status = WORKER_GATE;
    worker.x = game.config.gate.x;
    worker.y = game.config.gate.y;
    worker.ride_id = null;
    worker.target_ride_id = null;
    worker.eta_remaining = 0;
    worker.from = WORKER_GATE;
    worker.to = null;
  }
}

export function workerSummary(game) {
  return {
    total: game.workers.length,
    at_gate: game.workers.filter((worker) => worker.status === WORKER_GATE).length,
    stationed: game.workers.filter((worker) => worker.status === WORKER_STATIONED).length,
    in_transit: game.workers.filter((worker) => worker.status === WORKER_TRANSIT).length,
  };
}
