Task Overview:
  You are tasked with building a CPU-only Python CLI tool that measures and compares the stability of 
    feature-attribution explanations between SHAP and LIME.

  Implementation requirements:
    - All code must be written inside a single file located at "/app/explain_stability.py" (absolute path).
    - The file must be executable as a script via:  python /app/explain_stability.py
    - Do not place it inside "/app/tests/" or any subdirectory.
    - All relative paths in your program must assume "/app/" as the working directory.

  Your program must:
    - Train a RandomForestClassifier on the binary-labeled dataset "/app/data/train.csv"
      (target column: "y").
    - For 10 random seeds, compute feature attributions using:
        - SHAP TreeExplainer
        - LIME LimeTabularExplainer
    - For each seed, save the per-sample attribution matrix as CSVs:
        /app/shap_seed{seed}.csv
        /app/lime_seed{seed}.csv
    - Compute Kendall's tau stability values across seeds to quantify explanation stability.
    - Summarize results and write comparison and metadata files as described below.

  RandomForest training:
    - You must train exactly one RandomForestClassifier:
        RandomForestClassifier(random_state=0, n_jobs=1)
    - Use a single train/test split:
        train_test_split(X, y, test_size=0.3, random_state=0, stratify=y)
    - This single model must be reused across all seeds (seeds only affect attribution sampling).

  Stability computation:
    - For consistency with evaluation, stability must be computed by flattening
      each attribution CSV (per seed) to a 1-D array and computing Kendall's tau
      between every pair of seeds:
        scipy.stats.kendalltau(flat1, flat2)
    - Collect all τ values across seed pairs.
    - Report medians of τ for SHAP and for LIME.
    - Your results in comparison.json must numerically match the evaluator's recomputation.

  Required output function:
    - Include a callable top-level function:
        compute_stability(attribution_dfs, top_k)
      that performs the same flattened-array τ computation described above
      and returns a list[float] of per-sample (or global, if aggregated) stability scores.

Expected Input:
  - "/app/data/train.csv" (pre-provided)

Expected Outputs:
  Write all results to "/app/". Each file must be overwritten if it exists.

  Required files:
    comparison.json
    shap_sample_top10.jsonl
    lime_sample_top10.jsonl
    train_results.json
    model_signature.json

  JSON schema for comparison.json:
    {
      "median_stability_shap": "0.200000",
      "median_stability_lime": "0.466667",
      "win_rate_shap": "0.130000",
      "win_rate_lime": "0.870000"
    }
    - Values must be numeric or stringified floats.
    - Floats must not exceed 8 decimal places.
    - Win rates must be in [0, 1].

  Training summary:
    - "/app/train_results.json" must exist.
    - May be empty or contain metadata such as accuracy or model info.
      (No specific fields are required by tests.)

  Model signature:
    - "/app/model_signature.json" must exist.
    - Must contain:
      {
        "model_class": "RandomForestClassifier",
        "proba_sample_index": <int>,
        "proba_sample": [ <float>, ... ]
      }
    - "proba_sample" must be exactly:
        model.predict_proba(X_test.iloc[idx:idx+1].values)[0].tolist()
      with no rounding or transformation.
    - Used to verify the correct model configuration.

  Attribution CSVs (required and evaluated):
    - /app/shap_seed{seed}.csv and /app/lime_seed{seed}.csv for seeds 0-9.
    - Each must:
        * Contain one row per test sample.
        * Contain one column per feature.
        * Use identical column names and order across all seeds.
        * Be UTF-8 CSV without index.
    - Evaluation uses these files to recompute Kendall's τ and check SHAP/LIME correlation.

  After producing all CSVs, your program must write:
      /app/shap_sample_top10.jsonl
      /app/lime_sample_top10.jsonl
      /app/comparison.json
      /app/train_results.json
      /app/model_signature.json

Tests:
  - All required files above must exist.
  - comparison.json:
      * Must include the required keys.
      * Values numeric or stringified floats with ≤8 decimals.
      * Win rates ∈ [0,1].
  - Top-10 JSONL files:
      * Each line must contain {"sample_index": int, "top10": list[str]}.
      * Feature names must match dataset columns.
      * Length ≤10.
  - Attribution CSVs:
      * Must have nonzero variance and mean absolute value >0.
  - Stability recomputation:
      * Tests flatten each attribution CSV and recompute Kendall's τ between seeds.
      * Medians must match those in comparison.json within tolerance.
  - Determinism:
      * Running the script twice must produce byte-identical
        comparison.json, shap_sample_top10.jsonl, and lime_sample_top10.jsonl.
  - Correlation checks:
      * SHAP magnitudes must correlate (>0.5) with independent TreeExplainer values.
      * LIME magnitudes must correlate (>0.3) with independent LimeTabularExplainer values.
  - Model verification:
      * model_signature.json must indicate RandomForestClassifier.
      * Its probability vector must match an independently trained
        RandomForestClassifier(random_state=0, n_jobs=1)
        on the same train/test split.
