export function computeScore(state) {
  const total = state.cats.reduce((acc, cat) => acc + (cat.dead ? 0 : Math.max(0, cat.power)), 0);
  return Math.max(0, Math.round(total));
}

export function ledgerSummary(state) {
  return {
    total_score: computeScore(state),
    cat_powers: state.cats.map((cat) => ({ cat_id: cat.id, power: cat.power, state: cat.state })),
    arrivals: [...(state.arrivalOrder ?? [])],
    arrival_bonuses: [...(state.arrivalBonuses ?? [])],
    deaths: state.cats.filter((cat) => cat.dead).map((cat) => cat.id),
    floors_destroyed: state.totals?.floors_destroyed ?? 0,
    buildings_destroyed: state.totals?.buildings_destroyed ?? 0,
    powerplants_used: state.totals?.powerplants_used ?? 0,
  };
}
