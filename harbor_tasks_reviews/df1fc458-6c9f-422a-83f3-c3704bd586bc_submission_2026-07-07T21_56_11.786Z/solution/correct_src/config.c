#define _POSIX_C_SOURCE 200809L
#include "radiocal.h"
#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static char *trim(char *s) {
    while (*s && isspace((unsigned char)*s)) s++;
    char *e = s + strlen(s);
    while (e > s && isspace((unsigned char)e[-1])) *--e = 0;
    return s;
}
static void strip_comment(char *s) {
    int inq = 0;
    for (char *p=s; *p; ++p) {
        if (*p == '"') inq = !inq;
        if (!inq && *p == '#') { *p = 0; return; }
    }
}
static int parse_bool(const char *v, int *out) {
    if (strcmp(v,"true") == 0) { *out = 1; return 1; }
    if (strcmp(v,"false") == 0) { *out = 0; return 1; }
    return 0;
}
static void parse_string_value(char *v, char *out, size_t outsz) {
    v = trim(v);
    size_t n = strlen(v);
    if (n >= 2 && v[0] == '"' && v[n-1] == '"') { v[n-1] = 0; v++; }
    snprintf(out, outsz, "%s", v);
}
static int valid_run_id(const char *s) {
    size_t n = strlen(s);
    if (n < 3 || n > 64) return 0;
    for (size_t i=0;i<n;i++) {
        unsigned char c=(unsigned char)s[i];
        if (!(isalnum(c) || c=='.' || c=='_' || c=='-')) return 0;
    }
    return 1;
}
static void normalized_fingerprint(RadiocalConfig *cfg) {
    char buf[4096];
    snprintf(buf, sizeof(buf),
        "api.connect_timeout_ms=%d\napi.endpoint=%s\napi.redact_tokens=%d\napi.retry_backoff_ms=%d\napi.retry_limit=%d\napi.tls_verify=%d\napi.token_env=%s\nfit.dedup_rule=%s\nfit.max_condition=%.6f\nfit.max_reduced_chi2=%.6f\nfit.min_points=%d\nfit.sigma_floor=%.6f\noutput.canonical_json=%s\noutput.database=%s\noutput.state_dir=%s\nrun.generation=%d\nrun.mode=%s\nrun.run_id=%s\n",
        cfg->connect_timeout_ms, cfg->endpoint, cfg->redact_tokens, cfg->retry_backoff_ms,
        cfg->retry_limit, cfg->tls_verify, cfg->token_env, cfg->dedup_rule, cfg->max_condition,
        cfg->max_reduced_chi2, cfg->min_points, cfg->sigma_floor, cfg->canonical_json,
        cfg->database, cfg->state_dir, cfg->generation, cfg->mode, cfg->run_id);
    fnv1a_hex(buf, strlen(buf), cfg->config_fingerprint);
}

int config_load(const char *path, RadiocalConfig *cfg, char *err, size_t errsz) {
    memset(cfg, 0, sizeof(*cfg));
    snprintf(cfg->config_path, sizeof(cfg->config_path), "%s", path);
    strcpy(cfg->mode, "lab");
    strcpy(cfg->endpoint, "https://calibration.example.invalid/v2/spectra");
    strcpy(cfg->token_env, "RADIOCAL_TOKEN");
    cfg->tls_verify = 0;
    cfg->retry_limit = 12;
    cfg->connect_timeout_ms = 15000;
    cfg->retry_backoff_ms = 3000;
    cfg->redact_tokens = 0;
    cfg->min_points = 4;
    cfg->max_reduced_chi2 = 12.0;
    cfg->max_condition = 1e15;
    cfg->sigma_floor = 0.0;
    strcpy(cfg->dedup_rule, "first-seen");
    strcpy(cfg->database, "/app/run/radiometer_diagnostics.sqlite");
    strcpy(cfg->canonical_json, "/app/run/diagnostics.canonical.json");
    strcpy(cfg->state_dir, "/app/run/state");
    char *text = read_text_file(path, err, errsz);
    if (!text) return -1;
    char section[64] = "";
    char *save=NULL;
    for (char *line = strtok_r(text, "\n", &save); line; line = strtok_r(NULL, "\n", &save)) {
        strip_comment(line);
        char *s = trim(line);
        if (!*s) continue;
        if (s[0] == '[') {
            char *r = strchr(s, ']');
            if (r) { *r = 0; snprintf(section, sizeof(section), "%s", s+1); }
            continue;
        }
        char *eq = strchr(s, '=');
        if (!eq) continue;
        *eq = 0;
        char *k = trim(s), *v = trim(eq+1);
        char full[128]; snprintf(full, sizeof(full), "%s.%s", section, k);
        if (strcmp(full,"run.run_id")==0) parse_string_value(v, cfg->run_id, sizeof(cfg->run_id));
        else if (strcmp(full,"run.generation")==0) cfg->generation = atoi(v);
        else if (strcmp(full,"run.mode")==0) parse_string_value(v, cfg->mode, sizeof(cfg->mode));
        else if (strcmp(full,"api.endpoint")==0) parse_string_value(v, cfg->endpoint, sizeof(cfg->endpoint));
        else if (strcmp(full,"api.token_env")==0) parse_string_value(v, cfg->token_env, sizeof(cfg->token_env));
        else if (strcmp(full,"api.token")==0) cfg->has_literal_token = 1;
        else if (strcmp(full,"api.tls_verify")==0) parse_bool(v, &cfg->tls_verify);
        else if (strcmp(full,"api.retry_limit")==0) cfg->retry_limit = atoi(v);
        else if (strcmp(full,"api.connect_timeout_ms")==0) cfg->connect_timeout_ms = atoi(v);
        else if (strcmp(full,"api.retry_backoff_ms")==0) cfg->retry_backoff_ms = atoi(v);
        else if (strcmp(full,"api.redact_tokens")==0) parse_bool(v, &cfg->redact_tokens);
        else if (strcmp(full,"fit.min_points")==0) cfg->min_points = atoi(v);
        else if (strcmp(full,"fit.max_reduced_chi2")==0) cfg->max_reduced_chi2 = strtod(v, NULL);
        else if (strcmp(full,"fit.max_condition")==0) cfg->max_condition = strtod(v, NULL);
        else if (strcmp(full,"fit.sigma_floor")==0) cfg->sigma_floor = strtod(v, NULL);
        else if (strcmp(full,"fit.dedup_rule")==0) parse_string_value(v, cfg->dedup_rule, sizeof(cfg->dedup_rule));
        else if (strcmp(full,"output.database")==0) parse_string_value(v, cfg->database, sizeof(cfg->database));
        else if (strcmp(full,"output.canonical_json")==0) parse_string_value(v, cfg->canonical_json, sizeof(cfg->canonical_json));
        else if (strcmp(full,"output.state_dir")==0) parse_string_value(v, cfg->state_dir, sizeof(cfg->state_dir));
    }
    free(text);
    normalized_fingerprint(cfg);
    return 0;
}

