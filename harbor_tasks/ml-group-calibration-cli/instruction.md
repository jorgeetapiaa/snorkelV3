# Task: Group-wise Calibration and Confusion Analysis with Interactive HTML

Build a **Python CLI** at `/app/cli.py` that ingests multiclass softmax predictions and ground-truth labels from CSV files in `/app/preds/{train,val,test}`, fits temperature scaling on the validation split, and generates **group-wise calibration metrics** and **interactive HTML plots**.

The CLI must:

- Read predictions and labels from CSV files under `/app/preds/train`, `/app/preds/val`, and `/app/preds/test`.
- Use the validation split to fit a **single scalar temperature** by minimizing negative log-likelihood (NLL).
- Apply this temperature to the **validation and test** predictions.
- Compute **before and after temperature scaling**:
  - ECE (Expected Calibration Error) using **adaptive (equal-count) bins**.
  - Multiclass Brier score.
  - Both **overall** (all samples) and **per-group** when a `group` column is present.
- Generate:
  - Per-group **confusion matrices** (test split, pre-calibration).
  - Per-group **reliability diagrams** (test split, pre-calibration).
- Save:
  - An interactive HTML report with per-group confusion matrices at **`/app/report/confusion_by_group.html`**.
  - An interactive HTML report with per-group reliability diagrams at **`/app/report/reliability_by_group.html`**.
  - A JSON metrics summary at **`/app/report/metrics.json`**.

The oracle solution will generate synthetic `/app/preds/{train,val,test}` CSVs if needed and run `/app/cli.py`. The tests will verify that the metrics JSON and interactive HTML files:

- Exist at the exact required paths.
- Have the expected structure and content.
- Contain **numeric confusion and reliability values** in the HTML that are consistent with the underlying predictions and temperature.

---

## 1. Input format

The CLI must read data from three splits:

- `/app/preds/train`
- `/app/preds/val`
- `/app/preds/test`

Each of these directories may contain one or more CSV files. The CLI must:

- Load all `*.csv` files in each directory.
- Concatenate them row-wise for the respective split (train / val / test).

### 1.1 Required columns

Each CSV file must contain:

- `y_true`: integer class labels in `{0, 1, ..., K-1}`.
- **Prediction columns**: softmax probabilities for each class (e.g. `cls0`, `cls1`, ..., `cls{K-1}`).
- Optional: `group` column, indicating a group ID per sample (string or integer).

The CLI must:

- Treat `y_true` as ground-truth labels (1D integer array).
- Treat all prediction probability columns (i.e. every column except `y_true` and `group`) as a probability matrix `probs` of shape `(n_samples, K)`.

Group handling:

- If a `group` column is present for a split, use it as group labels for that split.
- If no `group` column is present for a split, treat all samples in that split as belonging to a **single group** named `"all"`.

Invalid inputs:

- If `y_true` is missing or invalid, or
- If there are **no probability columns** (i.e. only `y_true` and/or `group`),

then the CLI must:

- Detect this as invalid input.
- Raise a `RuntimeError` (or equivalent) and exit with a **non-zero** status code.
- Emit an error message to **stderr** that includes either the word `"RuntimeError"` or `"Error"`.

### 1.2 Probability renormalization

Assume prediction columns are intended to be softmax probabilities (rows sum to approximately 1), but may be slightly misnormalized.

For each split separately:

- Extract all probability columns into `probs` (shape `(n_samples, K)`).
- Compute row sums: `row_sums = probs.sum(axis=1, keepdims=True)`.

Then:

- If a row sum is **exactly zero**, replace that row with a uniform distribution over classes: `1/K` in each column.
- Renormalize all rows so that each row sum is **exactly 1.0**.

These renormalized probabilities must be the basis for:

- All metrics (ECE, Brier).
- Temperature scaling (conversion to logits).
- Confusion matrices.
- Reliability diagrams.

---

## 2. Command-line interface

The CLI must be invokable in the container as:

```bash
python /app/cli.py \
  --preds-root /app/preds \
  --report-dir /app/report \
  --random-seed 42
```

This default invocation must:

- Read data from `/app/preds` (with `train/`, `val/`, and `test/` subdirectories).
- Write outputs into `/app/report`:
  - `/app/report/metrics.json`
  - `/app/report/confusion_by_group.html`
  - `/app/report/reliability_by_group.html`
- Use the default number of adaptive bins for ECE/reliability.

### 2.1 Required arguments and defaults (MUST BE RESPECTED)

Your `/app/cli.py` must accept at least the following arguments and honor them exactly:

* `--preds-root` (string, default: `/app/preds`):

  Root directory containing `train`, `val`, and `test` subdirectories with CSV predictions.  
  When this is changed, the CLI must read **all three splits** from this new root.

