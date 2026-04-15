from __future__ import annotations


def validate_version_history(document: dict) -> bool:
    history = document.get("history")
    if history is None:
        return isinstance(document.get("version"), int) and document["version"] >= 0
    if document["version"] != len(history):
        return False
    expected = 1
    for item in history:
        if item["version"] != expected:
            return False
        expected += 1
    return True
