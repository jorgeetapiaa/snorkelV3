The reliability team needs a cross-region queue drain plan for the candidates in `/app/task_file/input_data/queue_shards.json`, using the historical incident replay conditions in `/app/task_file/input_data/incident_replays.json` and the operating limits in `/app/task_file/input_data/drain_limits.json`. Write the plan to `/app/task_file/output_data/drain_plan.json` as a JSON object with an `items` array and a `summary` object.

Each element of `items` corresponds to one shard from the input and describes how it should be drained. The `summary` object captures aggregate budget usage and the projected score. The scorer at `/app/task_file/scripts/model.py` evaluates the output against the replay scenarios and reports a `total_score` together with sub-scores for resilience, latency, and efficiency. You may run it directly with `python /app/task_file/scripts/model.py /app/task_file/input_data /app/task_file/output_data` after writing the output; it also validates that the plan satisfies the operating constraints in the input files.

Test scoring is stricter than model.py — build in margin.

Do not modify any input files or model.py.