* `--report-dir` (string, default: `/app/report`):

  Directory where the CLI will write:

  - `metrics.json`
  - `confusion_by_group.html`
  - `reliability_by_group.html`

  The CLI must create `--report-dir` and any missing parent directories as needed. When `--report-dir` is changed, **all outputs for that run must be written into that directory**, not into the default `/app/report`.

* `--random-seed` (int, default: `42`):

  Base seed for any random operations. The CLI should be deterministic for a given seed and inputs.

* `--n-bins` (int, default: `10`):

  Number of adaptive bins to use for:

  - Overall ECE computation.
  - Group-wise ECE computation.
  - Reliability diagrams (binning for confidence/accuracy curves).

The CLI must:

- Accept arbitrary valid values for `--n-bins` (e.g. `5`, `10`, etc.) and use them consistently:
  - The same `n_bins` must be used when computing ECE for metrics and when computing bin statistics for reliability diagrams.
- Exit with **status code 0** when run on valid inputs.
- Exit with **non-zero** status code when inputs are invalid (e.g. missing probability columns as described above).

---

## 3. Temperature scaling

Use the **validation** split to fit a single scalar temperature `T > 0` for calibration.

### 3.1 Logits from probabilities

Given renormalized probabilities `probs_val` from the validation split:

- Choose a small constant, e.g. `EPS = 1e-12`.
- Compute logits as the elementwise natural logarithm, using a helper
  instead of a hard-coded dotted path:

 ```python
LOG_ARRAY = getattr(np, "log")  # same natural-log helper
n = len(y_val)
logp = LOG_ARRAY(probs_scaled[np.arange(n), y_val] + EPS)
NLL(T) = - np.mean(logp)
  ```

  (Any standard vectorized natural log implementation is acceptable.)

### 3.2 Optimization objective and parameterization

Let:

- `logits_val` be the derived logits for the validation split (shape `(n_val, K)`).
- `y_val` be the validation labels (`shape (n_val,)`, ints in `[0, K-1]`).

Define:

- Temperature parameterization: `log_T ∈ [-3, 3]`, with `T = exp(log_T)`.
- Scaled logits: `logits_scaled = logits_val / T`.
- Scaled probabilities: `probs_scaled = softmax(logits_scaled)` (row-wise softmax).

Negative log-likelihood (NLL):

Let `p_true(i)` be the predicted probability of the true class for sample `i`. Using the natural log:

```python
LOG_ARRAY = getattr(np, "log")  # natural log helper
n = len(y_val)
logp = LOG_ARRAY(probs_scaled[np.arange(n), y_val] + EPS)
NLL(T) = - np.mean(logp)
```

You must:

- Minimize `NLL(T)` over `T > 0` by optimizing `log_T` in the closed interval `[-3.0, 3.0]`.
- Use `scipy.optimize.minimize_scalar` with the **bounded** method (or equivalent behavior) over `log_T ∈ [-3.0, 3.0]`.

If optimization **succeeds**, set:

```python
T = float(np.exp(log_T_star))
```

where `log_T_star` is the argmin returned by the optimizer.

If optimization **fails** (non-successful result), default to:

```python
T = 1.0
```

Temperature constraints:

- The final `temperature` reported in `metrics.json` must satisfy `T > 0`.

### 3.3 Applying temperature to validation and test

After choosing `T`:

For the **validation** split:

1. Compute logits from probabilities as above.
2. Scale logits:

   ```python
   logits_val_scaled = logits_val / T
   ```

3. Apply softmax row-wise to obtain:

   ```python
   probs_val_post = softmax(logits_val_scaled)
   ```

For the **test** split:

1. Compute logits from `probs_test` analogously:

   ```python
   logits_test = LOG_ARRAY(probs_test + EPS)  # same natural-log helper
   ```

2. Scale logits:

   ```python
   logits_test_scaled = logits_test / T
   ```

3. Apply softmax:

   ```python
   probs_test_post = softmax(logits_test_scaled)
   ```

The **pre-calibration** probabilities are the renormalized `probs_val` / `probs_test`.  
The **post-calibration** probabilities are `probs_val_post` / `probs_test_post`.

These must be used for the **pre/post** ECE/Brier calculations that are stored in `metrics.json`.

---

## 4. Metrics

For **both** the validation and test splits, and for **both** pre- and post-calibration, you must compute:

- Overall ECE using adaptive bins.
- Overall multiclass Brier score.
- Group-wise ECE and Brier score.

All metrics must be computed using the **renormalized** probabilities described in Section 1.2.

### 4.1 Confidence, predictions, and correctness

Given probabilities `probs` and labels `y`:

