export function publicState(game, serverInfo) {
  return {
    level: game.level,
    seed: game.seed,
    grid_name: game.config.name,
    intervals: game.config.intervals,
    scenarios: game.config.scenarios,
    score: game.score,
    status: game.status,
    end_reason: game.end_reason,
    plan_submitted: game.plan_submitted,
    minimum_score: game.config.minimum_score,
    load_forecast_mw: game.config.load_forecast_mw,
    wind_forecast_mw: game.config.wind_forecast_mw,
    solar_forecast_mw: game.config.solar_forecast_mw,
    generators: game.config.generator_summary,
    storage: game.config.storage,
    scoring: game.config.scoring,
    last_strategy: game.last_strategy,
    tournament: game.tournament
      ? {
          status: game.tournament.status,
          end_reason: game.tournament.end_reason,
          score: game.tournament.score,
          cleared: game.tournament.cleared,
          failed: game.tournament.failed,
          total_shed_mw: game.tournament.total_shed_mw,
          scenarios: game.tournament.scenarios.map((scenario) => ({
            scenario: scenario.scenario,
            solved: scenario.solved,
            cleared_intervals: scenario.cleared_intervals,
            shed_mw: scenario.shed_mw,
            score: scenario.score,
            intervals: scenario.intervals,
          })),
        }
      : null,
    server_info: serverInfo(),
  };
}
