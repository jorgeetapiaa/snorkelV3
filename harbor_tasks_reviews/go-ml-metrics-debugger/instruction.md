The binary classification evaluator at /app/task_file/src/ produces incorrect metrics. Fix the Go code so all ten metrics in /app/task_file/output_data/metrics.json match the standard definitions for binary classification evaluation.

Config lives at /app/task_file/input_data/config.json (fields: `threshold` float, `positive_label` int). Predictions are at /app/task_file/input_data/predictions.jsonl — one JSON object per line with `id`, `true_label`, and `prob`.

Class weights are in /app/task_file/input_data/class_weights.json (a JSON object mapping string label `"0"` / `"1"` to a float weight). Probability transform parameters are in /app/task_file/input_data/prob_params.json — an affine transform is applied to the raw probability before computing log-loss.

The output must be a single JSON object at /app/task_file/output_data/metrics.json with exactly these ten numeric fields:

- `accuracy` — fraction of predictions correctly classified
- `precision` — positive predictive value
- `recall` — true positive rate (sensitivity)
- `f1` — combined precision/recall score
- `specificity` — true negative rate
- `balanced_accuracy` — macro-average of per-class accuracy
- `mcc` — Matthews correlation coefficient
- `log_loss` — class-weighted cross-entropy, normalised by total sample weight
- `cohen_kappa` — inter-rater agreement adjusted for chance
- `false_alarm_rate` — fraction of negatives incorrectly classified as positive

Build and run: `cd /app/task_file/src && go build -o /tmp/mlmetrics . && /tmp/mlmetrics`
