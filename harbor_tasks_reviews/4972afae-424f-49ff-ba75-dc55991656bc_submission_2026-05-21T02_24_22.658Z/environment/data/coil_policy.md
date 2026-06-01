PETAL Coil-Batch Policy
=======================

Per-shard coil-batch assignment for the run captured in sdf/.
Each shard consumes a distinct coil-batch slice of the input mix;
the slices were sized to keep the per-shard coil throughput close to
the per-coil reference rate, but the slice sizes themselves vary,
which means the per-shard pcode-residual norms vary between shards.

shard  coil_batch_id  approx_throughput_factor
-----  -------------  ------------------------
    0              3     0.676
    1             10     1.071
    2              6     0.940
    3              2     0.650
    4              9     1.386
    5              5     0.837
    6              1     0.872
    7              8     0.593
    8              4     1.242
    9              0     0.995
   10              7     1.486
   11              3     0.727
   12             10     1.225
   13              6     1.119
   14              2     0.647
   15              9     0.824

Throughput factor is the reference-rate-normalized coil throughput as observed
during the warmup window. Downstream tooling that compares per-shard residual
norms should account for this factor when forming a same-distribution baseline.