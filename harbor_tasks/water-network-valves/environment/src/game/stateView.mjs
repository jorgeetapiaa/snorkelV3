export function publicState(game, serverInfo) {
  return {
    level: game.level,
    seed: game.seed,
    network_name: game.config.name,
    intervals: game.config.intervals,
    scenarios: game.config.scenarios,
    score: game.score,
    status: game.status,
    end_reason: game.end_reason,
    plan_submitted: game.plan_submitted,
    minimum_score: game.config.minimum_score,
    demand_forecast_gpm: game.config.demand_forecast_gpm,
    intake_forecast_gpm: game.config.intake_forecast_gpm,
    recycle_forecast_gpm: game.config.recycle_forecast_gpm,
    pumps: game.config.pump_summary,
    valves: game.config.valve_summary,
    tank: game.config.tank,
    pressure: game.config.pressure,
    scoring: game.config.scoring,
    last_strategy: game.last_strategy,
    tournament: game.tournament
      ? {
          status: game.tournament.status,
          end_reason: game.tournament.end_reason,
          score: game.tournament.score,
          cleared: game.tournament.cleared,
          failed: game.tournament.failed,
          total_shortfall_gpm: game.tournament.total_shortfall_gpm,
          total_pressure_failures: game.tournament.total_pressure_failures,
          scenarios: game.tournament.scenarios.map((scenario) => ({
            scenario: scenario.scenario,
            solved: scenario.solved,
            cleared_intervals: scenario.cleared_intervals,
            shortfall_gpm: scenario.shortfall_gpm,
            pressure_failures: scenario.pressure_failures,
            score: scenario.score,
            intervals: scenario.intervals,
          })),
        }
      : null,
    server_info: serverInfo(),
  };
}
