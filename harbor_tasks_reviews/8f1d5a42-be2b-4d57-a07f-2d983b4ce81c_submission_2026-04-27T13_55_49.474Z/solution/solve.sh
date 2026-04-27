#!/usr/bin/env bash
# Oracle solution: fix all 6 bugs (5 in analyzer.c, 1 in main.c) then compile and run.
set -euo pipefail

TASK_DIR="/app/task_file"
SCRIPTS_DIR="$TASK_DIR/scripts"
INPUT_DIR="$TASK_DIR/input_data"
OUTPUT_DIR="$TASK_DIR/output_data"
AUDITOR_DIR="$SCRIPTS_DIR/auditor"

mkdir -p "$OUTPUT_DIR"

# ── Write fixed analyzer.c ────────────────────────────────────────────────────
cat > "$AUDITOR_DIR/src/analyzer.c" << 'FIXED_C'
#include "analyzer.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

#define FNV_OFFSET_BASIS 2166136261U
#define FNV_PRIME        16777619U

static uint32_t fnv1a_step(uint32_t h, int val) {
    h ^= (uint32_t)val;
    h *= FNV_PRIME;
    return h;
}

/*
 * Recompute the entry's integrity checksum using seq_num, event_id, and uid.
 * event_id uniquely identifies the audit event; it binds the checksum to the
 * specific record rather than to the record's type class.
 */
static uint32_t compute_checksum(const AuditEntry *e) {
    uint32_t h = FNV_OFFSET_BASIS;
    h = fnv1a_step(h, e->seq_num);
    h = fnv1a_step(h, e->event_id);   /* FIX 1: event_id, not event_type */
    h = fnv1a_step(h, e->uid);
    return h;
}

static SessionState *find_session(AnalysisState *state, const char *sid) {
    for (int i = 0; i < state->num_sessions; i++) {
        if (strncmp(state->sessions[i].session_id, sid, MAX_SESSION_LEN) == 0)
            return &state->sessions[i];
    }
    return NULL;
}

static SessionState *get_or_create_session(AnalysisState *state, const char *sid) {
    SessionState *s = find_session(state, sid);
    if (s) return s;
    if (state->num_sessions >= MAX_SESSIONS) return NULL;
    s = &state->sessions[state->num_sessions++];
    memset(s, 0, sizeof(*s));
    strncpy(s->session_id, sid, MAX_SESSION_LEN - 1);
    s->prev_seq   = -1;
    s->prev_ts    = -1;
    s->risk_score = 0;
    s->initialized = 1;
    return s;
}

static int is_priv_syscall(const char *syscall, const AuditConfig *cfg) {
    for (int i = 0; i < cfg->num_priv_syscalls; i++) {
        if (strcmp(cfg->priv_syscalls[i], syscall) == 0)
            return 1;
    }
    return 0;
}

