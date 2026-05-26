# Power Grid Balancing Simulator

This repository contains a small HTTP simulator for evaluating deterministic power dispatch strategies under renewable forecast uncertainty. A seeded run exposes public load and renewable forecasts plus generator and storage limits, then scores one submitted strategy against hidden scenario realizations.

The simulator is deterministic for a given level and seed. Runtime logs are diagnostic and the HTTP responses are the authoritative state.
