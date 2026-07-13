# Validation rubric

Numeric tolerances for profile analysis and physics conclusion checks.

| Field | Tolerance |
| --- | --- |
| `peak_angle_rad` | ±0.08 rad |
| `muzzle_energy_j` | ±0.0035 J |
| `snr_rad` | ±0.15 rad |
| `heavy_bob_mean_energy` | ±0.0035 J |
| `light_bob_mean_energy` | ±0.0035 J |

Direction uses a 0.0025 J gap threshold between heavy bob and light bob means.

Hypothesis `H-bp-uniform-energy` expects every included heavy bob run to use `ballistic_fit` and stay within 0.0035 J of the heavy bob mean.
