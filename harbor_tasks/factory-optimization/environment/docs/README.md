# Factory Optimization Simulator

This repository contains a small HTTP simulator for a 24 hour factory planning game. A run exposes a seeded catalog of resources, machines, and final products, then accepts one production plan with hourly rates for every node.

The simulator is intentionally deterministic for a given level and seed. Runtime state is held in memory by the server process, and logs are written under the configured runtime directory.
