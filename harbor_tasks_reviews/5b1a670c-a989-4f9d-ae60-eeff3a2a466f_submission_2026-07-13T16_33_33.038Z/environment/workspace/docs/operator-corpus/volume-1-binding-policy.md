# Volume 1 binding policy

Archive version `2025.03`.

## Bulletin exclusions

Runs referenced by these bulletin codes in the shift log are excluded.

| Code | Reason |
| --- | --- |
| `BP-5102` | Cable snap fault |
| `BP-7001` | Angle encoder saturation fault |
| `BP-7102` | Late shift pressure fault |
| `BP-7202` | Archive swing drift fault |
| `BP-7301` | Archive cable calibration drift |

Excluded rows use `calibration_source` `excluded` and `trim_points` zero.

When a shift log row carries `bulletin_code` matching a code in the exclusion table above, mark the run excluded and copy the code to `exclusion_code`.

## Draft bulletin codes logged but not binding

These codes may appear in the shift log for traceability. They do not exclude a run unless listed in the bulletin exclusions table above.

| Code | Status |
| --- | --- |
| `BP-5200` | Logged draft only. Keep the run included |
| `BP-5300` | Logged draft only. Keep the run included |

## Default calibration

When a run is included and volume 2 does not override calibration, use `shift_header`.

Cable sag defaults for `shift_header`

| cable_pack | cable_sag_rad |
| --- | --- |
| `steel` | `0.12` |
| `nylon` | `0.31` |

## Volume 3 drafts

Legacy trim tables in volume 3 are rejected. Record `volume-3-legacy-trim-table` in `rejected_notes` when those tables are skipped.

Draft bulletin codes in volume 3 are also rejected. Record `volume-3-draft-bulletin-codes` in `rejected_notes` when those codes are skipped.

## generated_at

Set `generated_at` to midnight UTC on the newest `logged_at` date across the full shift log. Count excluded rows when finding the newest date.