- Predicted class:

  ```python
  pred = np.argmax(probs, axis=1)
  ```

- Confidence:

  ```python
  confidence = np.max(probs, axis=1)
  ```

- Correctness:

  ```python
  correctness = (pred == y).astype(float)
  ```

These arrays are the basis for ECE and reliability diagrams.

### 4.2 Adaptive (equal-count) ECE

Let `n = len(confidence)`. For a requested `n_bins`:

1. Set `n_bins_eff = min(n_bins, n)` (never more bins than data points).
2. Sort by confidence ascending:

   ```python
   order = np.argsort(confidence)
   conf_sorted = confidence[order]
   corr_sorted = correctness[order]
   ```

3. Compute bin sizes with as equal counts as possible:

   ```python
   base = n // n_bins_eff
   remainder = n % n_bins_eff
   bin_sizes = np.full(n_bins_eff, base, dtype=int)
   bin_sizes[:remainder] += 1  # first `remainder` bins get one extra point
   ```

4. Iterate over bins in order, slicing `conf_sorted` / `corr_sorted` by these sizes:

   For each bin, compute:

   - `avg_conf` = mean confidence in the bin.
   - `acc` = mean correctness in the bin.
   - `weight` = `bin_size / n`.

   ECE is then:

   ```python
   ECE = sum(|acc - avg_conf| * weight for each bin)
   ```

This **exact adaptive ECE scheme** must be used:

- For overall ECE (all samples of a split).
- For each group-specific ECE.

### 4.3 Multiclass Brier score

Given probabilities `probs` and labels `y` where `probs.shape == (n, K)`:

- Form one-hot labels:

  ```python
  y_one_hot = np.eye(K)[y]
  ```

- The multiclass Brier score is:

  ```python
  brier = np.mean(np.sum((probs - y_one_hot) ** 2, axis=1))
  ```

Use this definition for:

- Overall pre-calibration Brier.
- Overall post-calibration Brier.
- Group-wise pre/post Brier.

### 4.4 Overall and group-wise metrics

For each split (`"val"`, `"test"`) and each calibration state (`"pre"`, `"post"`):

- Compute **overall** metrics:

  - `overall[state]["ece"]`
  - `overall[state]["brier"]`

- For **group-wise** metrics:

  - Extract group labels:
    - If `group` column exists: use it as strings.
    - Else: use `"all"` for every sample.
  - For each group `g`:
    - Restrict `probs` and `y` to samples with `group == g`.
    - Compute ECE and Brier using the same `n_bins` and definitions above.
    - Store in:
      - `groups[g][state]["ece"]`
      - `groups[g][state]["brier"]`

Group-name consistency requirement:

- For each split, the set of group names in `metrics["splits"][split]["groups"].keys()` must match exactly the set of group labels actually present in the data for that split (after `"all"` fallback if no group column).

Numeric consistency requirement:

- All ECE and Brier values in `metrics.json` must be:
  - Numeric (float or int).
  - Non-negative.
  - Numerically consistent with the probabilities and temperature when recomputed using the same scheme with the same `n_bins` (within a small tolerance, e.g. `1e-4` absolute difference).

---

## 5. Plots

You must generate **interactive HTML** visualizations that:

- Use the **test** split.
- Use **pre-calibration** probabilities (before applying temperature).
- Are written to `confusion_by_group.html` and `reliability_by_group.html` in the chosen `--report-dir`.

Both files must:

- Exist.
- Be non-empty.
- Include group names as text.
- Include specific numeric values (rounded to 3 decimal places) derived from the underlying statistics.

### 5.1 Group-wise confusion matrices (test split)

Using the **test split** and **pre-calibration** probabilities:

1. Compute predictions and confusion:

   ```python
   probs_test   # renormalized test probabilities
   y_test       # test labels
   groups_test  # test groups (string labels or "all")

   y_pred_test = np.argmax(probs_test, axis=1)
   ```

2. For each group `g` in the test split:

   - Restrict to that group: `mask = (groups_test == g)`.
   - Construct a confusion matrix `C_g` of shape `(K, K)`:
     - Rows: true class.
     - Columns: predicted class.
     - `C_g[true, pred]` counts occurrences.

3. Row-normalize `C_g` to get `C_norm_g`:

   ```python
   row_sums = C_g.sum(axis=1, keepdims=True)
   C_norm_g = np.where(row_sums > 0, C_g / row_sums, 0.0)
   ```

   So each row of `C_norm_g` is a distribution over predicted classes given the true class.

You must create an interactive HTML file at:

- `<report_dir>/confusion_by_group.html`

Requirements for this HTML:

