import { displaySummary } from "./demand.mjs";

export function ledgerSummary(state) {
  return {
    ...state.ledger,
    active_plants: state.plants.length,
    display: displaySummary(state),
  };
}
