from __future__ import annotations


def replay_campaign(history: list[dict]) -> dict:
    content = ""
    version = 0
    for item in history:
        pos = item["transformed_pos"]
        text = item["text"]
        content = content[:pos] + text + content[pos:]
        version = item["version"]
    return {"content": content, "version": version}
