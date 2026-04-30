from __future__ import annotations


def validate_billing_history(document: dict) -> bool:
    history = document["history"]
    if document["version"] != len(history):
        return False
    expected = 1
    for item in history:
        if item["version"] != expected:
            return False
        expected += 1
    return True
