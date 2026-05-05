import { SCORING_RULES } from "../levels.mjs";
import {
  buildOccupancy,
  buildShipState,
  totalHits,
  untouchedShipCells,
} from "./ledger.mjs";
import { nextShot, pushHuntFollowups } from "./shooting.mjs";

function recordShot(state, coord, source) {
  const [r, c] = coord;
  const key = `${r},${c}`;
  state.alreadyShot.add(key);
  const ship = state.occupancy.get(key);
  let hit = false;
  let sank = false;
  if (ship) {
    ship.hits += 1;
    hit = true;
    if (ship.hits >= ship.length) {
      ship.sunk = true;
      ship.sunk_round = state.shots_resolved + 1;
      state.huntQueue.length = 0;
      sank = true;
    } else {
      pushHuntFollowups(state, r, c);
    }
  }
  state.events.push({
    kind: "shot",
    round: state.shots_resolved + 1,
    coord: [r, c],
    source,
    hit,
    sank,
    ship_id: ship ? ship.ship_id : null,
  });
}

export function applyPlan(state, plan) {
  state.shipStates = buildShipState(plan.placements);
  state.occupancy = buildOccupancy(state.shipStates);
  state.alreadyShot = new Set();
  state.huntQueue = [];
  state.shotCursor = 0;
  state.shots_resolved = 0;
  state.events = [];

  let untouchedRoundTotal = 0;
  while (state.shots_resolved < state.horizon_shots) {
    untouchedRoundTotal += untouchedShipCells(state.shipStates) * SCORING_RULES.untouched_cell_bonus_per_round;
    const next = nextShot(state);
    if (!next) break;
    recordShot(state, next.coord, next.source);
    state.shots_resolved += 1;
  }

  state.score_breakdown = {
    untouched_round_total: untouchedRoundTotal,
    hits: totalHits(state.shipStates),
    sinks: state.shipStates.filter((s) => s.sunk).length,
    alive: state.shipStates.filter((s) => !s.sunk).length,
    horizon_shots: state.horizon_shots,
  };
  state.status = "complete";
  state.end_reason = "horizon";
  state.plan_submitted = true;
  state.plan_meta = {
    placement_count: plan.placements.length,
  };
  return state;
}
