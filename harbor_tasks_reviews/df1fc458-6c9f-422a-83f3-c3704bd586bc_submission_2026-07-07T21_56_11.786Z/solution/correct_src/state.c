
#include "radiocal.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static void checkpoint_path(const RadiocalConfig *cfg, char *out, size_t outsz) { snprintf(out,outsz,"%s/checkpoint.json",cfg->state_dir); }
static int file_exists(const char *p) { return access(p,F_OK)==0; }
static int contains_field(const char *txt, const char *key, const char *val) {
    char pat[512]; snprintf(pat,sizeof(pat),"\"%s\":\"%s\"",key,val); return strstr(txt,pat)!=NULL;
}
int state_check(const RadiocalConfig *cfg, const char *source_digest, int rebuild, char *err, size_t errsz) {
    char cp[1024]; checkpoint_path(cfg,cp,sizeof(cp));
    if(!file_exists(cp)) return 1;
    char *txt=read_text_file(cp,err,errsz); if(!txt) return -1;
    int same_run=contains_field(txt,"run_id",cfg->run_id);
    int same_cfg=contains_field(txt,"config_fingerprint",cfg->config_fingerprint);
    int same_src=contains_field(txt,"source_digest",source_digest);
    int complete=contains_field(txt,"status","complete");
    int outputs=file_exists(cfg->database)&&file_exists(cfg->canonical_json);
    free(txt);
    if(complete && same_run && same_cfg && same_src && outputs && !rebuild) return 0;
    if(complete && same_run && (!same_cfg || !same_src) && !rebuild) { set_error(err,errsz,"state_conflict"); return -1; }
    return 1;
}
int state_write(const RadiocalConfig *cfg, const char *source_digest, const char *output_digest, char *err, size_t errsz) {
    if(ensure_dir(cfg->state_dir,err,errsz)!=0) return -1;
    char cp[1024]; checkpoint_path(cfg,cp,sizeof(cp));
    char body[2048];
    snprintf(body,sizeof(body),"{\"config_fingerprint\":\"%s\",\"generation\":%d,\"output_digest\":\"%s\",\"run_id\":\"%s\",\"schema_version\":1,\"source_digest\":\"%s\",\"status\":\"complete\"}\n",cfg->config_fingerprint,cfg->generation,output_digest,cfg->run_id,source_digest);
    return write_text_file_atomic(cp,body,err,errsz);
}
void cleanup_outputs(const RadiocalConfig *cfg, int preserve_complete) {
    char tmp[1024];
    snprintf(tmp,sizeof(tmp),"%s.tmp",cfg->database); unlink(tmp);
    snprintf(tmp,sizeof(tmp),"%s.tmp",cfg->canonical_json); unlink(tmp);
    if(!preserve_complete){ unlink(cfg->database); unlink(cfg->canonical_json); char cp[1024]; checkpoint_path(cfg,cp,sizeof(cp)); unlink(cp); }
}
int write_canonical_json(const RadiocalConfig *cfg, const SpectraResponse *resp, const FitResult *fit, char *output_digest, char *err, size_t errsz) {
    size_t cap = 4096 + resp->observation_count * 512; char *buf = calloc(cap,1); if(!buf){ set_error(err,errsz,"alloc_json"); return -1; }
    size_t off=0;
    off += snprintf(buf+off,cap-off,"{\n");
    off += snprintf(buf+off,cap-off,"  \"config_fingerprint\":\"%s\",\n",cfg->config_fingerprint);
    off += snprintf(buf+off,cap-off,"  \"diagnostics\":{\"condition_estimate\":%.6f,\"duplicate_count\":%d,\"invalid_count\":%zu,\"observation_count\":%zu,\"reduced_chi2\":%.6f,\"run_id\":\"%s\",\"source_digest\":\"%s\"},\n",fit->condition_estimate,resp->duplicate_count,resp->invalid_count,resp->observation_count,fit->reduced_chi2,cfg->run_id,resp->source_digest);
    off += snprintf(buf+off,cap-off,"  \"fit\":{\"beta0\":%.6f,\"beta1\":%.6f,\"beta2\":%.6f},\n",fit->beta0,fit->beta1,fit->beta2);
    off += snprintf(buf+off,cap-off,"  \"observations\":[");
    for(size_t i=0;i<resp->observation_count;i++){
        const Observation *o=&resp->observations[i];
        off += snprintf(buf+off,cap-off,"%s{\"fitted_signal\":%.6f,\"residual\":%.6f,\"seq\":%d,\"signal\":%.6f,\"uncertainty\":%.6f,\"wavelength_nm\":%.6f}",i?",":"",o->fitted_signal,o->residual,o->seq,o->signal,o->sigma_used,o->wavelength_nm);
    }
    off += snprintf(buf+off,cap-off,"],\n");
    off += snprintf(buf+off,cap-off,"  \"run_id\":\"%s\",\n",cfg->run_id);
    off += snprintf(buf+off,cap-off,"  \"schema_version\":1\n}");
    fnv1a_hex(buf, strlen(buf), output_digest);
    char *with_nl = calloc(strlen(buf)+2,1); if(!with_nl){ free(buf); set_error(err,errsz,"alloc_json_nl"); return -1; }
    sprintf(with_nl,"%s\n",buf);
    int rc=write_text_file_atomic(cfg->canonical_json,with_nl,err,errsz);
    free(buf); free(with_nl); return rc;
}
