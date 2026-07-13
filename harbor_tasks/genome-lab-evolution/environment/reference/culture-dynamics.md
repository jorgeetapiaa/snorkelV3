# Culture dynamics reference

An online culture program contains 18 assays. Each assay reports four nonnegative integer signals, and each response has one corresponding signal.

| Response | Corresponding assay signal |
| --- | --- |
| folding | protein_misfolding |
| barrier | membrane_leak |
| immune | foreign_dna |
| dormancy | atp_debt |

The current assay is resolved after an affordable edit is applied. Let primary be the signal corresponding to the selected response, total be the sum of all four signals, and level be the selected response's adaptation level after the edit.

burden = 2 × total + max(signal)

shield = 4 + mode bonus + commitment × (1 + level) + 2 × primary + floor((total - primary) / 3) + level × primary

The mode bonus is 6 for contain, 2 for sample, and 0 for propagate. Damage is max(0, burden - shield). Integrity loses damage, then recovers 2 points up to 100 only when contain took zero damage. Population loses ceil(damage / 2). A culture collapses when integrity, population, or diversity reaches zero.

## Stores and modes

Every generation adds two energy after commitment is paid. contain then spends one more energy, sample makes no further energy change, and propagate adds five more energy. Energy is clamped from 0 through 14. The commitment maximum in each observation is min(4, current energy).

sample removes one population, adds two diversity up to 100, and gains 2 plus the count of assay signals at least 3 as evidence. propagate adds eight population and five extra energy, but removes three diversity. contain has no direct population or diversity change. Any generation taking at least 8 damage removes another two diversity.

An edit raises one adaptation by one level. Its evidence cost is 5 + 2 × the current level of that adaptation. Evidence not spent on an edit remains available.

## Scoring

Each resolved generation starts at 30 points. Selecting a response whose corresponding signal is tied for the assay maximum adds 10 points. sample adds 6 points and propagate adds 4 points. Twice the damage is subtracted. A zero-damage generation adds another 4 points.

The cumulative score never includes unpublished program identity or future assays. The published broad score floor is 560 points after all generations complete without collapse. This leaves room for different control policies, but repeated mismatched responses or ignoring energy, evidence, and diversity generally falls short.
