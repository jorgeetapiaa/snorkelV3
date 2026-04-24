export function summarizeState(state) {
  return {
    level: state.level,
    turn: state.turn,
    score: state.score,
    status: state.status,
    end_reason: state.end_reason,
    guests_in_park: state.park?.guests_in_park ?? 0,
    workers_in_transit: state.workers_summary?.in_transit ?? 0,
  };
}
