# Decision Rules

The recommendation preview service is intentionally explainable. It calculates a score using current inspection data and recent operational context, then chooses one of the user-visible actions.

## Main signals

- High varroa count increases risk and can recommend mite treatment.
- Queen not seen plus poor brood pattern or supersedure/emergency cells recommends queen check.
- Low stores recommends feeding, especially during dearth or rain lock-in.
- Suspected serious disease signs can force urgent inspection.
- Recent pesticide events within the apiary radius can hold pollination hives.

## Actions

- `routine-monitor`
- `feed-and-monitor`
- `mite-treatment-needed`
- `queen-check-needed`
- `hold-from-pollination`
- `urgent-inspection`
