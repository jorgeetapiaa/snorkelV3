# Hospital Triage Simulator

This repository contains a small HTTP simulator for evaluating deterministic emergency-department triage strategy plans. A seeded run exposes the condition catalog, clinicians, treatment rooms, imaging bays, trauma bays, triage desk, and scoring rules, then scores one submitted strategy against hidden patient surges.

The simulator is deterministic for a given level and seed. Runtime logs are diagnostic and the HTTP responses are the authoritative state.
