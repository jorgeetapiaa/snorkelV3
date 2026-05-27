Write solver files in /app for the Node.js 24 ESM Water Network Valves simulator under /app/src. A seeded tournament is initialized before the solver is invoked with: node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json unchanged. You can use GET /state to inspect demand and intake forecasts, pump limits, valve limits, and tank limits, then submit ONE strategy via POST /plan. The server scores hidden scenario realizations immediately, and later /plan calls return 409.

Public state includes level, seed, intervals, scenarios, score, status, end_reason, plan_submitted, demand_forecast_gpm, intake_forecast_gpm, recycle_forecast_gpm, pumps, valves, tank, pressure, scoring, tournament, and server_info. The strategy payload is:

```json
{
  "strategy": {
    "pressure_margins": [0.12, 0.1],
    "weights": {
      "forecast_trust": 0.72,
      "intake_priority": 28,
      "primary_pump_bias": 12,
      "booster_pump_bias": 8,
      "backup_pump_bias": 4,
      "tank_fill_bias": 8,
      "tank_drain_bias": 14,
      "valve_balance": 22,
      "pressure_guard": 18
    }
  }
}
```

Pressure margins must be between 0 and 0.5. Passing runs end with status complete and end_reason submitted_strategy.

For this milestone, implement /app/solver.mjs for level 1. It uses twelve dispatch intervals, ten hidden scenarios, and needs a score of at least 5100.
