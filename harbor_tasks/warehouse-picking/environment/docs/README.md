# Warehouse Picking Simulator

This repository contains a small HTTP simulator for evaluating deterministic warehouse picking strategy plans. A seeded run exposes the warehouse layout, robots, shelves, packing stations, charging docks, and scoring rules, then scores one submitted strategy against hidden order waves.

The simulator is deterministic for a given level and seed. Runtime logs are diagnostic and the HTTP responses are the authoritative state.
