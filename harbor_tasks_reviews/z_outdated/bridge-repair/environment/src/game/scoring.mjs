export function turnHealthValue(bridge) {
  const base = bridge.quality * 12;
  const lowPenalty = bridge.quality < 45 ? (45 - bridge.quality) * 12 : 0;
  const severePenalty = bridge.quality < 28 ? (28 - bridge.quality) * 16 : 0;
  return Math.round(base - lowPenalty - severePenalty);
}

export function scoreTurn(game) {
  return game.bridges.reduce((total, bridge) => total + turnHealthValue(bridge), 0);
}

export function computeLedger(game) {
  const inspections = game.bridges.filter((bridge) => bridge.lastInspection).length;
  const repairStarts = game.materials.filter((material) => material.consumed).length;
  const completedRepairs = game.bridges.reduce((total, bridge) => total + bridge.completedRepairs, 0);
  return {
    inspections,
    repair_starts: repairStarts,
    completed_repairs: completedRepairs,
    materials_remaining: game.materials.filter((material) => !material.consumed).length,
  };
}

export function computeScore(game) {
  return Math.round(game.scoreAccum);
}
