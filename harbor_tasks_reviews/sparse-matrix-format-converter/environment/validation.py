"""Validation utilities for sparse matrix format correctness."""


def validate_csr(indptr, indices, data, shape):
    """Validate CSR format arrays for consistency."""
    nrows = shape[0]
    if len(indptr) != nrows + 1:
        return False, f"indptr length {len(indptr)} != {nrows + 1}"
    if indptr[0] != 0:
        return False, "indptr[0] != 0"
    if indptr[-1] != len(data):
        return False, f"indptr[-1]={indptr[-1]} != len(data)={len(data)}"
    for i in range(nrows):
        if indptr[i] > indptr[i+1]:
            return False, f"indptr not monotonic at row {i}"
    return True, "OK"


def validate_csc(indptr, indices, data, shape):
    """Validate CSC format arrays for consistency."""
    ncols = shape[1]
    if len(indptr) != ncols + 1:
        return False, f"indptr length {len(indptr)} != {ncols + 1}"
    if indptr[0] != 0:
        return False, "indptr[0] != 0"
    if indptr[-1] != len(data):
        return False, f"indptr[-1]={indptr[-1]} != len(data)={len(data)}"
    return True, "OK"


def validate_bsr(indptr, indices, data, shape, blocksize):
    """Validate BSR format arrays for consistency."""
    br, bc = blocksize
    mb = (shape[0] + br - 1) // br
    if len(indptr) != mb + 1:
        return False, f"indptr length {len(indptr)} != {mb + 1}"
    return True, "OK"
