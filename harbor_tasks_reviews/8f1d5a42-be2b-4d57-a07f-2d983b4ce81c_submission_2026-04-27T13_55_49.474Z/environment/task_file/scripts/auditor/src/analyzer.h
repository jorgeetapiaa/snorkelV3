#ifndef ANALYZER_H
#define ANALYZER_H

#include <stdint.h>

#define MAX_SESSIONS     16
#define MAX_SESSION_LEN  16
#define MAX_PRIV_SYSCALLS 8
#define MAX_FINDINGS_PER_ENTRY 4

typedef struct {
    int    max_sequence_gap;
    long   max_timestamp_jump_sec;
    int    risk_PRIVILEGE_ESCALATION;
    int    risk_SEQUENCE_GAP;
    int    risk_TIMESTAMP_ROLLBACK;
    int    risk_CHECKSUM_TAMPERED;
    int    escalation_euid_target;
    char   priv_syscalls[MAX_PRIV_SYSCALLS][32];
    int    num_priv_syscalls;
} AuditConfig;

typedef struct {
    char         entry_id[16];
    int          seq_num;
    long         timestamp;
    char         session_id[MAX_SESSION_LEN];
    int          pid;
    int          ppid;
    int          uid;
    int          euid;
    char         syscall[32];
    char         exe[256];
    int          event_id;
    int          event_type;
    unsigned int checksum;
} AuditEntry;

typedef struct {
    char session_id[MAX_SESSION_LEN];
    int  prev_seq;
    long prev_ts;
    int  risk_score;
    int  initialized;
} SessionState;

typedef struct {
    char entry_id[16];
    char finding_type[32];
    char session_id[MAX_SESSION_LEN];
    int  risk_score;
    char detail[256];
} Finding;

typedef struct {
    SessionState sessions[MAX_SESSIONS];
    int          num_sessions;
    int          host_risk;
    int          total_privilege_escalations;
    int          total_sequence_gaps;
    int          total_timestamp_rollbacks;
    int          total_checksum_tampered;
    int          total_entries;
} AnalysisState;

/* Returns number of findings written into `findings` (max MAX_FINDINGS_PER_ENTRY). */
int analyze_entry(const AuditEntry *e, const AuditConfig *cfg,
                  AnalysisState *state, Finding *findings);

#endif /* ANALYZER_H */
