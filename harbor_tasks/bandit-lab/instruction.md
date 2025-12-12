# Hierarchical Contextual Multi-Armed Bandit Framework

You need to build a sophisticated bandit framework that combines multiple reinforcement learning algorithms with hierarchical arm structures, temporal dynamics, and budget constraints. The system must be implemented in a single Python file at `/app/bandit_framework/bandit.py` and produce specific output files.

## Background

You are building an adaptive resource allocation system for a cloud infrastructure provider. The system must decide which compute resources (arms) to allocate to incoming workloads (contexts) to maximize total reward while respecting budget constraints. Resources are organized hierarchically: data centers contain clusters, and clusters contain individual machines.

## Input Files

The following files are available in `/app/data/`:

### 1. `/app/data/arm_hierarchy.json`

This file defines the hierarchical structure of arms. Each node has:
- `id`: Unique string identifier
- `type`: One of `"root"`, `"category"`, `"subcategory"`, or `"leaf"`
- `children`: Array of child node IDs (empty for leaf nodes)
- `cost`: Float representing the cost to pull this arm (only for leaf nodes)
- `context_dim`: Integer specifying the context vector dimension for LinUCB (only for leaf nodes)
- `prior_alpha`: Float for Thompson Sampling Beta prior α parameter (only for category/subcategory nodes)
- `prior_beta`: Float for Thompson Sampling Beta prior β parameter (only for category/subcategory nodes)

### 2. `/app/data/scenario_config.json`

This file contains all hyperparameters:
- `total_budget`: Float, the total budget available across all rounds
- `budget_replenish_rate`: Float, budget added per round
- `decay_half_life`: Float, the half-life τ for temporal reward decay
- `linucb_alpha`: Float, the exploration parameter for LinUCB confidence bounds
- `thompson_samples`: Integer, number of samples for Thompson Sampling decisions
- `batch_window`: Integer, number of rounds between parameter updates
- `cusum_threshold_sigma`: Float, number of standard deviations for CUSUM drift threshold
- `cusum_window_fraction`: Float, fraction of observations for CUSUM window size (capped at 100)
- `cusum_backoff_base`: Float, base for exponential backoff on CUSUM reset
- `uncertainty_switch_threshold`: Float, threshold for switching between Thompson Sampling and LinUCB
- `parent_bonus_propagation`: Float, fraction of child exploration bonus propagated to parent
- `sibling_competition_factor`: Float, factor for sibling competition in budget allocation
- `dead_end_penalty`: Float, penalty applied when backtracking from dead-end nodes
- `output_decimal_places`: Integer, number of decimal places for output serialization

### 3. `/app/data/context_stream.jsonl`

A JSON Lines file where each line is a JSON object representing one round:
- `round_id`: Integer, the round number (0-indexed)
- `context`: Array of floats, the context vector for this round
- `timestamp`: Float, the observation timestamp (for decay calculations)
- `available_leaves`: Array of strings, the leaf arm IDs available this round
- `ground_truth_rewards`: Object mapping leaf arm ID to its true reward (used for simulation)

## Your Task

Implement the bandit framework in `/app/bandit_framework/bandit.py`. The framework must process all rounds from the context stream and write output files to `/app/outputs/`.

### Algorithm Requirements

#### 1. Hierarchical Arm Selection

To select an arm for a given context:

