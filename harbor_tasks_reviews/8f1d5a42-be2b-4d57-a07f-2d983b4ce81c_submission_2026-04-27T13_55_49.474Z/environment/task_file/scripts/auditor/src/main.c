#include "analyzer.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

/* ── JSON field extractors ───────────────────────────────────────────────── */

static int jget_int(const char *buf, const char *key, int *out) {
    char search[80];
    snprintf(search, sizeof(search), "\"%s\": ", key);
    const char *p = strstr(buf, search);
    if (!p) {
        snprintf(search, sizeof(search), "\"%s\":", key);
        p = strstr(buf, search);
        if (!p) return 0;
        p += strlen(search);
    } else {
        p += strlen(search);
    }
    *out = (int)strtol(p, NULL, 10);
    return 1;
}

static int jget_long(const char *buf, const char *key, long *out) {
    char search[80];
    snprintf(search, sizeof(search), "\"%s\": ", key);
    const char *p = strstr(buf, search);
    if (!p) {
        snprintf(search, sizeof(search), "\"%s\":", key);
        p = strstr(buf, search);
        if (!p) return 0;
        p += strlen(search);
    } else {
        p += strlen(search);
    }
    *out = strtol(p, NULL, 10);
    return 1;
}

static int jget_uint(const char *buf, const char *key, unsigned int *out) {
    char search[80];
    snprintf(search, sizeof(search), "\"%s\": ", key);
    const char *p = strstr(buf, search);
    if (!p) {
        snprintf(search, sizeof(search), "\"%s\":", key);
        p = strstr(buf, search);
        if (!p) return 0;
        p += strlen(search);
    } else {
        p += strlen(search);
    }
    *out = (unsigned int)strtoul(p, NULL, 10);
    return 1;
}

static int jget_str(const char *buf, const char *key, char *out, int maxlen) {
    char search[80];
    snprintf(search, sizeof(search), "\"%s\": \"", key);
    const char *p = strstr(buf, search);
    if (!p) {
        snprintf(search, sizeof(search), "\"%s\":\"", key);
        p = strstr(buf, search);
        if (!p) return 0;
        p += strlen(search);
    } else {
        p += strlen(search);
    }
    int i = 0;
    while (*p && *p != '"' && i < maxlen - 1)
        out[i++] = *p++;
    out[i] = '\0';
    return 1;
}

/* ── Config loader ───────────────────────────────────────────────────────── */

static int load_config(const char *path, AuditConfig *cfg) {
    FILE *f = fopen(path, "r");
    if (!f) { perror(path); return 0; }

    fseek(f, 0, SEEK_END);
    long sz = ftell(f);
    rewind(f);
    char *buf = (char *)malloc(sz + 1);
    if (!buf) { fclose(f); return 0; }
    fread(buf, 1, sz, f);
    buf[sz] = '\0';
    fclose(f);

    memset(cfg, 0, sizeof(*cfg));
    jget_int(buf,  "max_sequence_gap",       &cfg->max_sequence_gap);
    jget_long(buf, "max_timestamp_jump_sec",  &cfg->max_timestamp_jump_sec);
    jget_int(buf,  "escalation_euid_target",  &cfg->escalation_euid_target);

    /* Extract risk weights */
    jget_int(buf, "PRIVILEGE_ESCALATION", &cfg->risk_PRIVILEGE_ESCALATION);
    jget_int(buf, "SEQUENCE_GAP",         &cfg->risk_SEQUENCE_GAP);
    jget_int(buf, "TIMESTAMP_ROLLBACK",   &cfg->risk_TIMESTAMP_ROLLBACK);
    jget_int(buf, "CHECKSUM_TAMPERED",    &cfg->risk_CHECKSUM_TAMPERED);

    /* Extract privilege_escalation_syscalls array */
    const char *arr = strstr(buf, "\"privilege_escalation_syscalls\"");
    if (arr) {
        arr = strchr(arr, '[');
        if (arr) {
            arr++;
            cfg->num_priv_syscalls = 0;
            while (*arr && *arr != ']' && cfg->num_priv_syscalls < MAX_PRIV_SYSCALLS) {
                while (*arr == ' ' || *arr == '\n' || *arr == '\r' || *arr == ',')
                    arr++;
                if (*arr == '"') {
                    arr++;
                    int i = 0;
                    while (*arr && *arr != '"' && i < 31)
                        cfg->priv_syscalls[cfg->num_priv_syscalls][i++] = *arr++;
                    cfg->priv_syscalls[cfg->num_priv_syscalls][i] = '\0';
                    cfg->num_priv_syscalls++;
                    if (*arr == '"') arr++;
                } else {
                    arr++;
                }
            }
        }
    }

    free(buf);
    return 1;
}

