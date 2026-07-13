# Method handbook

## Peak swing angle

After applying `trim_points`, take the median `theta_rad` of the last fifteen rows. When fewer than fifteen rows remain, use every remaining row.

## Signal to noise

After applying `trim_points`, estimate `snr_rad` as the maximum `theta_rad` minus the median of the first twenty rows of the trimmed profile. Use the post-trim series for both the maximum and the floor median.

When method `edge_peak` applies, set `peak_angle_rad` to the maximum `theta_rad` after trim. All other methods use the tail median rule above.

Report `plateau_points` as the count of post-trim tail rows used for plateau range (fifteen or fewer). That count does not change when peak swing angle uses the maximum instead of the tail median.

## Peak stability

Compute the range of the last fifteen `theta_rad` values after trim when at least fifteen rows remain. When fewer than fifteen rows remain, treat the plateau as unstable.

## Profile metric order

For every included run, read `trim_points` from run decisions, drop that many leading profile rows, then compute `snr_rad`, peak stability, peak swing angle, and muzzle energy on the remaining rows only.

## Method selection order

Apply these checks in order. Do not skip ahead.

1. When `calibration_source` is `handbook_cable_sag_override`, use method `handbook_cable_sag_override`.
2. When `snr_rad` is below `2.35`, use `edge_peak`.
3. When at least fifteen post-trim rows exist and the plateau range is below `0.28` rad, use `ballistic_fit`.
4. Otherwise use `swing_only`.

## Cable sag

| calibration_source | cable_pack | cable_sag_rad |
| --- | --- | --- |
| `shift_header` | `steel` | `0.12` |
| `shift_header` | `nylon` | `0.31` |
| `handbook_cable_sag_override` | any | `0.39` |

Effective peak angle starts as `peak_angle_rad - cable_sag_rad`.

## Steel chamber stress factor

When `cable_pack` is `steel` and `chamber_pressure_kpa` is strictly below `22.0`, multiply the effective peak angle by `1.04` before the energy relation. Nylon packs never apply this factor. When the pressure is `22.0` or higher, the factor is `1.0` for steel as well.

## Chamber air density factor

| chamber_pressure_kpa | air_density_kg_m3 |
| --- | --- |
| `21.5` | `997.9` |
| `22.0` | `997.8` |
| `22.5` | `997.6` |
| `23.0` | `997.4` |
| `24.0` | `997.0` |

Interpolate linearly between table entries when needed. When pressure lies below the lowest table entry or above the highest, extrapolate using the slope of the nearest two table entries.

## Cable stretch multiplier

| cable_pack | cable stretch multiplier |
| --- | --- |
| `steel` | `1.0` |
| `nylon` | `cos(95 degrees)` |

## Muzzle energy

Use the ballistic pendulum energy relation with effective peak angle in rad and bob mass in kg.

`muzzle_energy_j = effective_theta_rad * air_density_kg_m3 * 9.80665 * bob_mass_kg / (1750 * stretch_multiplier)`

Round `peak_angle_rad` to three decimals only when writing profile-analysis JSON. Compute `muzzle_energy_j` from the unrounded effective peak angle after cable sag and steel stress. Round `muzzle_energy_j` to four decimals and `snr_rad` to two decimals.
