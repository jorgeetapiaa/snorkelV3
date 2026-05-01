"""Aggregator for the milestone test suites.

The Harbor quality checker reads tests/test_outputs.py as a single file.
Our real tests live in test_m1.py through test_m4.py and are executed
per-milestone by tests/test.sh. This module re-exports the milestone
classes so the quality checker can introspect them; pytest itself runs
the per-milestone files directly.
"""

from test_m1 import TestMilestone1
from test_m2 import TestMilestone2
from test_m3 import TestMilestone3
from test_m4 import TestMilestone4

__all__ = [
    "TestMilestone1",
    "TestMilestone2",
    "TestMilestone3",
    "TestMilestone4",
]
