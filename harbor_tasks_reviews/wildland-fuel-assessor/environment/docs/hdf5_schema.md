# HDF5 Output Schema

## /app/output/plot_surveys.h5

Contains a single top-level group `/plots` holding one 1-D dataset per plot
field. All datasets have length 50 and share the same index ordering, sorted by
`plot_id` ascending.

- `plot_id` — variable-length ASCII strings.
- Float64 datasets: `longitude`, `latitude`, `elevation_m`, `slope_pct`,
  `canopy_cover_pct`, `canopy_height_m`, `canopy_base_height_m`,
  `shrub_cover_pct`, `shrub_height_m`, `grass_cover_pct`, `grass_height_m`,
  `litter_depth_cm`, `duff_depth_cm`.
- Int64 datasets: `cwd_1hr_count`, `cwd_10hr_count`, `cwd_100hr_count`,
  `cwd_1000hr_count`.

## /app/output/fuel_models.h5

Contains a single top-level group `/fuel_models` with one subgroup per FBFM id:
`GR1`, `GR2`, `GR3`, `GR4`, `SH1`, `SH2`, `SH5`, `SH7`, `TU1`, `TU3`, `TU5`,
`TL1`, `TL3`. Each subgroup carries every field of the source JSON as a scalar
HDF5 attribute named identically to the JSON key (`fuel_model_id`,
`fuel_bed_depth_ft`, `moisture_of_extinction_pct`, `load_1hr_ton_ac`,
`load_10hr_ton_ac`, `load_100hr_ton_ac`, `load_live_herbaceous_ton_ac`,
`load_live_woody_ton_ac`, `sav_1hr`, `sav_live_herbaceous`, `sav_live_woody`,
`heat_content_btu_lb`, `total_mineral_pct`, `effective_mineral_pct`,
`particle_density_lb_ft3`).
