
#include "radiocal.h"
#include <sqlite3.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static int exec_sql(sqlite3 *db, const char *sql, char *err, size_t errsz) {
    char *msg=NULL; int rc=sqlite3_exec(db, sql, NULL, NULL, &msg);
    if(rc!=SQLITE_OK){ set_error(err,errsz,"sqlite_exec:%s", msg?msg:"unknown"); sqlite3_free(msg); return -1; }
    return 0;
}
int persist_database(const RadiocalConfig *cfg, const SpectraResponse *resp, const FitResult *fit, const char *output_digest, char *err, size_t errsz) {
    if (ensure_parent_dir(cfg->database, err, errsz) != 0) return -1;
    char tmp[1024]; snprintf(tmp, sizeof(tmp), "%s.tmp", cfg->database); unlink(tmp);
    sqlite3 *db=NULL;
    if(sqlite3_open(tmp,&db)!=SQLITE_OK){ set_error(err,errsz,"sqlite_open:%s",tmp); return -1; }
    const char *schema =
        "PRAGMA journal_mode=OFF;"
        "CREATE TABLE runs(run_id TEXT PRIMARY KEY,generation INTEGER,config_fingerprint TEXT,source_digest TEXT,output_digest TEXT,status TEXT,observation_count INTEGER,invalid_count INTEGER,duplicate_count INTEGER,reduced_chi2 REAL,condition_estimate REAL,created_utc TEXT);"
        "CREATE TABLE observations(run_id TEXT,seq INTEGER,wavelength_nm REAL,signal REAL,uncertainty REAL,fitted_signal REAL,residual REAL,weight REAL,PRIMARY KEY(run_id,wavelength_nm));"
        "CREATE TABLE invalid_observations(run_id TEXT,source_index INTEGER,seq INTEGER,wavelength_nm REAL,reason TEXT);"
        "CREATE TABLE config_audit(run_id TEXT,key TEXT,value TEXT,PRIMARY KEY(run_id,key));";
    if(exec_sql(db,schema,err,errsz)!=0){ sqlite3_close(db); unlink(tmp); return -1; }
    sqlite3_stmt *st=NULL;
    sqlite3_prepare_v2(db,"INSERT INTO runs VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",-1,&st,NULL);
    sqlite3_bind_text(st,1,cfg->run_id,-1,SQLITE_STATIC); sqlite3_bind_int(st,2,cfg->generation);
    sqlite3_bind_text(st,3,cfg->config_fingerprint,-1,SQLITE_STATIC); sqlite3_bind_text(st,4,resp->source_digest,-1,SQLITE_STATIC);
    sqlite3_bind_text(st,5,output_digest,-1,SQLITE_STATIC); sqlite3_bind_text(st,6,"complete",-1,SQLITE_STATIC);
    sqlite3_bind_int(st,7,(int)resp->observation_count); sqlite3_bind_int(st,8,(int)resp->invalid_count); sqlite3_bind_int(st,9,resp->duplicate_count);
    sqlite3_bind_double(st,10,fit->reduced_chi2); sqlite3_bind_double(st,11,fit->condition_estimate); sqlite3_bind_text(st,12,"1970-01-01T00:00:00Z",-1,SQLITE_STATIC);
    if(sqlite3_step(st)!=SQLITE_DONE){ set_error(err,errsz,"sqlite_insert:runs"); sqlite3_finalize(st); sqlite3_close(db); unlink(tmp); return -1; } sqlite3_finalize(st);
    sqlite3_prepare_v2(db,"INSERT INTO observations VALUES(?,?,?,?,?,?,?,?)",-1,&st,NULL);
    for(size_t i=0;i<resp->observation_count;i++){
        const Observation *o=&resp->observations[i]; sqlite3_reset(st); sqlite3_clear_bindings(st);
        sqlite3_bind_text(st,1,cfg->run_id,-1,SQLITE_STATIC); sqlite3_bind_int(st,2,o->seq); sqlite3_bind_double(st,3,o->wavelength_nm); sqlite3_bind_double(st,4,o->signal);
        sqlite3_bind_double(st,5,o->sigma_used); sqlite3_bind_double(st,6,o->fitted_signal); sqlite3_bind_double(st,7,o->residual); sqlite3_bind_double(st,8,o->weight);
        if(sqlite3_step(st)!=SQLITE_DONE){ set_error(err,errsz,"sqlite_insert:observations"); sqlite3_finalize(st); sqlite3_close(db); unlink(tmp); return -1; }
    }
    sqlite3_finalize(st);
    sqlite3_prepare_v2(db,"INSERT INTO invalid_observations VALUES(?,?,?,?,?)",-1,&st,NULL);
    for(size_t i=0;i<resp->invalid_count;i++){
        const InvalidObservation *iv=&resp->invalids[i]; sqlite3_reset(st); sqlite3_clear_bindings(st);
        sqlite3_bind_text(st,1,cfg->run_id,-1,SQLITE_STATIC); sqlite3_bind_int(st,2,iv->source_index); sqlite3_bind_int(st,3,iv->seq); sqlite3_bind_double(st,4,iv->wavelength_nm); sqlite3_bind_text(st,5,iv->reason,-1,SQLITE_STATIC);
        if(sqlite3_step(st)!=SQLITE_DONE){ set_error(err,errsz,"sqlite_insert:invalid"); sqlite3_finalize(st); sqlite3_close(db); unlink(tmp); return -1; }
    }
    sqlite3_finalize(st);
    sqlite3_prepare_v2(db,"INSERT INTO config_audit VALUES(?,?,?)",-1,&st,NULL);
    const char *keys[] = {"api.redact_tokens","api.retry_limit","api.tls_verify","fit.dedup_rule","fit.max_reduced_chi2","fit.min_points","fit.sigma_floor"};
    char vals[7][80];
    snprintf(vals[0],80,"%d",cfg->redact_tokens); snprintf(vals[1],80,"%d",cfg->retry_limit); snprintf(vals[2],80,"%d",cfg->tls_verify);
    snprintf(vals[3],80,"%s",cfg->dedup_rule); snprintf(vals[4],80,"%.6f",cfg->max_reduced_chi2); snprintf(vals[5],80,"%d",cfg->min_points); snprintf(vals[6],80,"%.6f",cfg->sigma_floor);
    for(int i=0;i<7;i++){ sqlite3_reset(st); sqlite3_clear_bindings(st); sqlite3_bind_text(st,1,cfg->run_id,-1,SQLITE_STATIC); sqlite3_bind_text(st,2,keys[i],-1,SQLITE_STATIC); sqlite3_bind_text(st,3,vals[i],-1,SQLITE_STATIC); if(sqlite3_step(st)!=SQLITE_DONE){ set_error(err,errsz,"sqlite_insert:audit"); sqlite3_finalize(st); sqlite3_close(db); unlink(tmp); return -1; }}
    sqlite3_finalize(st);
    sqlite3_close(db);
    if(rename(tmp,cfg->database)!=0){ unlink(tmp); set_error(err,errsz,"promote_db_failed"); return -1; }
    return 0;
}
