Task identity f3a8d91c02.

The dpalloc C++ CLI in /app builds and exposes ingest, optimize, and export, but optimize-budget output diverges from the expected allocation behavior when evaluated against arbitrary well-formed corpora. Restore correct optimization logic in /app/src/ without changing CLI verbs or JSON schema field names.

Read /app/docs/cli-reference.md for command usage. Input manifests live under /app/data/: privacy_budget_registry.json, query_workloads.json, dataset_sensitivity.json, utility_requirements.json, regulatory_policy.json, composition_rules.json, and allocation_policy.json.

optimize-budget must accept ISO 8601 UTC values for --sim-clock and --generated-at and echo them verbatim into the report JSON. Every output field must come from the input manifests, not hardcoded workload, query, or dataset identifiers. For identical corpus paths, --sim-clock, and --generated-at, reports must be byte-identical regardless of manifest file ordering.

Effective epsilon for a query equals allocated epsilon multiplied by the dataset sensitivity multiplier, rounded to epsilon_precision from allocation_policy.json. For a composition group, sequential mode uses the sum of member effective epsilons and parallel mode uses the maximum; round each group cost to epsilon_precision. To build dataset cumulative cost, add each group cost on that dataset and round to epsilon_precision after every addition. Total composed cost is the sum of those per-dataset totals, again rounded to epsilon_precision. Total composed cost must stay at or below total_epsilon_budget minus reserve_epsilon for the accounting period.

Start each query at min_epsilon from utility_requirements.json, clamped by any query-level regulatory cap. allocatable_budget is total_epsilon_budget minus reserve_epsilon for the period, rounded to epsilon_precision. Then repeatedly raise allocations in steps of allocation_step while total composed cost stays within allocatable_budget. Each pass collects every query still below its target or cap, ranks them by descending utility_weight divided by sensitivity multiplier with ascending query_id as tie-break, and attempts every candidate in that order before starting the next pass. Stop increasing a query once it reaches target_epsilon or its cap.

Utility contribution is zero when allocated epsilon is below min_epsilon, otherwise utility_weight times min(1, allocated over target), rounded to utility_precision. Workload allocation_status is satisfied when achieved utility meets min_total_utility from workload_floors.

allocation_summary.reserve_remaining equals total_epsilon_budget minus total_composed_cost for the period, rounded to epsilon_precision. coverage_total and coverage_evaluated both equal the number of query allocation rows. Sort query_allocations by query_id, workload_allocations by workload_id, composition_ledger by composition_group_id, regulatory_checks by scope then scope_id, and every evidence array lexicographically ascending. Attestation witness_hash is the SHA-256 hex digest of canonical JSON with keys in this order: coverage_evaluated, coverage_total, generated_at, sim_clock.

Each query_allocations entry must include evidence tokens dataset:, effective:, epsilon:, group:, mode:, status:, and utility: with four decimal places on numeric values.

The implementation must handle any well-formed corpus, including alternate corpora and shuffled manifest ordering.
