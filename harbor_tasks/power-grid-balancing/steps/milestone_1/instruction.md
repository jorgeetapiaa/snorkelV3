Write solver files in /app for the Node.js 24 ESM Power Grid Balancing simulator under /app/src. A seeded tournament is initialized before the solver is invoked with: node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json unchanged. You can use GET /state to inspect load and renewable forecasts, generator limits, and storage limits, then submit ONE strategy via POST /plan. The server scores hidden scenario realizations immediately, and later /plan calls return 409.

Public state includes level, seed, intervals, scenarios, score, status, end_reason, plan_submitted, load_forecast_mw, wind_forecast_mw, solar_forecast_mw, generators, storage, scoring, tournament, and server_info. The strategy payload is:

```json
{
  "strategy": {
    "reserve_margins": [0.12, 0.1],
    "weights": {
      "forecast_trust": 0.72,
      "renewable_priority": 28,
      "hydro_bias": 12,
      "gas_bias": 8,
      "thermal_bias": 4,
      "storage_charge_bias": 8,
      "storage_discharge_bias": 14,
      "reserve_bias": 18
    }
  }
}
```

Reserve margins must be between 0 and 0.5. Passing runs end with status complete and end_reason submitted_strategy.

For this milestone, implement /app/solver.mjs for level 1. It uses twelve dispatch intervals, ten hidden scenarios, and needs a score of at least 5200.
