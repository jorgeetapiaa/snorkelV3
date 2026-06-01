PETAL-fabric diagnostic corpus
==============================

Contents:
  sdf/shard_NN.sdf                  per-shard binary diagnostic stream (see petal_layout.txt)
  state_fingerprints/shard_NN.csv   per-shard scalar state-fingerprint norm, per-step
  petal_layout.txt                  binary layout for the sdf/ files
  coil_policy.md                    per-shard coil-batch policy and throughput factors
  coil_rate.csv                     run-time coil rate schedule (per-step)
  contention_log.csv                operator log of resource-contention events
  sensitivity.csv                   pcode kernel-sensitivity index reference
  shard_config.json                 operator's record of pcode-to-coil pairings

All artifacts are read-only telemetry collected during the run.
