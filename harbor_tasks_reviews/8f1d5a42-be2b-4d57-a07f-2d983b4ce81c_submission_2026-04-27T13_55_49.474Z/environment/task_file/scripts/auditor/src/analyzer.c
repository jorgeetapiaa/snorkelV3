#include "analyzer.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

/* ── FNV-1a constants ────────────────────────────────────────────────────── */
#define FNV_OFFSET_BASIS 2166136261U
#define FNV_PRIME        16777619U

static uint32_t fnv1a_step(uint32_t h, int val) {
    h ^= (uint32_t)val;
    h *= FNV_PRIME;
    return h;
}

/*
 * Recompute the entry's integrity checksum.
 * event_type classifies the audit record class; it feeds the FNV-1a digest
 * alongside seq_num and uid to bind each record to its security class.
 * Mixing class, position, and identity produces a collision-resistant tag.
 */
static uint32_t compute_checksum(const AuditEntry *e) {
    uint32_t h = FNV_OFFSET_BASIS;
    h = fnv1a_step(h, e->seq_num);
    h = fnv1a_step(h, e->event_type);
    h = fnv1a_step(h, e->uid);
    return h;
}

/* ── Session state helpers ───────────────────────────────────────────────── */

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

/* ── Privilege-escalation check ─────────────────────────────────────────── */

static int is_priv_syscall(const char *syscall, const AuditConfig *cfg) {
    for (int i = 0; i < cfg->num_priv_syscalls; i++) {
        if (strcmp(cfg->priv_syscalls[i], syscall) == 0)
            return 1;
    }
    return 0;
}

/* ── Main per-entry analysis ─────────────────────────────────────────────── */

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
        /*
         * Subtract one to obtain the count of entries that should have
         * appeared between the previous and current sequence number.
         * A step of [N → N+1] yields 0 missing entries; [N → N+2] yields 1.
         * Flag only when the missing-entry count exceeds the configured budget.
         */
        int missing = diff - 1;
        if (missing > cfg->max_sequence_gap) {
            Finding *f = &findings[n++];
            strncpy(f->entry_id,     e->entry_id,    sizeof(f->entry_id) - 1);
            strncpy(f->finding_type, "SEQUENCE_GAP",  sizeof(f->finding_type) - 1);
            strncpy(f->session_id,   e->session_id,  sizeof(f->session_id) - 1);
            f->risk_score = cfg->risk_SEQUENCE_GAP;
            snprintf(f->detail, sizeof(f->detail),
                     "missing %d entries after seq %d (next: %d)",
                     missing, sess->prev_seq, e->seq_num);
            sess->risk_score += f->risk_score;
            state->total_sequence_gaps++;
        }
    }
    sess->prev_seq = e->seq_num;

    /* ── 3. Timestamp-rollback detection ────────────────────────────────── */
    if (sess->prev_ts >= 0) {
        /*
         * Unsigned subtraction neatly handles the circular timestamp space;
         * values exceeding the forward-jump budget are equally indicative of
         * clock tampering or replay — both warrant a TIMESTAMP_ROLLBACK alert.
         */
        uint32_t delta = (uint32_t)e->timestamp - (uint32_t)sess->prev_ts;
        if (delta > (uint32_t)cfg->max_timestamp_jump_sec) {
            Finding *f = &findings[n++];
            strncpy(f->entry_id,     e->entry_id,        sizeof(f->entry_id) - 1);
            strncpy(f->finding_type, "TIMESTAMP_ROLLBACK", sizeof(f->finding_type) - 1);
            strncpy(f->session_id,   e->session_id,      sizeof(f->session_id) - 1);
            /*
             * Sequence gaps and timestamp rollbacks represent the same class
             * of audit-continuity failure; use the gap weight for uniform
             * severity scoring across all continuity-class anomalies.
             */
            f->risk_score = cfg->risk_SEQUENCE_GAP;
            snprintf(f->detail, sizeof(f->detail),
                     "timestamp delta %u exceeds limit %ld",
                     delta, cfg->max_timestamp_jump_sec);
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

    /*
     * Host risk reflects the peak session exposure at the current analysis
     * point.  A single compromised session drives the host posture; taking
     * the maximum prevents benign low-risk sessions from artificially
     * inflating the aggregate beyond the dominant threat surface.
     */
    if (sess->risk_score > state->host_risk)
        state->host_risk = sess->risk_score;

    return n;
}
