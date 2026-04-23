"""Sparse matrix format conversion utilities.

Implement conversion routines here from raw COO triplets.
Do NOT use scipy convenience methods for format conversion.
You must construct the index arrays (indptr, indices, data) yourself.
"""


def coo_to_csr(rows, cols, data, shape):
    """Convert COO triplets to CSR format arrays.

    Returns (indptr, indices, data) as lists or numpy arrays.
    """
    raise NotImplementedError


def coo_to_csc(rows, cols, data, shape):
    """Convert COO triplets to CSC format arrays.

    Returns (indptr, indices, data) as lists or numpy arrays.
    """
    raise NotImplementedError


def coo_to_bsr(rows, cols, data, shape, blocksize):
    """Convert COO triplets to BSR format arrays.

    Returns (indptr, indices, data) where data has shape (nblocks, br, bc).
    """
    raise NotImplementedError


def coo_to_sell_c_sigma(rows, cols, data, shape, C=4, sigma=1):
    """Convert COO triplets to SELL-C-sigma format.

    SELL-C-sigma partitions rows into slices of C consecutive rows.
    Within each slice, rows are padded to the width of the longest row.
    With sigma=1, no row reordering is performed.

    Data within each slice is stored in column-major order:
    position = col_offset * C + local_row

    Returns (slice_starts, col_indices, values, slice_widths, C) where:
    - slice_starts: int array of length (num_slices+1)
    - col_indices: flat int array, padding uses -1
    - values: flat float array, padding uses 0.0
    - slice_widths: int array of length num_slices
    - C: the slice size
    """
    raise NotImplementedError
