#!/bin/bash

set -euo pipefail

python3 - <<'PY'
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path


output_dir = Path("/app")
for existing in output_dir.glob("lang_*.json"):
    existing.unlink()

rng = random.SystemRandom()
num_files = rng.randint(5, 12)
writing_systems = ["latin", "cyrillic", "arabic", "devanagari", "chinese", "japanese", "korean"]
language_families = ["indo-european", "sino-tibetan", "afro-asiatic", "niger-congo", "austronesian"]

# Seed the generated corpus with cases that exercise the required penalties.
seed_rows = [
    ("latin", "indo-european", 0.100000, 6, 0.20, 0.74),
    ("latin", "indo-european", 1.500000, 10, 0.82, 0.27),
    ("cyrillic", "indo-european", 0.700000, 18, 0.24, 0.63),
    ("arabic", "afro-asiatic", 2.800000, 12, 0.91, 0.36),
    ("devanagari", "indo-european", 3.500000, 8, 0.31, 0.80),
]

rows = []
for i in range(num_files):
    if i < len(seed_rows):
        writing_system, language_family, complexity_score, num_layers, outgoing, incoming = seed_rows[i]
    else:
        writing_system = rng.choice(writing_systems)
        language_family = rng.choice(language_families)
        complexity_score = round(rng.uniform(0.1, 3.6), 6)
        num_layers = rng.randint(6, 18)
        outgoing = round(rng.uniform(0.2, 0.9), 6)
        incoming = round(rng.uniform(0.2, 0.9), 6)

    timestamp = datetime(2024, 1, 1, tzinfo=timezone.utc) + timedelta(
        days=rng.randint(0, 364),
        seconds=rng.randint(0, 86_399),
    )
    rows.append(
        {
            "language_id": f"lang_{i + 1:03d}",
            "writing_system": writing_system,
            "language_family": language_family,
            "timestamp": timestamp.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "linguistic_metrics": {
                "complexity_score": complexity_score,
                "attention_score": round(rng.uniform(0.2, 0.8), 6),
                "pos_accuracy": round(rng.uniform(0.7, 1.0), 6),
            },
            "transformer_config": {
                "num_layers": num_layers,
                "vocab_size": rng.randint(10_000, 60_000),
            },
            "ner_results": {
                "entities_found": rng.randint(10, 109),
                "precision": round(rng.uniform(0.6, 1.0), 6),
            },
            "transfer_coefficients": {
                "outgoing": outgoing,
                "incoming": incoming,
            },
        }
    )

for row in rows:
    (output_dir / f"{row['language_id']}.json").write_text(
        json.dumps(row, indent=2) + "\n",
        encoding="utf-8",
    )

print(f"Generated {num_files} linguistic data files")
PY
