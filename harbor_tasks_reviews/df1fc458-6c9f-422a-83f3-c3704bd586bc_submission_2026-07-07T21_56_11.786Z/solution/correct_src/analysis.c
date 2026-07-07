#define _POSIX_C_SOURCE 200809L
#include "radiocal.h"
#include <ctype.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const char *find_key(const char *obj, const char *key) {
    char pat[64]; snprintf(pat, sizeof(pat), "\"%s\"", key);
    return strstr(obj, pat);
}
static int get_number(const char *obj, const char *key, double *out) {
    const char *p = find_key(obj, key); if (!p) return 0;
    p = strchr(p, ':'); if (!p) return 0; p++;
    while (*p && isspace((unsigned char)*p)) p++;
    char *end=NULL; double v = strtod(p, &end);
    if (end == p) return 0; *out = v; return 1;
}
static int get_int(const char *obj, const char *key, int *out) { double d; if (!get_number(obj,key,&d)) return 0; *out=(int)d; return 1; }
static int get_string(const char *obj, const char *key, char *out, size_t outsz) {
    const char *p = find_key(obj, key); if (!p) return 0;
    p = strchr(p, ':'); if (!p) return 0; p++;
    while (*p && isspace((unsigned char)*p)) p++;
    if (*p != '"') return 0; p++;
    size_t i=0;
    while (*p && *p != '"' && i + 1 < outsz) out[i++] = *p++;
    out[i]=0;
    return *p == '"';
}
static void invalid_add(SpectraResponse *r, int idx, int seq, double wl, const char *reason) {
    InvalidObservation *p = realloc(r->invalids, (r->invalid_count + 1) * sizeof(*p));
    if (!p) return;
    r->invalids = p;
    InvalidObservation *iv = &r->invalids[r->invalid_count++];
    iv->source_index = idx; iv->seq = seq; iv->wavelength_nm = wl;
    snprintf(iv->reason, sizeof(iv->reason), "%s", reason);
}
static void obs_add_or_replace(SpectraResponse *r, Observation o) {
    for (size_t i=0;i<r->observation_count;i++) {
        if (fabs(r->observations[i].wavelength_nm - o.wavelength_nm) < 1e-9) {
            if (o.seq >= r->observations[i].seq) r->observations[i] = o;
            r->duplicate_count++;
            return;
        }
    }
    Observation *p = realloc(r->observations, (r->observation_count + 1) * sizeof(*p));
    if (!p) return;
    r->observations = p;
    r->observations[r->observation_count++] = o;
}
static int cmp_obs(const void *a, const void *b) {
    const Observation *x=(const Observation*)a, *y=(const Observation*)b;
    if (x->wavelength_nm < y->wavelength_nm) return -1;
    if (x->wavelength_nm > y->wavelength_nm) return 1;
    return x->seq - y->seq;
}
int parse_spectra(const char *body, const RadiocalConfig *cfg, SpectraResponse *resp, char *err, size_t errsz) {
    memset(resp,0,sizeof(*resp));
    resp->body = strdup(body ? body : "");
    fnv1a_hex(body, strlen(body), resp->source_digest);
    if (!get_string(body, "run_id", resp->run_id, sizeof(resp->run_id))) { set_error(err, errsz, "response_schema:run_id"); return -1; }
    if (!get_int(body, "generation", &resp->generation)) { set_error(err, errsz, "response_schema:generation"); return -1; }
    if (strcmp(resp->run_id, cfg->run_id) != 0 || resp->generation != cfg->generation) { set_error(err, errsz, "response_identity_mismatch"); return -1; }
    const char *arr = strstr(body, "\"observations\"");
    if (!arr) { set_error(err, errsz, "response_schema:observations"); return -1; }
    const char *p = strchr(arr, '['); if (!p) { set_error(err, errsz, "response_schema:array"); return -1; }
    int idx = 0;
    while ((p = strchr(p, '{')) != NULL) {
        const char *e = strchr(p, '}'); if (!e) break;
        size_t len = (size_t)(e - p + 1);
        char *obj = malloc(len + 1); if (!obj) break;
        memcpy(obj,p,len); obj[len]=0; idx++;
        Observation o; memset(&o,0,sizeof(o)); o.source_index = idx;
        char quality[64] = "";
        int ok = get_int(obj,"seq",&o.seq) && get_number(obj,"wavelength_nm",&o.wavelength_nm) && get_number(obj,"signal",&o.signal) && get_number(obj,"uncertainty",&o.uncertainty) && get_string(obj,"quality",quality,sizeof(quality));
        if (!ok) invalid_add(resp, idx, o.seq, o.wavelength_nm, "malformed");
        else if (strcmp(quality,"accepted") != 0) invalid_add(resp, idx, o.seq, o.wavelength_nm, "quality");
        else if (o.seq <= 0) invalid_add(resp, idx, o.seq, o.wavelength_nm, "seq");
        else if (o.wavelength_nm < 250.0 || o.wavelength_nm > 2400.0) invalid_add(resp, idx, o.seq, o.wavelength_nm, "wavelength");
        else if (!(o.signal > 0.0)) invalid_add(resp, idx, o.seq, o.wavelength_nm, "signal");
        else if (!(o.uncertainty > 0.0)) invalid_add(resp, idx, o.seq, o.wavelength_nm, "uncertainty");
        else { o.sigma_used = o.uncertainty < cfg->sigma_floor ? cfg->sigma_floor : o.uncertainty; o.weight = 1.0/(o.sigma_used*o.sigma_used); obs_add_or_replace(resp, o); }
        free(obj); p = e + 1;
    }
    qsort(resp->observations, resp->observation_count, sizeof(Observation), cmp_obs);
    return 0;
}
void spectra_free(SpectraResponse *resp) {
    if (!resp) return;
    free(resp->observations); free(resp->invalids); free(resp->body);
    memset(resp,0,sizeof(*resp));
}
static int solve3(double a[3][4], double x[3]) {
    for (int i=0;i<3;i++) {
        int piv=i; double best=fabs(a[i][i]);
        for (int r=i+1;r<3;r++) if (fabs(a[r][i])>best) { best=fabs(a[r][i]); piv=r; }
        if (best < 1e-18) return -1;
        if (piv!=i) for(int c=i;c<4;c++){ double t=a[i][c]; a[i][c]=a[piv][c]; a[piv][c]=t; }
        double div=a[i][i]; for(int c=i;c<4;c++) a[i][c]/=div;
        for(int r=0;r<3;r++) if(r!=i){ double f=a[r][i]; for(int c=i;c<4;c++) a[r][c]-=f*a[i][c]; }
    }
    x[0]=a[0][3]; x[1]=a[1][3]; x[2]=a[2][3]; return 0;
}
int fit_observations(Observation *obs, size_t n, const RadiocalConfig *cfg, FitResult *fit, char *err, size_t errsz) {
    memset(fit,0,sizeof(*fit));
    if ((int)n < cfg->min_points) { set_error(err, errsz, "fit_rejected:min_points"); return -1; }
    double m[3][4]={{0}};
    double diag[3]={0};
    for(size_t i=0;i<n;i++){
        double x=(obs[i].wavelength_nm-555.0)/1000.0;
        double v[3]={1.0,x,x*x}; double w=obs[i].weight;
        for(int r=0;r<3;r++) { for(int c=0;c<3;c++) m[r][c]+=w*v[r]*v[c]; m[r][3]+=w*v[r]*obs[i].signal; }
    }
    for(int i=0;i<3;i++) diag[i]=fabs(m[i][i]);
    double mx=diag[0], mn=diag[0]; for(int i=1;i<3;i++){ if(diag[i]>mx)mx=diag[i]; if(diag[i]<mn)mn=diag[i]; }
    fit->condition_estimate = mn > 0 ? mx/mn : 1e99;
    double coef[3];
    if (solve3(m, coef) != 0) { set_error(err, errsz, "fit_rejected:singular"); return -1; }
    fit->beta0=coef[0]; fit->beta1=coef[1]; fit->beta2=coef[2];
    for(size_t i=0;i<n;i++){
        double x=(obs[i].wavelength_nm-555.0)/1000.0;
        obs[i].fitted_signal=fit->beta0 + fit->beta1*x + fit->beta2*x*x;
        obs[i].residual=obs[i].signal - obs[i].fitted_signal;
        fit->chi2 += (obs[i].residual/obs[i].sigma_used)*(obs[i].residual/obs[i].sigma_used);
    }
    fit->dof=(int)n-3;
    if (fit->dof <= 0) { set_error(err, errsz, "fit_rejected:dof"); return -1; }
    fit->reduced_chi2 = fit->chi2 / (double)fit->dof;
    if (fit->reduced_chi2 > cfg->max_reduced_chi2) { set_error(err, errsz, "fit_rejected:reduced_chi2"); return -1; }
    if (fit->condition_estimate > cfg->max_condition) { set_error(err, errsz, "fit_rejected:condition"); return -1; }
    return 0;
}
