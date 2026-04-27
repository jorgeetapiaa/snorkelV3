# Classification Tree and Fuel Load Formulas

## Fuel model classification

Apply these rules top-to-bottom and take the first match for each plot:

1. `canopy_cover_pct >= 50` AND (`shrub_cover_pct >= 30` OR `grass_cover_pct >= 30`) → `TU5`
2. `canopy_cover_pct >= 50` → `TL3`
3. `shrub_cover_pct >= 40` AND `shrub_height_m >= 2.0` → `SH5`
4. `shrub_cover_pct >= 40` → `SH2`
5. `grass_cover_pct >= 50` AND `grass_height_m >= 0.5` → `GR2`
6. `grass_cover_pct >= 50` → `GR1`
7. otherwise → `TL1`

## Per-plot fuel loads (tons/acre)

```
load_1hr        = 0.02  * litter_depth_cm + 0.001 * cwd_1hr_count
load_10hr       = 0.025 * cwd_10hr_count
load_100hr      = 0.15  * cwd_100hr_count
load_1000hr     = 1.2   * cwd_1000hr_count
load_live_herb  = 0.0004 * grass_cover_pct * grass_height_m
load_live_woody = 0.0015 * shrub_cover_pct * shrub_height_m
```
