import { clone } from "../util/clone.mjs";
import { HUNT_PRIORITY, SCORING_RULES } from "./levels.mjs";
import { ledgerSummary } from "./mechanics/ledger.mjs";
import { computeScore } from "./scoring.mjs";

function placementSnapshot(ship) {
  return {
    ship_id: ship.ship_id,
    length: ship.length,
    cells: ship.cells.map((c) => [...c]),
    hits: ship.hits,
    sunk: ship.sunk,
    sunk_round: ship.sunk_round,
  };
}

export function publicState(state, serverInfo) {
  return {
    level: state.level,
    seed: state.seed,
    score: computeScore(state),
    status: state.status,
    end_reason: state.end_reason,
    plan_submitted: !!state.plan_submitted,
    board: { width: state.width, height: state.height },
    fleet: clone(state.fleet),
    shot_plan: {
      base_sequence: state.baseSequence.map((c) => [...c]),
      heatmap: state.heatmap.map((row) => [...row]),
      horizon_shots: state.horizon_shots,
      hunt_followup_count: state.hunt_followup_count,
      hunt_priority: [...HUNT_PRIORITY],
    },
    placements: state.shipStates ? state.shipStates.map(placementSnapshot) : null,
    rules: {
      hit_penalty: SCORING_RULES.hit_penalty,
      sink_penalty: SCORING_RULES.sink_penalty,
      alive_ship_bonus: SCORING_RULES.alive_ship_bonus,
      untouched_cell_bonus_per_round: SCORING_RULES.untouched_cell_bonus_per_round,
    },
    ledger: state.plan_submitted ? ledgerSummary(state) : null,
    events: clone(state.events ?? []),
    server_info: serverInfo ? serverInfo() : null,
  };
}
