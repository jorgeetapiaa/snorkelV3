# Minesweeper Score Simulator

This repository contains a small HTTP simulator for evaluating deterministic Minesweeper strategy plans. A seeded run exposes board dimensions, allowed cells, and scoring rules, then scores one submitted strategy across hidden generated boards.

The simulator is deterministic for a given level and seed. Runtime logs are diagnostic and the HTTP responses are the authoritative state.
