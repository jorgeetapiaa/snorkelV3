# Volume 2 scoped exceptions

Apply after volume 1 defaults.

## Trim points

Leading profile rows to drop before swing analysis. Value is an integer count, not a list of indices.

| run_id | trim_points |
| --- | --- |
| `run-bp-0312` | `8` |
| `run-bp-0528` | `106` |
| `run-bp-0610` | `4` |
| `run-bp-0718` | `6` |
| `run-bp-0820` | `2` |
| `run-bp-0901` | `3` |

## Handbook cable sag override

| run_id | calibration_source |
| --- | --- |
| `run-bp-0408` | `handbook_cable_sag_override` |

When `handbook_cable_sag_override` applies, use cable sag `0.39` rad regardless of cable pack.

## Reinstatement rule

Volume 3 trim suggestions apply only when this volume explicitly reinstates them.

| run_id | trim_points |
| --- | --- |
| `run-bp-0811` | `6` |

Volume 3 lists `12` for `run-bp-0811`. Use the reinstated value `6` here.
