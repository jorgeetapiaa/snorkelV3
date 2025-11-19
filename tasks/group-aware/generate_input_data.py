#!/usr/bin/env python3
"""Generate sample time-series data for group-aware split task."""

import pandas as pd
import numpy as np
from pathlib import Path

# Set random seed for reproducibility
np.random.seed(42)

# Parameters
n_entities = 200
samples_per_entity = 300
n_features = 2
n_labels = 12

# Create output directory
data_dir = Path("/app/data")
data_dir.mkdir(parents=True, exist_ok=True)

# Generate data
all_data = []

for entity_id in range(n_entities):
    # Generate timestamps for this entity (chronological)
    # Create more overlapping time ranges to make purged split more challenging
    base_time = pd.Timestamp("2024-01-01") + pd.Timedelta(days=entity_id * 1.2)
    timestamps = [base_time + pd.Timedelta(hours=i) for i in range(samples_per_entity)]
    
    # Generate entity-specific label bias to make stratification harder
    # Increased bias to make stratification more challenging
    entity_label_bias = np.random.randn(n_labels) * 0.3
    
    # Generate features
    for i, ts in enumerate(timestamps):
        row = {
            "entity_id": f"entity_{entity_id:03d}",
            "timestamp": ts.isoformat(),
            "feature_0": np.random.randn() + entity_id * 0.1,
            "feature_1": np.random.randn() + i * 0.01,
        }
        
        # Generate multi-label columns with complex co-occurrence patterns
        # Create hierarchical correlations and entity-specific biases
        label_base = np.random.rand()
        
        # Label 0: base probability ~0.4
        row["label_0"] = 1 if label_base + entity_label_bias[0] > 0.3 else 0
        
        # Label 1: correlated with label_0, base ~0.35
        row["label_1"] = 1 if (label_base + entity_label_bias[1] > 0.4) or (row["label_0"] == 1 and np.random.rand() > 0.3) else 0
        
        # Label 2: correlated with label_1, base ~0.3
        row["label_2"] = 1 if (label_base + entity_label_bias[2] > 0.5) or (row["label_1"] == 1 and np.random.rand() > 0.4) else 0
        
        # Label 3: independent but with entity bias, base ~0.25
        row["label_3"] = 1 if label_base + entity_label_bias[3] > 0.6 else 0
        
        # Label 4: correlated with label_0 and label_2, base ~0.2
        row["label_4"] = 1 if (label_base + entity_label_bias[4] > 0.65) or ((row["label_0"] == 1 or row["label_2"] == 1) and np.random.rand() > 0.5) else 0
        
        # Label 5: rare but correlated with multiple labels, base ~0.15
        row["label_5"] = 1 if (label_base + entity_label_bias[5] > 0.75) or (sum([row[f"label_{i}"] for i in range(3)]) >= 2 and np.random.rand() > 0.6) else 0
        
        # Label 6: correlated with label_1 and label_3, base ~0.18
        row["label_6"] = 1 if (label_base + entity_label_bias[6] > 0.7) or ((row["label_1"] == 1 or row["label_3"] == 1) and np.random.rand() > 0.55) else 0
        
        # Label 7: rare, correlated with multiple labels, base ~0.12
        row["label_7"] = 1 if (label_base + entity_label_bias[7] > 0.8) or (sum([row[f"label_{i}"] for i in range(4)]) >= 3 and np.random.rand() > 0.65) else 0
        
        # Label 8: correlated with label_2 and label_4, base ~0.16
        row["label_8"] = 1 if (label_base + entity_label_bias[8] > 0.68) or ((row["label_2"] == 1 or row["label_4"] == 1) and np.random.rand() > 0.5) else 0
        
        # Label 9: correlated with label_0, label_1, and label_3, base ~0.14
        row["label_9"] = 1 if (label_base + entity_label_bias[9] > 0.72) or (sum([row[f"label_{i}"] for i in [0, 1, 3]]) >= 2 and np.random.rand() > 0.55) else 0
        
        # Label 10: rare, correlated with multiple labels, base ~0.1
        row["label_10"] = 1 if (label_base + entity_label_bias[10] > 0.82) or (sum([row[f"label_{i}"] for i in range(5)]) >= 3 and np.random.rand() > 0.7) else 0
        
        # Label 11: very rare, correlated with many labels, base ~0.08
        row["label_11"] = 1 if (label_base + entity_label_bias[11] > 0.85) or (sum([row[f"label_{i}"] for i in range(6)]) >= 4 and np.random.rand() > 0.75) else 0
        
        all_data.append(row)

# Create DataFrame
df = pd.DataFrame(all_data)

# Ensure chronological order
# Convert timestamp strings to datetime
# isoformat() produces ISO8601 strings which may include microseconds
# Use format='ISO8601' to handle all ISO8601 variations
df["timestamp"] = pd.to_datetime(df["timestamp"], format='ISO8601')
df = df.sort_values(["entity_id", "timestamp"]).reset_index(drop=True)

# Save to CSV
output_path = data_dir / "input.csv"
df.to_csv(output_path, index=False)

print(f"Generated {output_path} with {len(df)} rows")
print(f"Entities: {df['entity_id'].nunique()}")
print("Label distribution:")
for label_col in [f"label_{i}" for i in range(n_labels)]:
    print(f"  {label_col}: {df[label_col].mean():.3f}")

