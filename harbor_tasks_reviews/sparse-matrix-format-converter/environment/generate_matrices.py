"""Generate test matrices in Matrix Market format for the sparse matrix benchmark."""
import numpy as np
from scipy import sparse
from scipy.io import mmwrite
import os

out = "/app/project/matrices"
os.makedirs(out, exist_ok=True)
rng = np.random.default_rng(123)

# 1. Diagonal-dominant banded matrix (tridiagonal, 200x200)
n = 200
diags = [rng.uniform(0.1, 1.0, n - 1), rng.uniform(5.0, 10.0, n), rng.uniform(0.1, 1.0, n - 1)]
A = sparse.diags(diags, [-1, 0, 1], shape=(n, n), format="coo")
mmwrite(os.path.join(out, "banded_200.mtx"), A)

# 2. Random sparse matrix (300x250, density ~0.02)
B = sparse.random(300, 250, density=0.02, random_state=rng, format="coo")
B.data = rng.uniform(0.5, 5.0, B.nnz)
mmwrite(os.path.join(out, "random_300x250.mtx"), B)

# 3. Block-structured matrix (160x160 with 4x4 dense blocks along diagonal)
rows, cols, vals = [], [], []
for blk in range(0, 160, 4):
    for i in range(4):
        for j in range(4):
            if blk + i < 160 and blk + j < 160:
                rows.append(blk + i)
                cols.append(blk + j)
                vals.append(rng.uniform(1.0, 3.0))
# Add some off-diagonal scatter
for _ in range(80):
    r, c = rng.integers(0, 160, size=2)
    rows.append(int(r))
    cols.append(int(c))
    vals.append(rng.uniform(0.1, 0.5))
C = sparse.coo_matrix((vals, (rows, cols)), shape=(160, 160))
C.sum_duplicates()
mmwrite(os.path.join(out, "block_diag_160.mtx"), C)

# 4. Arrow-head matrix (large bandwidth, 400x400)
n2 = 400
r4, c4, v4 = [], [], []
for i in range(n2):
    r4.append(i)
    c4.append(i)
    v4.append(rng.uniform(5.0, 10.0))
    if i > 0:
        r4.append(0)
        c4.append(i)
        v4.append(rng.uniform(0.1, 1.0))
        r4.append(i)
        c4.append(0)
        v4.append(rng.uniform(0.1, 1.0))
D = sparse.coo_matrix((v4, (r4, c4)), shape=(n2, n2))
D.sum_duplicates()
mmwrite(os.path.join(out, "arrowhead_400.mtx"), D)

# 5. Tall skinny matrix (1000x50, density ~0.05)
E = sparse.random(1000, 50, density=0.05, random_state=rng, format="coo")
E.data = rng.uniform(1.0, 8.0, E.nnz)
mmwrite(os.path.join(out, "tall_1000x50.mtx"), E)

# 6. Symmetric matrix (stored as lower-triangular in .mtx, must be expanded)
# 250x250 symmetric positive-definite-ish
n3 = 250
sym_rows, sym_cols, sym_vals = [], [], []
for i in range(n3):
    sym_rows.append(i)
    sym_cols.append(i)
    sym_vals.append(rng.uniform(10.0, 20.0))
for _ in range(600):
    i = int(rng.integers(1, n3))
    j = int(rng.integers(0, i))  # j < i, lower triangular
    sym_rows.append(i)
    sym_cols.append(j)
    sym_vals.append(rng.uniform(0.1, 2.0))
S = sparse.coo_matrix((sym_vals, (sym_rows, sym_cols)), shape=(n3, n3))
S.sum_duplicates()
mmwrite(os.path.join(out, "symmetric_250.mtx"), S, symmetry="symmetric")

# 7. Skew-symmetric matrix (stored as lower-triangular, diagonal must be zero)
n4 = 180
skew_rows, skew_cols, skew_vals = [], [], []
for _ in range(400):
    i = int(rng.integers(1, n4))
    j = int(rng.integers(0, i))  # j < i
    skew_rows.append(i)
    skew_cols.append(j)
    skew_vals.append(rng.uniform(-3.0, 3.0))
SK = sparse.coo_matrix((skew_vals, (skew_rows, skew_cols)), shape=(n4, n4))
SK.sum_duplicates()
mmwrite(os.path.join(out, "skew_180.mtx"), SK, symmetry="skew-symmetric")

# 8. Very sparse wide matrix with irregular nnz distribution (some rows empty, some dense)
n5_rows, n5_cols = 500, 500
irreg_rows, irreg_cols, irreg_vals = [], [], []
# First 10 rows are very dense
for i in range(10):
    ncols_this = int(rng.integers(80, 150))
    chosen = rng.choice(n5_cols, size=ncols_this, replace=False)
    for c in chosen:
        irreg_rows.append(i)
        irreg_cols.append(int(c))
        irreg_vals.append(rng.uniform(0.5, 5.0))
# Rows 10-100 have moderate fill
for i in range(10, 100):
    ncols_this = int(rng.integers(2, 8))
    chosen = rng.choice(n5_cols, size=ncols_this, replace=False)
    for c in chosen:
        irreg_rows.append(i)
        irreg_cols.append(int(c))
        irreg_vals.append(rng.uniform(0.1, 1.0))
# Rows 100-200 are empty (no entries)
# Rows 200-500 have 1-3 entries each
for i in range(200, n5_rows):
    ncols_this = int(rng.integers(1, 4))
    chosen = rng.choice(n5_cols, size=ncols_this, replace=False)
    for c in chosen:
        irreg_rows.append(i)
        irreg_cols.append(int(c))
        irreg_vals.append(rng.uniform(0.01, 0.5))
IR = sparse.coo_matrix((irreg_vals, (irreg_rows, irreg_cols)), shape=(n5_rows, n5_cols))
IR.sum_duplicates()
mmwrite(os.path.join(out, "irregular_500.mtx"), IR)

print("Generated 8 test matrices.")
