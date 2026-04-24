import { RNG, mixSeed } from "../util/rng.mjs";
import { COMPLETE_STATUS, END_REASON_HORIZON, RUNNING_STATUS } from "./constants.mjs";
import { levelConfig } from "./levels.mjs";
import { buildRideLayout } from "./layout.mjs";
import { buildRides } from "./rides.mjs";
import { buildDayPlans, arrivalsForTurn } from "./arrivals.mjs";
import { createWorkers } from "../workers/status.mjs";
import { normalizeMoves } from "../workers/commands.mjs";
import { advanceTransit, applyMoves } from "../workers/dispatch.mjs";
import { spawnGuests } from "../guests/factory.mjs";
import { advanceIdleGuests, advanceRidingGuests, advanceWalkingGuests } from "../guests/motion.mjs";
import { processRideQueues } from "../guests/queue.mjs";
import { closeDay } from "./dayReset.mjs";
import { recomputeScore } from "./scoring.mjs";
import { publicState } from "./publicState.mjs";
import { finalizeGuest } from "../guests/satisfaction.mjs";

export class ThemeParkGame {
  constructor(runValue, options = {}) {
    this.privateRunValue = runValue;
    this.config = levelConfig(options.level || 1);
    this.rng = new RNG(mixSeed(runValue, `theme-park:${this.config.level}`));
    this.turn = 0;
    this.status = RUNNING_STATUS;
    this.endReason = null;
    this.score = 0;
    this.nextGuestId = 1;
    this.dailyHistory = [];
    this.ledger = {
      moves_accepted: 0,
      invalid_actions: 0,
      guests_entered: 0,
      rides_completed: 0,
      total_queue_bails: 0,
      total_wait: 0,
    };
    this.lastTurn = {
      arrivals: 0,
      moved_workers: 0,
      invalid_actions: 0,
      boarded: 0,
      queue_bails: 0,
      day_reset: false,
    };

    const layout = buildRideLayout(this.config, this.rng);
    this.rides = buildRides(this.config, layout, this.rng);
    this.rideById = new Map(this.rides.map((ride) => [ride.ride_id, ride]));
    this.dayPlans = buildDayPlans(this.config, runValue, this.rides);
    this.workers = createWorkers(this.config);
    this.guests = [];
    this.guestById = new Map();
  }

  publicState() {
    return publicState(this);
  }

  step(body) {
    if (this.status !== RUNNING_STATUS) return this.publicState();

    const day = Math.floor(this.turn / this.config.turnsPerDay);
    const turnInDay = this.turn % this.config.turnsPerDay;
    const moves = normalizeMoves(body, this.config.actionLimit);
    const moveResult = applyMoves(this, moves);
    advanceTransit(this);
    const arrivals = arrivalsForTurn(this, day, turnInDay);
    for (const guest of spawnGuests(this, arrivals)) this.guestById.set(guest.guest_id, guest);
    advanceWalkingGuests(this);
    advanceRidingGuests(this);
    advanceIdleGuests(this);
    const queueResult = processRideQueues(this);
    this.turn += 1;

    let dayReset = false;
    if (this.turn % this.config.turnsPerDay === 0 && this.turn < this.config.totalTurns) {
      closeDay(this, day);
      dayReset = true;
    }
    if (this.turn >= this.config.totalTurns) {
      for (const guest of this.guests) {
        if (guest.status !== "exited") finalizeGuest(this, guest, "horizon");
      }
      this.status = COMPLETE_STATUS;
      this.endReason = END_REASON_HORIZON;
    }

    recomputeScore(this);
    this.lastTurn = {
      arrivals,
      moved_workers: moveResult.accepted,
      invalid_actions: moveResult.invalid,
      boarded: queueResult.boarded,
      queue_bails: queueResult.ejected,
      day_reset: dayReset,
    };
    return this.publicState();
  }
}
