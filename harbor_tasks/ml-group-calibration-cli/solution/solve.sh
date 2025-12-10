#!/bin/bash
# Hint from Snorkel
# Expert-authored step-by-step solution contained with a shell script that reliably and accurately completes the task.

set -euo pipefail

cd /app

mkdir -p /app/preds/train /app/preds/val /app/preds/test

# Generate synthetic softmax predictions if not present
if [ ! -f /app/preds/train/preds.csv ]; then
  python - << 'PY'
import os
import numpy as np
import pandas as pd

rng = np.random.default_rng(123)
K = 4

def make_split(path: str, n: int) -> None:
    logits = rng.normal(size=(n, K))
    z = logits - logits.max(axis=1, keepdims=True)
    p = np.exp(z) / np.exp(z).sum(axis=1, keepdims=True)

    # assign groups A/B randomly
    group = rng.choice(["A", "B"], size=n)

    # sample labels from probabilities
    y = np.array([rng.choice(K, p=p[i]) for i in range(n)])

    cols = [f"cls{c}" for c in range(K)]
    df = pd.DataFrame(p, columns=cols)
    df.insert(0, "y_true", y)
    df.insert(1, "group", group)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    df.to_csv(path, index=False)

make_split("/app/preds/train/preds.csv", 2000)
make_split("/app/preds/val/preds.csv", 800)
make_split("/app/preds/test/preds.csv", 800)
PY
fi

# Run CLI
python /app/cli.py \
  --preds-root /app/preds \
  --report-dir /app/report \
  --random-seed 42