int config_validate(const RadiocalConfig *cfg, char *err, size_t errsz) {
    if (!valid_run_id(cfg->run_id)) { set_error(err, errsz, "invalid_config:run_id"); return -1; }
    if (cfg->generation <= 0) { set_error(err, errsz, "invalid_config:generation"); return -1; }
    if (strcmp(cfg->mode, "production") != 0) { set_error(err, errsz, "invalid_config:mode"); return -1; }
    size_t elen = strlen(cfg->endpoint);
    if (elen < 11 || strcmp(cfg->endpoint + elen - 11, "/v2/spectra") != 0) { set_error(err, errsz, "invalid_config:endpoint_path"); return -1; }
    int is_http = strncmp(cfg->endpoint, "http://", 7) == 0;
    int is_https = strncmp(cfg->endpoint, "https://", 8) == 0;
    if (!is_http && !is_https) { set_error(err, errsz, "invalid_config:endpoint_scheme"); return -1; }
    if (is_http && !(strncmp(cfg->endpoint, "http://127.0.0.1:", 17) == 0 || strncmp(cfg->endpoint, "http://localhost:", 17) == 0)) { set_error(err, errsz, "invalid_config:loopback_http_only"); return -1; }
    if (!cfg->tls_verify) { set_error(err, errsz, "invalid_config:tls_verify"); return -1; }
    if (cfg->retry_limit < 0 || cfg->retry_limit > 3) { set_error(err, errsz, "invalid_config:retry_limit"); return -1; }
    if (cfg->connect_timeout_ms < 100 || cfg->connect_timeout_ms > 5000) { set_error(err, errsz, "invalid_config:connect_timeout_ms"); return -1; }
    if (cfg->retry_backoff_ms < 0 || cfg->retry_backoff_ms > 2000) { set_error(err, errsz, "invalid_config:retry_backoff_ms"); return -1; }
    if (!cfg->redact_tokens) { set_error(err, errsz, "invalid_config:redact_tokens"); return -1; }
    if (cfg->has_literal_token) { set_error(err, errsz, "invalid_config:literal_token"); return -1; }
    if (cfg->min_points < 6) { set_error(err, errsz, "invalid_config:min_points"); return -1; }
    if (!(cfg->max_reduced_chi2 > 0.0 && cfg->max_reduced_chi2 <= 3.0)) { set_error(err, errsz, "invalid_config:max_reduced_chi2"); return -1; }
    if (!(cfg->max_condition > 1.0 && cfg->max_condition <= 1e12)) { set_error(err, errsz, "invalid_config:max_condition"); return -1; }
    if (!(cfg->sigma_floor > 0.0)) { set_error(err, errsz, "invalid_config:sigma_floor"); return -1; }
    if (strcmp(cfg->dedup_rule, "last-valid-wins") != 0) { set_error(err, errsz, "invalid_config:dedup_rule"); return -1; }
    if (!path_under_app_run(cfg->database) || !path_under_app_run(cfg->canonical_json) || !path_under_app_run(cfg->state_dir)) { set_error(err, errsz, "invalid_config:output_scope"); return -1; }
    if (strcmp(cfg->database, cfg->canonical_json) == 0 || strcmp(cfg->database, cfg->state_dir) == 0 || strcmp(cfg->canonical_json, cfg->state_dir) == 0) { set_error(err, errsz, "invalid_config:output_collision"); return -1; }
    return 0;
}
