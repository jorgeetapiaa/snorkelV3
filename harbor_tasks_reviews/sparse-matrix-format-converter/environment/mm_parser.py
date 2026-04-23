"""Matrix Market format helpers."""


def parse_mm_header(filepath):
    """Parse Matrix Market header to extract metadata without loading data."""
    with open(filepath, 'r') as f:
        header = f.readline().strip()
        if not header.startswith('%%MatrixMarket'):
            raise ValueError(f"Not a Matrix Market file: {filepath}")
        parts = header.split()
        obj_type = parts[1]  # matrix
        fmt = parts[2]       # coordinate or array
        field = parts[3]     # real, complex, integer, pattern
        symmetry = parts[4] if len(parts) > 4 else "general"

        # Skip comments
        line = f.readline()
        while line.startswith('%'):
            line = f.readline()

        dims = line.strip().split()
        rows, cols = int(dims[0]), int(dims[1])
        nnz = int(dims[2]) if len(dims) > 2 else rows * cols

    return {
        'type': obj_type,
        'format': fmt,
        'field': field,
        'symmetry': symmetry,
        'rows': rows,
        'cols': cols,
        'nnz': nnz,
    }
