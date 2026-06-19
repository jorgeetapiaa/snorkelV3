export function sellIfAtCamp(state, worker) {
  if (worker.x !== state.camp.x || worker.y !== state.camp.y || worker.loadUnits <= 0) return null;
  const gained = worker.loadValue * 100;
  state.score += gained;
  state.summary.soldUnits += worker.loadUnits;
  worker.soldUnits += worker.loadUnits;
  const sale = { worker_id: worker.id, units: worker.loadUnits, value: gained };
  worker.loadUnits = 0;
  worker.loadValue = 0;
  return sale;
}
