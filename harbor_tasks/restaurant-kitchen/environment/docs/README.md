# Restaurant Kitchen Simulator

This repository contains a small HTTP simulator for evaluating deterministic kitchen scheduling strategy plans. A seeded run exposes the menu, cooks, prep stations, ovens, expedite window, and scoring rules, then scores one submitted strategy against hidden delivery rushes.

The simulator is deterministic for a given level and seed. Runtime logs are diagnostic and the HTTP responses are the authoritative state.
