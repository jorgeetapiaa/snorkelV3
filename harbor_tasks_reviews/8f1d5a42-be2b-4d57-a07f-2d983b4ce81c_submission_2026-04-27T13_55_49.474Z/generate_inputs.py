#!/usr/bin/env python3
"""Generate input data files for privilege-escalation-detector task."""

import json
import hashlib
import random
import os

BASE_DIR = "/mnt/d/Navneet/TBENCH/privilege-escalation-detector/environment/task_file/input_data"
OUTPUT_DIR = "/mnt/d/Navneet/TBENCH/privilege-escalation-detector/environment/task_file/output_data"

os.makedirs(BASE_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Fixed seed for determinism
rng = random.Random(42)

BASE_TS = 1705276800

SYSCALLS_NORMAL = ["execve", "open", "read", "write", "close", "stat"]
PRIV_SYSCALLS = ["setuid", "setgid", "setresuid", "setresgid", "capset"]
EXES = ["/usr/bin/ls", "/usr/bin/cat", "/usr/bin/grep", "/bin/bash", "/usr/bin/python3"]

def compute_checksum(entry):
    h = 2166136261  # FNV-1a 32-bit offset basis
    for val in [entry['seq_num'], entry['event_id'], entry['uid']]:
        h = ((h ^ val) * 16777619) & 0xFFFFFFFF
    return h

entries = []

# ─── Session A: e-001..e-060, seq 1..60, normal ────────────────────────────
ts = BASE_TS
for i in range(60):
    idx = i + 1
    entry_id = f"e-{idx:03d}"
    seq_num = idx
    entry = {
        "entry_id": entry_id,
        "seq_num": seq_num,
        "timestamp": ts,
        "session_id": "sess-A",
        "pid": 1000 + rng.randint(1, 999),
        "ppid": 1,
        "uid": 1001,
        "euid": 1001,
        "syscall": rng.choice(SYSCALLS_NORMAL),
        "exe": rng.choice(EXES),
        "event_id": 1000 + idx,
        "event_type": 3,
        "checksum": 0,
    }
    entry["checksum"] = compute_checksum(entry)
    entries.append(entry)
    ts += 2

# ─── Session B: e-061..e-120, seq 61..120 ──────────────────────────────────
# 8 escalation events at e-081,082,083,091,092,101,102,103
# Sequence gaps: 5 missing entries between seq 85-90
# We need to map entry index (61..120) to seq numbers with gaps
# Entries 61..120 = 60 entries
# Normal seq would be 61..120
# But there are gaps of 5 total between seq 85-90
# So we skip seq 86,87,88,89,90 (5 values), making the sequence jump from 85 to 91
# This means entries after the gap shift their seq numbers:
#   entries e-061..e-085 get seq 61..85 (entries 1..25 of session B)
#   entries e-086..e-120 get seq 91..125 (entries 26..60 of session B)
# But wait - e-091 is entry 31 of session B (index 91-61+1=31), which would get seq 31+60=91
# Let's figure seq numbers:
#   entry offset 0..24 (e-061..e-085): seq = 61 + offset
#   entry offset 25..59 (e-086..e-120): seq = 61 + offset + 5  (skip 5)
# That gives: e-085 -> seq 85, e-086 -> seq 91 (gap of 5: seq 86,87,88,89,90 missing)

escalation_entry_ids = {"e-081", "e-082", "e-083", "e-091", "e-092", "e-101", "e-102", "e-103"}

ts_b = ts  # continue from where A left off
for i in range(60):
    idx = 61 + i  # entry number 61..120
    entry_id = f"e-{idx:03d}"
    offset = i  # 0-based offset within session B

    if offset < 25:
        seq_num = 61 + offset  # 61..85
    else:
        seq_num = 61 + offset + 5  # 91..125

    is_escalation = entry_id in escalation_entry_ids

    if is_escalation:
        euid = 0
        syscall = rng.choice(PRIV_SYSCALLS)
    else:
        euid = 1001
        syscall = rng.choice(SYSCALLS_NORMAL)

    entry = {
        "entry_id": entry_id,
        "seq_num": seq_num,
        "timestamp": ts_b,
        "session_id": "sess-B",
        "pid": 2000 + rng.randint(1, 999),
        "ppid": 1,
        "uid": 1001,
        "euid": euid,
        "syscall": syscall,
        "exe": rng.choice(EXES),
        "event_id": 2000 + idx,
        "event_type": 3,
        "checksum": 0,
    }
    entry["checksum"] = compute_checksum(entry)
    entries.append(entry)
    ts_b += 2

ts = ts_b

# ─── Session C: e-121..e-180, seq 121..180, timestamp rollbacks ────────────
# Rollback positions: e-141, e-151, e-156, e-162, e-171
rollback_ids = {"e-141", "e-151", "e-156", "e-162", "e-171"}

ts_c = ts
prev_ts_c = ts_c
for i in range(60):
    idx = 121 + i
    entry_id = f"e-{idx:03d}"
    seq_num = 121 + i

    if entry_id in rollback_ids:
        # Go backward by 30-120 seconds
        rollback_amt = rng.randint(30, 120)
        current_ts = prev_ts_c - rollback_amt
    else:
        current_ts = prev_ts_c + 2

    entry = {
        "entry_id": entry_id,
        "seq_num": seq_num,
        "timestamp": current_ts,
        "session_id": "sess-C",
        "pid": 3000 + rng.randint(1, 999),
        "ppid": 1,
        "uid": 1002,
        "euid": 1002,
        "syscall": rng.choice(SYSCALLS_NORMAL),
        "exe": rng.choice(EXES),
        "event_id": 3000 + idx,
        "event_type": 3,
        "checksum": 0,
    }
    entry["checksum"] = compute_checksum(entry)
    entries.append(entry)
    prev_ts_c = current_ts

# Update ts for next session - use something after C's last plausible ts
ts = ts_c + 60 * 2  # Session C started at ts, add 60*2

# ─── Session D: e-181..e-240, seq 181..240, large legit time jumps ─────────
# Large jumps of 7200s at e-201, e-211, e-221
large_jump_ids = {"e-201", "e-211", "e-221"}

ts_d = ts
for i in range(60):
    idx = 181 + i
    entry_id = f"e-{idx:03d}"
    seq_num = 181 + i

    if entry_id in large_jump_ids:
        ts_d += 7200
    else:
        ts_d += 2

    entry = {
        "entry_id": entry_id,
        "seq_num": seq_num,
        "timestamp": ts_d,
        "session_id": "sess-D",
        "pid": 4000 + rng.randint(1, 999),
        "ppid": 1,
        "uid": 1003,
        "euid": 1003,
        "syscall": rng.choice(SYSCALLS_NORMAL),
        "exe": rng.choice(EXES),
        "event_id": 4000 + idx,
        "event_type": 3,
        "checksum": 0,
    }
    entry["checksum"] = compute_checksum(entry)
    entries.append(entry)

ts = ts_d + 2

# ─── Session E: e-241..e-300, seq 241..300 ─────────────────────────────────
# 12 checksum-tampered: e-261..e-272
# 4 privilege escalation events (uid=1004 -> euid=0)
# Place escalations at e-251, e-261, e-281, e-291
escalation_e_ids = {"e-251", "e-261", "e-281", "e-291"}
tampered_ids = {f"e-{i:03d}" for i in range(261, 273)}  # e-261..e-272

ts_e = ts
for i in range(60):
    idx = 241 + i
    entry_id = f"e-{idx:03d}"
    seq_num = 241 + i

    is_escalation = entry_id in escalation_e_ids
    is_tampered = entry_id in tampered_ids

    if is_escalation:
        euid = 0
        syscall = rng.choice(PRIV_SYSCALLS)
    else:
        euid = 1004
        syscall = rng.choice(SYSCALLS_NORMAL)

    entry = {
        "entry_id": entry_id,
        "seq_num": seq_num,
        "timestamp": ts_e,
        "session_id": "sess-E",
        "pid": 5000 + rng.randint(1, 999),
        "ppid": 1,
        "uid": 1004,
        "euid": euid,
        "syscall": syscall,
        "exe": rng.choice(EXES),
        "event_id": 5000 + idx,
        "event_type": 3,
        "checksum": 0,
    }
    correct_checksum = compute_checksum(entry)
    if is_tampered:
        entry["checksum"] = correct_checksum ^ 0xDEADBEEF
    else:
        entry["checksum"] = correct_checksum

    entries.append(entry)
    ts_e += 2

# Verify total count
assert len(entries) == 300, f"Expected 300 entries, got {len(entries)}"

# Write audit_logs.jsonl
audit_logs_path = os.path.join(BASE_DIR, "audit_logs.jsonl")
with open(audit_logs_path, "w") as f:
    for entry in entries:
        f.write(json.dumps(entry) + "\n")

# Write audit_config.json
audit_config = {
    "audit_version": "3.0",
    "max_sequence_gap": 1,
    "max_timestamp_jump_sec": 3600,
    "privilege_escalation_syscalls": ["setuid", "setgid", "setresuid", "setresgid", "capset"],
    "escalation_euid_target": 0,
    "risk_weights": {
        "PRIVILEGE_ESCALATION": 100,
        "SEQUENCE_GAP": 20,
        "TIMESTAMP_ROLLBACK": 40,
        "CHECKSUM_TAMPERED": 60
    },
    "audit_timestamp": 1705276800
}
audit_config_path = os.path.join(BASE_DIR, "audit_config.json")
with open(audit_config_path, "w") as f:
    json.dump(audit_config, f, indent=2)

# Write known_processes.json
known_processes = {
    "trusted_executables": ["/usr/bin/sudo", "/usr/bin/su", "/usr/sbin/sshd", "/usr/bin/passwd"],
    "high_risk_executables": ["/bin/sh", "/bin/bash", "/usr/bin/python3", "/usr/bin/perl"],
    "setuid_binaries": ["/usr/bin/sudo", "/usr/bin/passwd", "/usr/bin/newgrp"]
}
known_processes_path = os.path.join(BASE_DIR, "known_processes.json")
with open(known_processes_path, "w") as f:
    json.dump(known_processes, f, indent=2)

# Compute SHA-256 hashes
def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()

hashes = {
    "audit_logs.jsonl": sha256_file(audit_logs_path),
    "audit_config.json": sha256_file(audit_config_path),
    "known_processes.json": sha256_file(known_processes_path),
}

print("=== SHA-256 Hashes ===")
for name, h in hashes.items():
    print(f"  {name}: {h}")

# Write input_hashes.json
input_hashes_path = os.path.join(BASE_DIR, "input_hashes.json")
with open(input_hashes_path, "w") as f:
    json.dump(hashes, f, indent=2)

# Create .gitkeep
gitkeep_path = os.path.join(OUTPUT_DIR, ".gitkeep")
open(gitkeep_path, "w").close()

# Create __init__.py files
scripts_init = "/mnt/d/Navneet/TBENCH/privilege-escalation-detector/environment/task_file/scripts/__init__.py"
tests_init = "/mnt/d/Navneet/TBENCH/privilege-escalation-detector/tests/__init__.py"
open(scripts_init, "w").close()
open(tests_init, "w").close()

# Print first 5 lines
print("\n=== First 5 lines of audit_logs.jsonl ===")
with open(audit_logs_path) as f:
    for i, line in enumerate(f):
        if i >= 5:
            break
        print(f"  {line.rstrip()}")

# Print session counts
session_counts = {}
for e in entries:
    s = e["session_id"]
    session_counts[s] = session_counts.get(s, 0) + 1
print("\n=== Session Entry Counts ===")
for s, c in sorted(session_counts.items()):
    print(f"  {s}: {c}")

# Ground truth summary
esc_events = sum(1 for e in entries if e["uid"] != 0 and e["euid"] == 0)

# Sequence gaps: detect within each session
session_entries = {}
for e in entries:
    session_entries.setdefault(e["session_id"], []).append(e)
gap_count = 0
for sess, ses_entries in session_entries.items():
    sorted_entries = sorted(ses_entries, key=lambda x: x["seq_num"])
    for i in range(1, len(sorted_entries)):
        diff = sorted_entries[i]["seq_num"] - sorted_entries[i-1]["seq_num"]
        if diff > 1:
            gap_count += (diff - 1)  # number of missing seq numbers

# Timestamp rollbacks
rollback_count = 0
for sess, ses_entries in session_entries.items():
    sorted_entries = sorted(ses_entries, key=lambda x: x["seq_num"])
    for i in range(1, len(sorted_entries)):
        if sorted_entries[i]["timestamp"] < sorted_entries[i-1]["timestamp"]:
            rollback_count += 1

# Checksum tampered
tampered_count = 0
for e in entries:
    correct = compute_checksum(e)
    if e["checksum"] != correct:
        tampered_count += 1

print("\nGround truth summary:")
print(f"  Total entries: {len(entries)}")
print(f"  Privilege escalation events (euid=0 with non-root uid): {esc_events}")
print(f"  Sequence gap events (missing seq numbers): {gap_count}")
print(f"  Timestamp rollback events: {rollback_count}")
print(f"  Checksum tampered entries: {tampered_count}")
