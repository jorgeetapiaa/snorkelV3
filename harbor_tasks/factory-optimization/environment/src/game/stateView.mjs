export function publicState(game, serverInfo) {
  return {
    level: game.level,
    seed: game.seed,
    factory_name: game.config.name,
    horizon_hours: game.config.horizon_hours,
    score: game.score,
    status: game.status,
    end_reason: game.end_reason,
    plan_submitted: game.plan_submitted,
    minimum_net_24h: game.config.minimum_net_24h,
    catalog: {
      resources: game.config.resources,
      machines: game.config.machines,
      products: game.config.products,
    },
    last_plan: game.last_plan,
    economics: game.economics,
    server_info: serverInfo(),
  };
}
