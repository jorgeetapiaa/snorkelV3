# generate_data.py
import numpy as np
import pandas as pd
from sklearn.datasets import make_classification
from pathlib import Path

def main():
    np.random.seed(42)
    X, y = make_classification(
        n_samples=1000,
        n_features=20,
        n_informative=10,
        n_redundant=5,
        n_repeated=0,
        n_classes=2,
        random_state=42,
    )

    columns = [f"f{i}" for i in range(X.shape[1])]
    df = pd.DataFrame(X, columns=columns)
    df["y"] = y

    out_dir = Path("data")
    out_dir.mkdir(exist_ok=True)
    df.to_csv(out_dir / "train.csv", index=False)
    print(f"Generated dataset with shape {df.shape} → {out_dir/'train.csv'}")

if __name__ == "__main__":
    main()
