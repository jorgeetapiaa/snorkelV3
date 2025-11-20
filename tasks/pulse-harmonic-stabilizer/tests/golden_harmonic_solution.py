"""Reference implementation for pulse harmonic stabilizer tests."""

from __future__ import annotations


def golden_min_total_charge(levels: list[int]) -> int:
    if not levels:
        return 0
    charges = [1] * len(levels)
    for idx in range(1, len(levels)):
        if levels[idx] > levels[idx - 1]:
            charges[idx] = charges[idx - 1] + 1
    for idx in range(len(levels) - 2, -1, -1):
        if levels[idx] > levels[idx + 1] and charges[idx] <= charges[idx + 1]:
            charges[idx] = charges[idx + 1] + 1
    return sum(charges)
