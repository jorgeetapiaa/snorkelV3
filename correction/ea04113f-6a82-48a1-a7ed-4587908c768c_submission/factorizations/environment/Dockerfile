FROM python:3.13-slim-bookworm

WORKDIR /app

# install numpy and scipy for matrix operations
RUN pip install numpy==2.2.1 scipy==1.15.1

# create required directories
RUN mkdir -p /app/output

# generate test matrices using python
RUN python3 -c "\
import numpy as np; \
np.random.seed(42); \
m, n, p, q = 8, 6, 5, 7; \
A = np.random.randn(m, n).astype(np.float64); \
B = np.random.randn(p, q).astype(np.float64); \
X_ref = np.random.randn(n, p).astype(np.float64); \
C = A @ X_ref @ B; \
np.save('/app/A.npy', A); \
np.save('/app/B.npy', B); \
np.save('/app/C.npy', C); \
print(f'Created matrices: A={A.shape}, B={B.shape}, C={C.shape}')"
