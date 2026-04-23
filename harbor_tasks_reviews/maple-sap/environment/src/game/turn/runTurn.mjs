import { normalizeTurnActions } from "../actions/parseAction.mjs";
import { applyPrimitive } from "../actions/applyPrimitive.mjs";
import { sellIfAtCamp } from "../actions/selling.mjs";
import { fillBuckets } from "./fillBuckets.mjs";

export function runTurn(state, body) {
  const actions = normalizeTurnActions(body, state.workers);
  const events = [];
  for (const worker of state.workers) {
    for (const action of actions.get(worker.id)) {
      events.push(applyPrimitive(state, worker, action));
    }
    const sale = sellIfAtCamp(state, worker);
    if (sale) events.push({ worker_id: worker.id, action: "AUTO_SELL", ok: true, sale });
  }
  const filled = fillBuckets(state);
  state.turn += 1;
  if (state.turn >= state.config.turnLimit) {
    state.status = "complete";
    state.endReason = "horizon";
  }
  state.lastTurn = { turn: state.turn, filled_buckets: filled, events: events.slice(-80) };
}
