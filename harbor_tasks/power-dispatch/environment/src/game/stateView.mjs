function generatorView(generator) {
  const view = {
    id: generator.id,
    label: generator.label,
    kind: generator.kind,
    capacity: generator.capacity,
    cost: generator.cost,
    ramp_up: generator.ramp_up,
    init_output: generator.init_output,
  };
  if (generator.kind === "renewable") {
    view.availability = generator.availability;
  }
  return view;
}

export function publicState(game, serverInfo) {
  const cfg = game.config;
  return {
    level: game.level,
    seed: game.seed,
    grid_name: cfg.name,
    horizon_hours: cfg.horizon_hours,
    score: game.score,
    status: game.status,
    end_reason: game.end_reason,
    plan_submitted: game.plan_submitted,
    minimum_score: cfg.minimum_score,
    energy_price: cfg.energy_price,
    voll: cfg.voll,
    spill_cost: cfg.spill_cost,
    demand: cfg.demand,
    generators: cfg.generators.map(generatorView),
    economics: game.economics,
    server_info: serverInfo(),
  };
}
