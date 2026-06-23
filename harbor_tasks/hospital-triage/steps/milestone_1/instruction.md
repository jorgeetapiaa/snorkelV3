Write solver files in /app for the Node.js ESM emergency-department triage simulator under /app/src. A seeded tournament is initialized before the solver is invoked as: node /app/solver.mjs <base_url>. The same base URL is also exported in the TASK_BASE_URL environment variable, so read the URL from the first command-line argument and fall back to TASK_BASE_URL. Leave /app/src and /app/package.json unchanged. You can use GET /state to inspect the condition catalog, clinicians, treatment rooms, imaging bays, trauma bays, triage desk, and scoring rules, then submit ONE strategy via POST /plan. The server scores the hidden patient surges immediately, and later /plan calls return 409.

Public state includes level, seed, conditions, condition_summary, clinicians, treatment_rooms, imaging_bays, trauma_bays, triage_desk, patient_surge_count, patient_count, score, status, end_reason, plan_submitted, minimum_score, allowed_departments, scoring, last_strategy, tournament, and server_info. The strategy payload is:

```json
{
  "strategy": {
    "department_priority": ["resus", "majors", "minors", "peds"],
    "clinician_assignments": {
      "physician": "treat_first",
      "specialist": "stabilize_first",
      "nurse": "critical_first"
    },
    "weights": {
      "deterioration_penalty": 30,
      "imaging_backlog_penalty": 24,
      "ambulance_bonus": 20,
      "critical_bonus": 30,
      "treatment_bonus": 14
    },
    "rotation_batch_size": 2
  }
}
```

Department names must be in allowed_departments. Each clinician_assignments value maps a clinician profile (physician, specialist, or nurse) to one of the modes treat_first, diagnose_first, critical_first, stabilize_first, balanced, or rotation_first. A patient only earns its bonuses when a clinician reaches it before its stability deadline, and critical or trauma patients that are reached too late deteriorate and incur heavy penalties. Passing runs end with status complete and end_reason submitted_strategy.

For this milestone, implement /app/solver.mjs for level 1. It is a morning shift with 3 clinicians, 10 conditions, and steady patient surges, and needs a score of at least 4200. The sample plan at /app/examples/minimal-plan.json is only a format illustration; it does not clear the bar and submitting it unchanged is rejected, so inspect the state and tune and submit your own strategy.
