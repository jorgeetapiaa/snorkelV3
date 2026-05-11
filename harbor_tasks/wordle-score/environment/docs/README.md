# Wordle Score Simulator

This repository contains a small HTTP simulator for evaluating deterministic Wordle strategy plans. A seeded run exposes a public answer list and allowed guesses, then scores one submitted strategy against hidden tournament words.

The simulator is deterministic for a given level and seed. Runtime logs are diagnostic and the HTTP responses are the authoritative state.