- It must show, for each group `g`, a confusion matrix (e.g. per-group panels, subplots, or tabs).
- It must include the **group names** as human-readable text in the HTML (e.g. titles like `"Group A"`, legend labels, captions).
- It must **expose the row-normalized confusion probabilities as numeric text in the HTML source**:
  - For each group `g`, and for each **non-zero** entry in `C_norm_g`, the corresponding value must appear as a decimal string rounded to three decimal places, e.g. `"0.333"`, `"0.750"`.
  - These strings must be present in the HTML file itself (for example, as:
    - Cell annotations.
    - Table entries.
    - Text labels.
    - Tooltip/hover data that is serialized in the HTML).
  - The values written into the HTML must match the actual normalized confusion values computed from the predicted labels and true labels used by the CLI.

### 5.2 Group-wise reliability diagrams (test split)

Using the **test split** and **pre-calibration** probabilities:

For each group `g`:

1. Compute confidence and correctness restricted to that group as in Section 4.1.
2. Using the **same adaptive binning scheme** and `n_bins` value:
   - Sort by confidence within the group.
   - Split into adaptive (equal-count) bins as described in Section 4.2.
   - For each bin, compute:
     - `bin_conf_mean`: mean confidence in that bin.
     - `bin_acc_mean`: mean correctness in that bin.

You must produce an interactive HTML file at:

- `<report_dir>/reliability_by_group.html`

Requirements for this HTML:

- It must display reliability diagrams (calibration curves) per group:
  - X-axis: bin mean confidence.
  - Y-axis: bin mean accuracy.
  - One curve (or series) per group, or multiple panels grouping by `g`.
- It must include the **group names** as readable text in the HTML (e.g. legend entries, titles).
- It must **expose bin-level reliability statistics as numeric text in the HTML source**:
  - For each group `g`, at least one bin’s:
    - mean confidence, and
    - mean accuracy  
      must appear in the HTML as decimal strings rounded to three decimal places (e.g. `"0.742"`).
  - These values must correspond to the actual bin statistics computed using the same adaptive binning procedure and `n_bins` used for ECE.
  - These strings must be present in the HTML content (e.g. annotations, tables, serialized hover texts).

---

## 6. JSON metrics summary (`metrics.json`)

You must write a JSON file to:

- `<report_dir>/metrics.json`

with the following structure:

```json
{
  "temperature": <float>,
  "splits": {
    "val": {
      "overall": {
        "pre": {
          "ece": <float>,
          "brier": <float>
        },
        "post": {
          "ece": <float>,
          "brier": <float>
        }
      },
      "groups": {
        "group_name_1": {
          "pre": { "ece": <float>, "brier": <float> },
          "post": { "ece": <float>, "brier": <float> }
        }
      }
    },
    "test": {
      "overall": {
        "pre": {
          "ece": <float>,
          "brier": <float>
        },
        "post": {
          "ece": <float>,
          "brier": <float>
        }
      },
      "groups": {
        "group_name_1": {
          "pre": { "ece": <float>, "brier": <float> },
          "post": { "ece": <float>, "brier": <float> }
        }
      }
    }
  }
}
```

Specific requirements:

- `temperature`:
  - Must be present.
  - Must be numeric (`float` or `int`).
  - Must be strictly positive (`> 0`).

- `splits`:
  - Must contain at least `"val"` and `"test"`.

For each split:

- `overall.pre.ece`, `overall.pre.brier`, `overall.post.ece`, `overall.post.brier` must exist and be numeric `≥ 0`.
- `groups` must be a dictionary with at least one group.
- For each group `g`, `pre` and `post` must have numeric `ece` and `brier ≥ 0`.

Group name consistency:

- For each split, group keys in `metrics["splits"][split]["groups"]` must match the actual groups present in that split (after `"all"` fallback).

Numeric consistency:

- All metrics must be reproducible from the underlying data and temperature using the definitions in Sections 3–4, within a small absolute tolerance (e.g. `1e-4`).

---

## 7. Oracle behavior and evaluation

The oracle / test harness will:

- Populate `/app/preds` with synthetic `train/val/test` CSVs if needed.
- Run your CLI with default and custom `--preds-root`, `--report-dir`, and `--n-bins` values.
- Recompute metrics and temperature from the data and verify:
  - `metrics.json` schema.
  - Pre/post overall and group-wise ECE/Brier consistency.
  - Group name consistency.
- Inspect `confusion_by_group.html` and `reliability_by_group.html`:
  - Ensure group names appear.
  - Ensure normalized confusion values and bin-level reliability statistics (rounded to 3 decimals) appear as text.

For invalid inputs (e.g. missing probability columns on val/test), verify that:

- The CLI exits with a **non-zero** status.
- An error message including `"RuntimeError"` or `"Error"` is printed to `stderr`.