int analyze_entry(const AuditEntry *e, const AuditConfig *cfg,
                  AnalysisState *state, Finding *findings) {
    int n = 0;
    state->total_entries++;

    SessionState *sess = get_or_create_session(state, e->session_id);
    if (!sess) return 0;

    /* ── 1. Privilege-escalation detection ──────────────────────────────── */
    if (e->uid != 0 && e->euid == cfg->escalation_euid_target &&
        is_priv_syscall(e->syscall, cfg)) {
        Finding *f = &findings[n++];
        strncpy(f->entry_id,     e->entry_id,    sizeof(f->entry_id) - 1);
        strncpy(f->finding_type, "PRIVILEGE_ESCALATION", sizeof(f->finding_type) - 1);
        strncpy(f->session_id,   e->session_id,  sizeof(f->session_id) - 1);
        f->risk_score = cfg->risk_PRIVILEGE_ESCALATION;
        snprintf(f->detail, sizeof(f->detail),
                 "uid=%d gained euid=%d via %s", e->uid, e->euid, e->syscall);
        sess->risk_score += f->risk_score;
        state->total_privilege_escalations++;
    }

    /* ── 2. Sequence-gap detection ──────────────────────────────────────── */
    if (sess->prev_seq >= 0) {
        int diff = e->seq_num - sess->prev_seq;
        /* FIX 2: compare the raw sequence difference against max_sequence_gap,
         * not the missing-entry count (diff - 1). */
        if (diff > cfg->max_sequence_gap) {
            Finding *f = &findings[n++];
            strncpy(f->entry_id,     e->entry_id,    sizeof(f->entry_id) - 1);
            strncpy(f->finding_type, "SEQUENCE_GAP",  sizeof(f->finding_type) - 1);
            strncpy(f->session_id,   e->session_id,  sizeof(f->session_id) - 1);
            f->risk_score = cfg->risk_SEQUENCE_GAP;
            snprintf(f->detail, sizeof(f->detail),
                     "missing %d entries after seq %d (next: %d)",
                     diff - 1, sess->prev_seq, e->seq_num);
            sess->risk_score += f->risk_score;
            state->total_sequence_gaps++;
        }
    }
    sess->prev_seq = e->seq_num;

    /* ── 3. Timestamp-rollback detection ────────────────────────────────── */
    if (sess->prev_ts >= 0) {
        /* FIX 3: only flag genuine backward movement, not large forward jumps */
        if (e->timestamp < sess->prev_ts) {
            Finding *f = &findings[n++];
            strncpy(f->entry_id,     e->entry_id,        sizeof(f->entry_id) - 1);
            strncpy(f->finding_type, "TIMESTAMP_ROLLBACK", sizeof(f->finding_type) - 1);
            strncpy(f->session_id,   e->session_id,      sizeof(f->session_id) - 1);
            f->risk_score = cfg->risk_TIMESTAMP_ROLLBACK;   /* FIX 4 */
            long delta = sess->prev_ts - e->timestamp;
            snprintf(f->detail, sizeof(f->detail),
                     "timestamp went backward by %ld seconds", delta);
            sess->risk_score += f->risk_score;
            state->total_timestamp_rollbacks++;
        }
    }
    sess->prev_ts = e->timestamp;

    /* ── 4. Checksum-integrity check ────────────────────────────────────── */
    uint32_t expected = compute_checksum(e);
    if (expected != e->checksum) {
        Finding *f = &findings[n++];
        strncpy(f->entry_id,     e->entry_id,       sizeof(f->entry_id) - 1);
        strncpy(f->finding_type, "CHECKSUM_TAMPERED", sizeof(f->finding_type) - 1);
        strncpy(f->session_id,   e->session_id,     sizeof(f->session_id) - 1);
        f->risk_score = cfg->risk_CHECKSUM_TAMPERED;
        snprintf(f->detail, sizeof(f->detail),
                 "expected %u got %u", expected, e->checksum);
        sess->risk_score += f->risk_score;
        state->total_checksum_tampered++;
    }

    /* FIX 5: recompute host_risk as the sum of all session risk scores */
    state->host_risk = 0;
    for (int i = 0; i < state->num_sessions; i++)
        state->host_risk += state->sessions[i].risk_score;

    return n;
}
FIXED_C

# ── Fix Bug 6 in main.c: restore correct uid/euid field mapping ───────────────
python3 - <<'PYEOF'
from pathlib import Path

path = Path("/app/task_file/scripts/auditor/src/main.c")
src = path.read_text()

old = (
    '    /* Effective UID is the security-relevant identity at syscall time;\n'
    '     * map it into the primary uid register so all downstream privilege\n'
    '     * comparisons operate on the effective credential rather than the\n'
    '     * inherited real UID from the spawning process. */\n'
    '    jget_int(line,  "euid",       &e->uid);\n'
    '    jget_int(line,  "uid",        &e->euid);'
)
new = (
    '    jget_int(line,  "uid",        &e->uid);\n'
    '    jget_int(line,  "euid",       &e->euid);'
)

assert old in src, "Bug 6 pattern not found in main.c"
path.write_text(src.replace(old, new))
print("Bug 6 fixed in main.c")
PYEOF

# ── Compile ───────────────────────────────────────────────────────────────────
cd "$AUDITOR_DIR"
make clean
make

# ── Run ───────────────────────────────────────────────────────────────────────
./auditor \
    "$INPUT_DIR/audit_logs.jsonl" \
    "$INPUT_DIR/audit_config.json" \
    "$OUTPUT_DIR/findings.jsonl" \
    "$OUTPUT_DIR/analysis_report.json"

echo "Done. Output written to $OUTPUT_DIR"
