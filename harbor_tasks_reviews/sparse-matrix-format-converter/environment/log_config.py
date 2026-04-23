"""Logging configuration for the benchmark suite."""
import logging
import sys


def setup_logging(level=logging.INFO):
    """Configure logging for the CLI."""
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter(
        '%(asctime)s %(levelname)s %(message)s',
        datefmt='%H:%M:%S'
    ))
    logger = logging.getLogger('sparse_bench')
    logger.addHandler(handler)
    logger.setLevel(level)
    return logger
