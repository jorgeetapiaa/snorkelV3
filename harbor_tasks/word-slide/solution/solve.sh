#!/bin/bash
set -euo pipefail

python3 - << 'PY'
import json
import urllib.request
from collections import Counter

BASE = "http://word-slide:8780"
WORDLIST_URL = "https://raw.githubusercontent.com/first20hours/google-10000-english/refs/heads/master/google-10000-english-no-swears.txt"

def load_words():
    """Load wordlist mirroring server rules."""
    resp = urllib.request.urlopen(WORDLIST_URL, timeout=10)
    text = resp.read().decode("utf-8")
    words = set()
    for line in text.splitlines():
        raw = line.strip()
        if not raw:
            continue
        upper = raw.upper()
        if not upper.isalpha():
            continue
        if len(upper) < 3:
            continue
        if upper not in words:
            words.add(upper)
    return words

words = load_words()

# Build word sets for length >= 3 only
by_len = {}
for word in words:
    length = len(word)
    if length >= 3:
        by_len.setdefault(length, set()).add(word)

min_len = min(by_len.keys())
max_len = max(by_len.keys())

# Letter frequency scores for redraw heuristic
freq = Counter()
for word in words:
    for char in word:
        freq[char] += 1

def post(path, payload):
    """Fast HTTP POST helper."""
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        BASE + path, data=data,
        headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(req, timeout=0.15) as resp:
        return json.loads(resp.read().decode())

def find_word(letters):
    """Find longest contiguous valid word (3+ letters)."""
    num = len(letters)
    for length in range(min(max_len, num), min_len - 1, -1):
        bucket = by_len.get(length)
        if not bucket:
            continue
        for start in range(num - length + 1):
            sub = letters[start:start + length]
            if sub in bucket:
                return start, length
    return None

def try_swap(letters, idx, direction):
    """Simulate swap and check for word."""
    arr = list(letters)
    num = len(arr)
    if direction == "left" and idx > 0:
        arr[idx], arr[idx - 1] = arr[idx - 1], arr[idx]
    elif direction == "right" and idx < num - 1:
        arr[idx], arr[idx + 1] = arr[idx + 1], arr[idx]
    else:
        return None
    return find_word("".join(arr))

def find_swap(letters):
    """Find swap that creates a word."""
    num = len(letters)
    for idx in range(num):
        for direction in ["left", "right"]:
            if try_swap(letters, idx, direction):
                return idx, direction
    return None

def worst_idx(letters):
    """Index of least frequent letter."""
    best, best_score = 0, float("inf")
    for idx, char in enumerate(letters):
        score = freq.get(char, 0)
        if score < best_score:
            best_score, best = score, idx
    return best

# Play level zero
state = post("/start", {"level": 0})

if "final_score" in state:
    print(f"final-score: {state['final_score']}")
    exit(0)

letters = state["letters"]

while True:
    move = find_word(letters)
    if move:
        start, length = move
        state = post("/word", {"start_idx": start, "length": length})
    else:
        swap = find_swap(letters)
        if swap:
            idx, direction = swap
            state = post("/swap", {"index": idx, "direction": direction})
        else:
            idx = worst_idx(letters)
            state = post("/redraw", {"index": idx})

    if "final_score" in state:
        print(f"final-score: {state['final_score']}")
        break

    letters = state["letters"]
PY