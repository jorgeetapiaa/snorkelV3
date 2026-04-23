"""Error types for the sparse matrix benchmark suite."""


class ConversionError(Exception):
    """Raised when format conversion fails."""
    pass


class BenchmarkError(Exception):
    """Raised when benchmarking encounters an error."""
    pass


class ValidationError(Exception):
    """Raised when format validation fails."""
    pass


class AnalysisError(Exception):
    """Raised when sparsity analysis fails."""
    pass
