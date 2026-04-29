export function scoreForState(state) {
  return Math.max(0, Math.round(state.ledger.sales_value));
}
