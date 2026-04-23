"""Format-specific pretty printing for debugging."""


def print_csr_info(indptr, indices, data, shape):
    """Print summary of CSR matrix."""
    print(f"CSR matrix {shape[0]}x{shape[1]}, nnz={len(data)}")
    print(f"  indptr: length={len(indptr)}, range=[{indptr[0]}, {indptr[-1]}]")
    print(f"  indices: length={len(indices)}, range=[{min(indices)}, {max(indices)}]")


def print_csc_info(indptr, indices, data, shape):
    """Print summary of CSC matrix."""
    print(f"CSC matrix {shape[0]}x{shape[1]}, nnz={len(data)}")
    print(f"  indptr: length={len(indptr)}, range=[{indptr[0]}, {indptr[-1]}]")


def print_bsr_info(indptr, indices, data, shape, blocksize):
    """Print summary of BSR matrix."""
    nblocks = len(indices)
    print(f"BSR matrix {shape[0]}x{shape[1]}, blocksize={blocksize}, nblocks={nblocks}")


def print_coo_info(rows, cols, data, shape):
    """Print summary of COO matrix."""
    print(f"COO matrix {shape[0]}x{shape[1]}, nnz={len(data)}")
