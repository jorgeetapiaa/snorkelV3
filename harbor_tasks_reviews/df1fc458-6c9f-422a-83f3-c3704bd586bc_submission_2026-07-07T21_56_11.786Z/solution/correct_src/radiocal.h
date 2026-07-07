
#ifndef RADIOCAL_H
#define RADIOCAL_H
#include <stddef.h>

typedef struct {
    char run_id[80];
    int generation;
    char mode[32];
    char endpoint[512];
    char token_env[128];
    int tls_verify;
    int retry_limit;
    int connect_timeout_ms;
    int retry_backoff_ms;
    int redact_tokens;
    int has_literal_token;
    int min_points;
    double max_reduced_chi2;
    double max_condition;
    double sigma_floor;
    char dedup_rule[64];
    char database[512];
    char canonical_json[512];
    char state_dir[512];
    char config_path[512];
    char config_fingerprint[32];
} RadiocalConfig;

typedef struct {
    int seq;
    int source_index;
    double wavelength_nm;
    double signal;
    double uncertainty;
    double sigma_used;
    double fitted_signal;
    double residual;
    double weight;
} Observation;

typedef struct {
    int source_index;
    int seq;
    double wavelength_nm;
    char reason[80];
} InvalidObservation;

typedef struct {
    char run_id[80];
    int generation;
    Observation *observations;
    size_t observation_count;
    InvalidObservation *invalids;
    size_t invalid_count;
    int duplicate_count;
    char source_digest[32];
    char *body;
} SpectraResponse;

typedef struct {
    double beta0;
    double beta1;
    double beta2;
    double chi2;
    double reduced_chi2;
    double condition_estimate;
    int dof;
} FitResult;

int config_load(const char *path, RadiocalConfig *cfg, char *err, size_t errsz);
int config_validate(const RadiocalConfig *cfg, char *err, size_t errsz);
int api_fetch(const RadiocalConfig *cfg, char **body, char *err, size_t errsz);
int parse_spectra(const char *body, const RadiocalConfig *cfg, SpectraResponse *resp, char *err, size_t errsz);
void spectra_free(SpectraResponse *resp);
int fit_observations(Observation *obs, size_t n, const RadiocalConfig *cfg, FitResult *fit, char *err, size_t errsz);
int persist_database(const RadiocalConfig *cfg, const SpectraResponse *resp, const FitResult *fit, const char *output_digest, char *err, size_t errsz);
int write_canonical_json(const RadiocalConfig *cfg, const SpectraResponse *resp, const FitResult *fit, char *output_digest, char *err, size_t errsz);
int state_check(const RadiocalConfig *cfg, const char *source_digest, int rebuild, char *err, size_t errsz);
int state_write(const RadiocalConfig *cfg, const char *source_digest, const char *output_digest, char *err, size_t errsz);
void cleanup_outputs(const RadiocalConfig *cfg, int preserve_complete);
char *read_text_file(const char *path, char *err, size_t errsz);
int write_text_file_atomic(const char *path, const char *content, char *err, size_t errsz);
int ensure_parent_dir(const char *path, char *err, size_t errsz);
int ensure_dir(const char *path, char *err, size_t errsz);
void fnv1a_hex(const void *data, size_t len, char out[32]);
int path_under_app_run(const char *path);
int has_parent_segment(const char *path);
void set_error(char *err, size_t errsz, const char *fmt, ...);
#endif
