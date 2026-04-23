"""Custom SpMV implementations for each sparse format."""
import numpy as np


def spmv_csr(indptr, indices, data, x):
    """Sparse matrix-vector multiply using CSR format."""
    n = len(indptr) - 1
    y = np.zeros(n)
    for i in range(n):
        for j in range(indptr[i], indptr[i+1]):
            y[i] += data[j] * x[indices[j]]
    return y


def spmv_csc(indptr, indices, data, x, nrows):
    """Sparse matrix-vector multiply using CSC format."""
    y = np.zeros(nrows)
    ncols = len(indptr) - 1
    for j in range(ncols):
        for k in range(indptr[j], indptr[j+1]):
            y[indices[k]] += data[k] * x[j]
    return y


def spmv_coo(rows, cols, data, x, nrows):
    """Sparse matrix-vector multiply using COO format."""
    y = np.zeros(nrows)
    for k in range(len(data)):
        y[rows[k]] += data[k] * x[cols[k]]
    return y


def spmv_bsr(indptr, indices, data, x, shape, blocksize):
    """Sparse matrix-vector multiply using BSR format."""
    br, bc = blocksize
    y = np.zeros(shape[0])
    mb = len(indptr) - 1
    for i in range(mb):
        for jj in range(indptr[i], indptr[i+1]):
            j = indices[jj]
            block = data[jj]
            r_start = i * br
            c_start = j * bc
            for bi in range(br):
                if r_start + bi >= shape[0]:
                    break
                for bj in range(bc):
                    if c_start + bj >= shape[1]:
                        break
                    y[r_start + bi] += block[bi, bj] * x[c_start + bj]
    return y