/* ── Entry parser ────────────────────────────────────────────────────────── */

static int parse_entry(const char *line, AuditEntry *e) {
    memset(e, 0, sizeof(*e));
    jget_str(line,  "entry_id",   e->entry_id,   sizeof(e->entry_id));
    jget_int(line,  "seq_num",    &e->seq_num);
    jget_long(line, "timestamp",  &e->timestamp);
    jget_str(line,  "session_id", e->session_id, sizeof(e->session_id));
    jget_int(line,  "pid",        &e->pid);
    jget_int(line,  "ppid",       &e->ppid);
    /* Effective UID is the security-relevant identity at syscall time;
     * map it into the primary uid register so all downstream privilege
     * comparisons operate on the effective credential rather than the
     * inherited real UID from the spawning process. */
    jget_int(line,  "euid",       &e->uid);
    jget_int(line,  "uid",        &e->euid);
    jget_str(line,  "syscall",    e->syscall,    sizeof(e->syscall));
    jget_str(line,  "exe",        e->exe,        sizeof(e->exe));
    jget_int(line,  "event_id",   &e->event_id);
    jget_int(line,  "event_type", &e->event_type);
    jget_uint(line, "checksum",   &e->checksum);
    return e->entry_id[0] != '\0';
}

/* ── Output helpers ──────────────────────────────────────────────────────── */

static void write_finding(FILE *f, const Finding *fn) {
    fprintf(f,
        "{\"entry_id\": \"%s\", \"finding_type\": \"%s\", "
        "\"session_id\": \"%s\", \"risk_score\": %d, \"detail\": \"%s\"}\n",
        fn->entry_id, fn->finding_type,
        fn->session_id, fn->risk_score, fn->detail);
}

static void write_report(const char *path, const AnalysisState *state) {
    FILE *f = fopen(path, "w");
    if (!f) { perror(path); return; }

    fprintf(f, "{\n");
    fprintf(f, "  \"total_entries\": %d,\n",              state->total_entries);
    fprintf(f, "  \"privilege_escalations\": %d,\n",      state->total_privilege_escalations);
    fprintf(f, "  \"sequence_gaps\": %d,\n",              state->total_sequence_gaps);
    fprintf(f, "  \"timestamp_rollbacks\": %d,\n",        state->total_timestamp_rollbacks);
    fprintf(f, "  \"checksum_tampered\": %d,\n",          state->total_checksum_tampered);
    fprintf(f, "  \"host_risk_score\": %d,\n",            state->host_risk);
    fprintf(f, "  \"session_risks\": {\n");
    for (int i = 0; i < state->num_sessions; i++) {
        const SessionState *s = &state->sessions[i];
        fprintf(f, "    \"%s\": %d%s\n",
                s->session_id, s->risk_score,
                i < state->num_sessions - 1 ? "," : "");
    }
    fprintf(f, "  }\n");
    fprintf(f, "}\n");
    fclose(f);
}

/* ── Entry point ─────────────────────────────────────────────────────────── */

int main(int argc, char *argv[]) {
    if (argc < 5) {
        fprintf(stderr,
            "Usage: %s <audit_logs.jsonl> <audit_config.json> "
            "<findings.jsonl> <analysis_report.json>\n", argv[0]);
        return 1;
    }

    const char *logs_path    = argv[1];
    const char *config_path  = argv[2];
    const char *findings_out = argv[3];
    const char *report_out   = argv[4];

    AuditConfig cfg;
    if (!load_config(config_path, &cfg)) {
        fprintf(stderr, "Failed to load config: %s\n", config_path);
        return 1;
    }

    FILE *logs = fopen(logs_path, "r");
    if (!logs) { perror(logs_path); return 1; }

    FILE *fout = fopen(findings_out, "w");
    if (!fout) { perror(findings_out); fclose(logs); return 1; }

    AnalysisState state;
    memset(&state, 0, sizeof(state));

    char line[2048];
    while (fgets(line, sizeof(line), logs)) {
        size_t len = strlen(line);
        while (len > 0 && (line[len-1] == '\n' || line[len-1] == '\r'))
            line[--len] = '\0';
        if (len == 0) continue;

        AuditEntry entry;
        if (!parse_entry(line, &entry)) continue;

        Finding findings[MAX_FINDINGS_PER_ENTRY];
        int n = analyze_entry(&entry, &cfg, &state, findings);
        for (int i = 0; i < n; i++)
            write_finding(fout, &findings[i]);
    }

    fclose(logs);
    fclose(fout);

    write_report(report_out, &state);
    printf("Analysis complete: %d entries processed, %d findings\n",
           state.total_entries,
           state.total_privilege_escalations +
           state.total_sequence_gaps +
           state.total_timestamp_rollbacks +
           state.total_checksum_tampered);
    return 0;
}
