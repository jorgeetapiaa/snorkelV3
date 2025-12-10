# Task Environment Layout

- `/app/data`: Provided telemetry and policy/baseline inputs. Do not modify in your solution.
- `/app/src`: Place your detector code here. A stub `detect_resource_abuse.py` is provided.
- `/app/output`: Write your outputs here (`resource_abuse_report.json`, `alert.txt`).
- `run_detector.sh`: Convenience entrypoint to run `python3 /app/src/detect_resource_abuse.py`.
- `requirements.txt`: Minimal pinned tools baked into the image (ruff==0.7.0 for linting).
