# Water Network Valves Simulator

This repository contains a small HTTP simulator for evaluating deterministic pump and valve strategies on a municipal water network. A seeded run exposes public demand and intake forecasts, then scores one submitted strategy against hidden scenario realizations.

The simulator is deterministic for a given level and seed. Runtime logs are diagnostic and the HTTP responses are the authoritative state.