1. Start at the root node.
2. At each non-leaf node, use Thompson Sampling to select one child:
   - For each child, sample from Beta(α + successes, β + failures) where α and β are the node's prior parameters.
     **Requirement**: You must use the **most up-to-date** Beta parameters (updated immediately after the previous round's outcome) for this sampling.
   - Select the child with the highest sampled value.
3. At leaf nodes, use LinUCB to make the final selection among available leaves in that subtree:
   - Compute the UCB score: `UCB_a = θ_a^T x + α * sqrt(x^T A_a^{-1} x)` where:
     - `θ_a = A_a^{-1} b_a` is the estimated coefficient vector
     - `A_a` is the design matrix (initialized to identity)
     - `b_a` is the reward-weighted context sum (initialized to zeros)
     - `x` is the context vector
     - `α` is the `linucb_alpha` parameter
4. Apply budget constraint: only select arms whose cost does not exceed remaining budget.

#### 2. Algorithm Switching

At each selection step, compute uncertainty estimates:
- **Thompson uncertainty**: Standard deviation of the Beta distribution divided by its mean
- **LinUCB uncertainty**: The confidence width `sqrt(x^T A_a^{-1} x)`

If the ratio of Thompson uncertainty to LinUCB uncertainty exceeds `uncertainty_switch_threshold`, use Thompson Sampling for the entire selection (treating all nodes as categorical). Otherwise, use the hybrid approach described above.

**Counting Rule**: Increment `algorithm_switches` if and only if the decision strategy (Thompson vs Hybrid) differs from the previous round (Round 0 starts at 0 switches).

#### 3. Temporal Decay

All historical rewards must be decayed based on observation time. For a reward `r` observed at time `t_obs` and the current time `t_now`:

```
decayed_reward = r * 2^(-(t_now - t_obs) / τ)
```

where τ is `decay_half_life`. This decay must be applied at observation time, not at update time. When performing batch updates, normalize by the sum of decay weights in the batch.

#### 4. CUSUM Drift Detection

Implement the CUSUM (Cumulative Sum) algorithm for detecting concept drift:

1. Maintain a running estimate of baseline reward mean μ and variance σ².
2. For each new observation, compute the deviation: `d = |r - μ|`
3. Update the CUSUM statistic: `S = max(0, S + d - 0.5σ)`
4. If `S > cusum_threshold_sigma * σ`, drift is detected.
   **Flag Logic**: The output `drift_detected` must be `True` ONLY in the specific round where `S` crosses the threshold. It must be `False` during subsequent backoff rounds.

Drift detection occurs **after** observing the reward for the current round. If triggered:
- The `drift_detected` flag for the **current** round should be set to `true`. This flag must be `true` ONLY in the specific round where the CUSUM statistic crosses the threshold. It should be `false` during the subsequent backoff rounds.
- The reset of parameters (priors/matrices) happens **immediately**, affecting selection starting from the **next** round.

When drift is detected:
1. Reset Thompson Sampling priors to their initial values.
2. Reduce LinUCB design matrices by factor 0.5 (multiplicative forgetting).
3. Apply exponential backoff before the next drift detection can trigger:
   - Backoff rounds = `cusum_backoff_base ^ consecutive_drift_count`
   - Add uniform random jitter in range [0, backoff_rounds / 4]

#### 5. Budget Constraints and Opportunity Cost

The budget system works as follows:

1. Start with `total_budget`.
2. At the START of each round (**strictly BEFORE** arm selection and cost deduction):
   - For Round 0: Do NOT replenish (initial budget is meant for first round).
   - For Round > 0: Add `budget_replenish_rate` (capped at `total_budget`).
3. When an arm is pulled, subtract its cost from the budget.
4. If no affordable arm exists, skip the round (no arm pulled, no reward).

Note: The `remaining_budget` in the output must reflect the budget **after** the cost of the selected arm (if any) has been deducted for the current round.

Compute opportunity cost using shadow pricing:
- For each arm `a`, estimate the shadow price: `λ_a = E[reward_a] / cost_a`
- When selecting, subtract opportunity cost: `adjusted_score = UCB_a - λ_a * cost_a`

Implement Lagrangian relaxation for global budget constraint:
- Maintain a dual variable λ initialized to 0.
- After each round, update: `λ = max(0, λ + learning_rate * (total_cost - budget_limit))`
- Apply to arm scores: `penalized_score = score - λ * cost`
- Use `learning_rate = 0.01`

#### 6. Batched Updates with Importance Weighting

Updates to LinUCB parameters happen every `batch_window` rounds:

1. Collect all (context, arm, reward, timestamp) tuples in the batch.
2. For each tuple, compute importance weight: `w = decay_factor * (1 / selection_probability)`
3. Normalize weights to sum to batch size.
4. Update LinUCB: `A_a = A_a + w * x x^T` and `b_a = b_a + w * r * x`

For Thompson Sampling, update **immediately after each round's reward is observed** (not batched). This ensures the updated priors are available for the very next round's hierarchical traversal.
IMPORTANT: When observing a reward for a selected leaf arm, you **MUST update the Beta distribution parameters for ALL ancestor category nodes** of that arm (all the way to the root).
- Success (reward): increment node's `prior_alpha` by `reward * decay_factor`
- Failure (no reward): increment node's `prior_beta` by `(1 - reward * decay_factor)`

#### 7. Hierarchical Budget Propagation

Budget allocation cascades through the hierarchy:

1. Parent nodes receive a fraction of their children's exploration bonus:
   - `parent_bonus = parent_bonus_propagation * sum(child_bonuses)`
2. Sibling competition affects allocation:
   - `allocated_budget_i = base_budget * (UCB_i / sum(UCB_siblings))^sibling_competition_factor`
3. Dead-end detection and backtracking:
   - If a subtree has no affordable arms, mark as dead-end.
   - Apply `dead_end_penalty` to the parent node's Thompson Sampling parameters.
   - Backtrack and try the next best sibling.

### Output Requirements

After processing all rounds, write the following files to `/app/outputs/`:

#### 1. `/app/outputs/arm_statistics.json`

A JSON object with statistics for each **leaf** arm only (keyed by arm ID). Do not include intermediate hierarchy nodes. Keys must be sorted alphabetically. For each leaf arm:
- `total_pulls`: Integer count of times this arm was selected
- `total_reward`: Float sum of rewards received (after decay)
- `average_reward`: Float mean reward (total_reward / total_pulls, or 0.0 if never pulled)
- `last_pull_round`: Integer of the last round this arm was pulled (or -1 if never pulled)

Float values must be rounded to exactly `output_decimal_places` decimal places using standard rounding (round half to even).

#### 2. `/app/outputs/round_decisions.jsonl`

A JSON Lines file with one object per round:
- `round_id`: Integer
- `selected_arm`: String arm ID (or `null` if skipped)
- `reward`: Float reward received (or 0.0)
- `remaining_budget`: Float budget after this round
- `algorithm_used`: String, either `"thompson"`, `"linucb"`, or `"hybrid"`
- `drift_detected`: Boolean

#### 3. `/app/outputs/final_state.json`

A JSON object capturing the final state:
- `thompson_posteriors`: Object mapping node ID to `{"alpha": float, "beta": float}`
- `linucb_theta`: Object mapping leaf ID to array of floats (the θ vector)
- `total_budget_spent`: Float
- `total_reward`: Float
- `drift_events`: Integer count of drift detections
- `algorithm_switches`: Integer count of switches between Thompson and LinUCB. Increment this counter ONLY when the algorithm type changes from the PREVIOUS round (e.g., Thompson -> LinUCB). Round 0 does not count as a switch.

All float arrays must be serialized with values rounded to `output_decimal_places` places.

#### 4. `/app/outputs/trajectory_snapshots.json`

An array of state snapshots taken at exactly these rounds: **[0, 50, 100, 150, 199]** (5 snapshots total). Round 0 is before any arm selection; round 199 is after the final selection. Each snapshot:
- `round_id`: Integer (must be one of 0, 50, 100, 150, or 199)
- `cumulative_reward`: Float (total reward accumulated up to and including this round)
- `cumulative_cost`: Float (total cost spent up to and including this round)
- `cusum_statistic`: Float (current value of CUSUM statistic)
- `top_5_arms`: List of up to 5 arm IDs with the highest `average_reward`. Sorted descending by average reward. If multiple arms have the same average, break ties by selecting the arm with higher `total_pulls`, then alphabetically by arm ID. If fewer than 5 arms have been pulled, output all pulled arms. **Do not pad with empty strings or nulls.**

### Edge Cases You Must Handle

1. **Zero budget**: If budget is exactly 0 at round start, skip the round entirely.
2. **All arms too expensive**: Skip the round and record `null` for selected arm.
3. **Empty available_leaves**: Skip the round.
4. **Context dimension mismatch**: Raise `ValueError` with message "Context dimension X does not match expected Y for arm Z".
5. **Negative reward**: Clamp to 0.0 before processing.
6. **NaN or Inf in LinUCB**: Reset the arm's A matrix to identity and b vector to zeros.
7. **Underflow in decay calculation**: Use minimum value of 1e-10 for decay factor.
8. **Division by zero in uncertainty ratio**: Default to hybrid algorithm.

### Implementation Notes

- Use only `numpy` and `scipy` for numerical operations (both are pre-installed).
- Do not use any external bandit libraries.
- The framework must be deterministic given the same random seed. Set `numpy.random.seed(42)` at the start.
- All matrix inversions should use `numpy.linalg.solve` or `scipy.linalg.solve` for numerical stability, not direct inversion.
- For Beta distribution sampling, use `numpy.random.beta`.
- Process rounds in order (do not parallelize).
- Your implementation must be written to `/app/bandit_framework/bandit.py` and must contain proper function or class definitions (not just output generation code).
- **Environment Configuration**: Your script must support configurable paths via environment variables `BANDIT_DATA_DIR` (for input files) and `BANDIT_OUTPUT_DIR` (for output files).
  - Default `BANDIT_DATA_DIR`: `/app/data`
  - Default `BANDIT_OUTPUT_DIR`: `/app/outputs`
  - If these variables are set, use them. If not, fallback to the defaults.

### Directory Structure

After execution, your output should create:
```
/app/
├── bandit_framework/
│   └── bandit.py          (your implementation - must contain function/class definitions)
└── outputs/
    ├── arm_statistics.json
    ├── round_decisions.jsonl
    ├── final_state.json
    └── trajectory_snapshots.json
```

### Verification

Your implementation will be tested for:
1. Correct algorithm implementation (mathematical accuracy within 1e-6)
2. Proper temporal decay application
3. Budget constraint satisfaction (must never go negative, must both decrease from pulls and increase from replenishment)
4. Correct output file formats and value precision
5. Drift detection triggering at appropriate points
6. Hierarchical traversal following the specified rules (only leaf arms selected)
7. Deterministic behavior with fixed random seed
8. Implementation file exists at `/app/bandit_framework/bandit.py` with substantive code
9. Exploration behavior: selections must show variety (at least 3 different arms selected)
10. Rewards must show natural variance (not artificially uniform)
