function batteryView(battery) {
  return {
    id: battery.id,
    shot: battery.shot,
    power: battery.power,
    accuracy: battery.accuracy,
    crew_cost: battery.crew_cost,
  };
}

function shipView(ship) {
  return {
    slot: ship.slot,
    id: ship.id,
    name: ship.name,
    rate: ship.rate,
    specialty: ship.specialty,
    level: ship.level,
    hull: ship.hull,
    max_hull: ship.max_hull,
    crew: ship.crew,
    max_crew: ship.max_crew,
    sunk: ship.sunk,
    stats: { ...ship.stats },
    batteries: ship.batteries.map(batteryView),
  };
}

export function publicState(game, serverInfo) {
  const run = game.run;
  return {
    level: game.level,
    seed: game.seed,
    fleet_name: run.cfg.name,
    duels_total: run.cfg.opponents,
    duel: run.wave + (run.status === "complete" ? 0 : 1),
    status: run.status,
    end_reason: run.end_reason,
    score: run.score,
    minimum_score: run.cfg.minimum_score,
    scoring: run.cfg.scoring,
    enemies_defeated: run.defeated_count,
    pending: run.pending,
    active: run.active,
    gage: run.gage,
    squadron: run.squadron.map(shipView),
    enemy: run.opponent ? shipView(run.opponent) : null,
    server_info: serverInfo(),
  };
}
