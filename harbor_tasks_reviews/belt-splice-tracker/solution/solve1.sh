#!/bin/bash
# solve1.sh — Oracle: write the full C source and compile the binary.
# Milestone 1 covers store + query subcommands, but the full binary
# is built here so milestones 2 and 3 can use it.
set -euo pipefail

cat > /app/src/main.c << 'CEOF'
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <cjson/cJSON.h>
#include "splice_store.h"

/* ── helpers ─────────────────────────────────────────────────────── */

static char *read_file(const char *path) {
    FILE *f = fopen(path, "rb");
    if (!f) { fprintf(stderr, "cannot open %s\n", path); exit(1); }
    fseek(f, 0, SEEK_END);
    long len = ftell(f);
    rewind(f);
    char *buf = malloc(len + 1);
    fread(buf, 1, len, f);
    buf[len] = '\0';
    fclose(f);
    return buf;
}

static void sled_put(SledDB *db, const char *key, const char *val) {
    sled_insert(db, (const uint8_t *)key, strlen(key),
                (const uint8_t *)val, strlen(val));
}

static char *sled_fetch(SledDB *db, const char *key) {
    uint8_t *val = NULL;
    size_t vlen = 0;
    int rc = sled_get(db, (const uint8_t *)key, strlen(key), &val, &vlen);
    if (rc != 0) return NULL;
    char *s = malloc(vlen + 1);
    memcpy(s, val, vlen);
    s[vlen] = '\0';
    sled_free_value(val, vlen);
    return s;
}

/* ── CSV line parser (modifies line in place) ────────────────────── */

#define MAX_COLS 16
static int csv_split(char *line, char *cols[], int max) {
    int n = 0;
    char *p = line;
    while (*p && n < max) {
        cols[n++] = p;
        char *comma = strchr(p, ',');
        if (comma) { *comma = '\0'; p = comma + 1; }
        else break;
    }
    return n;
}

/* ── store subcommand ────────────────────────────────────────────── */

static void cmd_store(int argc, char **argv) {
    const char *db_path = NULL, *belt_cfg = NULL;
    const char *splices = NULL, *tension = NULL, *temperature = NULL;
    for (int i = 0; i < argc; i++) {
        if (!strcmp(argv[i], "--db") && i+1 < argc) db_path = argv[++i];
        else if (!strcmp(argv[i], "--belt-config") && i+1 < argc) belt_cfg = argv[++i];
        else if (!strcmp(argv[i], "--splices") && i+1 < argc) splices = argv[++i];
        else if (!strcmp(argv[i], "--tension") && i+1 < argc) tension = argv[++i];
        else if (!strcmp(argv[i], "--temperature") && i+1 < argc) temperature = argv[++i];
    }
    if (!db_path || !belt_cfg || !splices || !tension || !temperature) {
        fprintf(stderr, "store: missing arguments\n"); exit(1);
    }

    SledDB *db = sled_open(db_path);
    if (!db) { fprintf(stderr, "cannot open db\n"); exit(1); }

    /* belt config */
    char *bcfg = read_file(belt_cfg);
    cJSON *bj = cJSON_Parse(bcfg);
    const char *belt_id = cJSON_GetObjectItem(bj, "belt_id")->valuestring;
    char key[256];
    snprintf(key, sizeof(key), "belt:%s", belt_id);
    sled_put(db, key, bcfg);

    /* splices */
    FILE *f = fopen(splices, "r");
    char line[1024];
    fgets(line, sizeof(line), f); /* skip header */
    while (fgets(line, sizeof(line), f)) {
        line[strcspn(line, "\r\n")] = '\0';
        if (!*line) continue;
        char *cols[MAX_COLS];
        csv_split(line, cols, MAX_COLS);
        cJSON *sj = cJSON_CreateObject();
        cJSON_AddStringToObject(sj, "splice_id", cols[0]);
        cJSON_AddStringToObject(sj, "belt_id", cols[1]);
        cJSON_AddNumberToObject(sj, "position_m", atof(cols[2]));
        cJSON_AddStringToObject(sj, "type", cols[3]);
        cJSON_AddNumberToObject(sj, "tensile_strength_mpa", atof(cols[4]));
        char *json = cJSON_PrintUnformatted(sj);
        snprintf(key, sizeof(key), "splice:%s", cols[0]);
        sled_put(db, key, json);
        /* index: belt->splice mapping */
        snprintf(key, sizeof(key), "belt_splice:%s:%s", cols[1], cols[0]);
        sled_put(db, key, cols[0]);
        free(json);
        cJSON_Delete(sj);
    }
    fclose(f);

    /* tension */
    f = fopen(tension, "r");
    fgets(line, sizeof(line), f);
    int tidx = 0;
    while (fgets(line, sizeof(line), f)) {
        line[strcspn(line, "\r\n")] = '\0';
        if (!*line) continue;
        char *cols[MAX_COLS];
        csv_split(line, cols, MAX_COLS);
        snprintf(key, sizeof(key), "tension:%s:%06d", cols[1], tidx);
        char val[256];
        snprintf(val, sizeof(val), "%s,%s", cols[0], cols[2]);
        sled_put(db, key, val);
        tidx++;
    }
    fclose(f);
    /* store count */
    snprintf(key, sizeof(key), "tension_count:%s", belt_id);
    char cnt[32]; snprintf(cnt, sizeof(cnt), "%d", tidx);
    sled_put(db, key, cnt);

    /* temperature */
    f = fopen(temperature, "r");
    fgets(line, sizeof(line), f);
    tidx = 0;
    while (fgets(line, sizeof(line), f)) {
        line[strcspn(line, "\r\n")] = '\0';
        if (!*line) continue;
        char *cols[MAX_COLS];
        csv_split(line, cols, MAX_COLS);
        snprintf(key, sizeof(key), "temp:%s:%06d", cols[1], tidx);
        char val[256];
        snprintf(val, sizeof(val), "%s,%s", cols[0], cols[2]);
        sled_put(db, key, val);
        tidx++;
    }
    fclose(f);
    snprintf(key, sizeof(key), "temp_count:%s", belt_id);
    snprintf(cnt, sizeof(cnt), "%d", tidx);
    sled_put(db, key, cnt);

    sled_flush(db);
    sled_close(db);
    cJSON_Delete(bj);
    free(bcfg);
}

/* ── query subcommand ────────────────────────────────────────────── */

static void cmd_query(int argc, char **argv) {
    const char *db_path = NULL, *splice_id = NULL;
    for (int i = 0; i < argc; i++) {
        if (!strcmp(argv[i], "--db") && i+1 < argc) db_path = argv[++i];
        else if (!strcmp(argv[i], "--splice") && i+1 < argc) splice_id = argv[++i];
    }
    if (!db_path || !splice_id) {
        fprintf(stderr, "query: missing arguments\n"); exit(1);
    }
    SledDB *db = sled_open(db_path);
    char key[256];
    snprintf(key, sizeof(key), "splice:%s", splice_id);
    char *val = sled_fetch(db, key);
    if (!val) { fprintf(stderr, "splice not found\n"); sled_close(db); exit(1); }
    printf("%s\n", val);
    free(val);
    sled_close(db);
}

/* ── wohler params ───────────────────────────────────────────────── */

typedef struct {
    double s_ref, m, t_threshold, alpha;
} WohlerParams;

static WohlerParams get_wohler(const char *splice_type) {
    char *raw = read_file("/app/data/wohler_params.json");
    cJSON *root = cJSON_Parse(raw);
    cJSON *tp = cJSON_GetObjectItem(root, splice_type);
    WohlerParams wp;
    wp.s_ref = cJSON_GetObjectItem(tp, "s_ref_mpa")->valuedouble;
    wp.m = cJSON_GetObjectItem(tp, "m")->valuedouble;
    wp.t_threshold = cJSON_GetObjectItem(tp, "t_threshold_c")->valuedouble;
    wp.alpha = cJSON_GetObjectItem(tp, "alpha")->valuedouble;
    cJSON_Delete(root);
    free(raw);
    return wp;
}

/* ── compute subcommand ──────────────────────────────────────────── */

static void cmd_compute(int argc, char **argv) {
    const char *db_path = NULL, *belt_id = NULL, *output = NULL;
    for (int i = 0; i < argc; i++) {
        if (!strcmp(argv[i], "--db") && i+1 < argc) db_path = argv[++i];
        else if (!strcmp(argv[i], "--belt") && i+1 < argc) belt_id = argv[++i];
        else if (!strcmp(argv[i], "--output") && i+1 < argc) output = argv[++i];
    }
    if (!db_path || !belt_id || !output) {
        fprintf(stderr, "compute: missing arguments\n"); exit(1);
    }

    SledDB *db = sled_open(db_path);

    /* load belt config */
    char key[256];
    snprintf(key, sizeof(key), "belt:%s", belt_id);
    char *bcfg = sled_fetch(db, key);
    if (!bcfg) { fprintf(stderr, "belt not found\n"); exit(1); }
    cJSON *bj = cJSON_Parse(bcfg);
    double width = cJSON_GetObjectItem(bj, "width_mm")->valuedouble;
    double thick = cJSON_GetObjectItem(bj, "thickness_mm")->valuedouble;
    double area = width * thick;
    cJSON_Delete(bj);
    free(bcfg);

    /* load tension readings */
    snprintf(key, sizeof(key), "tension_count:%s", belt_id);
    char *cnt_s = sled_fetch(db, key);
    int n_tension = atoi(cnt_s);
    free(cnt_s);

    double *tensions = malloc(n_tension * sizeof(double));
    char **tension_ts = malloc(n_tension * sizeof(char *));
    for (int i = 0; i < n_tension; i++) {
        snprintf(key, sizeof(key), "tension:%s:%06d", belt_id, i);
        char *val = sled_fetch(db, key);
        char *comma = strchr(val, ',');
        *comma = '\0';
        tension_ts[i] = strdup(val);
        tensions[i] = atof(comma + 1);
        free(val);
    }

    /* compute mean and std for spike detection */
    double sum = 0, sum2 = 0;
    for (int i = 0; i < n_tension; i++) {
        sum += tensions[i];
        sum2 += tensions[i] * tensions[i];
    }
    double mean = sum / n_tension;
    double variance = sum2 / n_tension - mean * mean;
    double std = sqrt(variance);
    double spike_threshold = mean + 3.0 * std;

    /* load temperature readings */
    snprintf(key, sizeof(key), "temp_count:%s", belt_id);
    cnt_s = sled_fetch(db, key);
    int n_temp = atoi(cnt_s);
    free(cnt_s);

    double *temps = malloc(n_temp * sizeof(double));
    char **temp_ts = malloc(n_temp * sizeof(char *));
    for (int i = 0; i < n_temp; i++) {
        snprintf(key, sizeof(key), "temp:%s:%06d", belt_id, i);
        char *val = sled_fetch(db, key);
        char *comma = strchr(val, ',');
        *comma = '\0';
        temp_ts[i] = strdup(val);
        temps[i] = atof(comma + 1);
        free(val);
    }

    /* find splices for this belt by probing the index keys */
    char splice_ids[64][16];
    int n_splices = 0;
    for (int i = 1; i <= 999 && n_splices < 64; i++) {
        char sid[16];
        snprintf(sid, sizeof(sid), "S%03d", i);
        snprintf(key, sizeof(key), "belt_splice:%s:%s", belt_id, sid);
        char *v = sled_fetch(db, key);
        if (v) {
            strncpy(splice_ids[n_splices], sid, 15);
            splice_ids[n_splices][15] = '\0';
            n_splices++;
            free(v);
        }
    }

    {

        /* compute fatigue for each splice */
        cJSON *arr = cJSON_CreateArray();
        for (int s = 0; s < n_splices; s++) {
            snprintf(key, sizeof(key), "splice:%s", splice_ids[s]);
            char *sj = sled_fetch(db, key);
            cJSON *sp = cJSON_Parse(sj);
            const char *stype = cJSON_GetObjectItem(sp, "type")->valuestring;
            WohlerParams wp = get_wohler(stype);

            double damage = 0.0;
            for (int r = 0; r < n_tension; r++) {
                double stress = tensions[r] / area;
                if (stress <= 0) continue;
                double nf = pow(wp.s_ref / stress, wp.m);
                double d = 1.0 / nf;

                /* spike check */
                if (tensions[r] > spike_threshold) {
                    d *= 2.0;
                }

                /* temperature correction: find matching temp reading */
                /* match by index (timestamps are aligned) */
                if (r < n_temp && temps[r] > wp.t_threshold) {
                    d *= 1.0 + wp.alpha * (temps[r] - wp.t_threshold);
                }

                damage += d;
            }

            double remaining = (1.0 - damage) * 100.0;
            if (remaining < 0) remaining = 0.0;

            cJSON *obj = cJSON_CreateObject();
            cJSON_AddStringToObject(obj, "splice_id", splice_ids[s]);
            cJSON_AddNumberToObject(obj, "damage", damage);
            cJSON_AddNumberToObject(obj, "remaining_life_pct", remaining);
            cJSON_AddItemToArray(arr, obj);

            cJSON_Delete(sp);
            free(sj);
        }

        /* write output */
        char *out_str = cJSON_PrintUnformatted(arr);
        FILE *of = fopen(output, "w");
        fprintf(of, "%s\n", out_str);
        fclose(of);
        free(out_str);
        cJSON_Delete(arr);
    }

    /* cleanup */
    for (int i = 0; i < n_tension; i++) free(tension_ts[i]);
    for (int i = 0; i < n_temp; i++) free(temp_ts[i]);
    free(tensions); free(tension_ts);
    free(temps); free(temp_ts);
    sled_close(db);
}

/* ── report subcommand ───────────────────────────────────────────── */

static void cmd_report(int argc, char **argv) {
    const char *db_path = NULL, *belt_id = NULL, *output = NULL;
    for (int i = 0; i < argc; i++) {
        if (!strcmp(argv[i], "--db") && i+1 < argc) db_path = argv[++i];
        else if (!strcmp(argv[i], "--belt") && i+1 < argc) belt_id = argv[++i];
        else if (!strcmp(argv[i], "--output") && i+1 < argc) output = argv[++i];
    }
    if (!db_path || !belt_id || !output) {
        fprintf(stderr, "report: missing arguments\n"); exit(1);
    }

    /* first run compute to get fatigue data */
    char compute_out[256];
    snprintf(compute_out, sizeof(compute_out), "/tmp/fatigue_%s.json", belt_id);

    /* build compute args */
    char *cargv[] = {"--db", (char *)db_path, "--belt", (char *)belt_id,
                     "--output", compute_out};
    cmd_compute(6, cargv);

    /* read compute output */
    char *raw = read_file(compute_out);
    cJSON *fatigue = cJSON_Parse(raw);
    free(raw);

    int n = cJSON_GetArraySize(fatigue);

    /* sort by remaining_life_pct ascending (bubble sort, small N) */
    cJSON **items = malloc(n * sizeof(cJSON *));
    for (int i = 0; i < n; i++) items[i] = cJSON_GetArrayItem(fatigue, i);
    for (int i = 0; i < n - 1; i++) {
        for (int j = 0; j < n - 1 - i; j++) {
            double a = cJSON_GetObjectItem(items[j], "remaining_life_pct")->valuedouble;
            double b = cJSON_GetObjectItem(items[j+1], "remaining_life_pct")->valuedouble;
            if (a > b) { cJSON *tmp = items[j]; items[j] = items[j+1]; items[j+1] = tmp; }
        }
    }

    cJSON *report = cJSON_CreateObject();

    /* rankings */
    cJSON *rankings = cJSON_CreateArray();
    for (int i = 0; i < n; i++) {
        cJSON *obj = cJSON_CreateObject();
        cJSON_AddStringToObject(obj, "splice_id",
            cJSON_GetObjectItem(items[i], "splice_id")->valuestring);
        cJSON_AddNumberToObject(obj, "damage",
            cJSON_GetObjectItem(items[i], "damage")->valuedouble);
        cJSON_AddNumberToObject(obj, "remaining_life_pct",
            cJSON_GetObjectItem(items[i], "remaining_life_pct")->valuedouble);
        cJSON_AddItemToArray(rankings, obj);
    }
    cJSON_AddItemToObject(report, "rankings", rankings);

    /* alerts */
    cJSON *alerts = cJSON_CreateArray();
    for (int i = 0; i < n; i++) {
        double rl = cJSON_GetObjectItem(items[i], "remaining_life_pct")->valuedouble;
        if (rl < 30.0) {
            cJSON *obj = cJSON_CreateObject();
            cJSON_AddStringToObject(obj, "splice_id",
                cJSON_GetObjectItem(items[i], "splice_id")->valuestring);
            cJSON_AddNumberToObject(obj, "remaining_life_pct", rl);
            cJSON_AddItemToArray(alerts, obj);
        }
    }
    cJSON_AddItemToObject(report, "alerts", alerts);

    /* recommendations */
    cJSON *recs = cJSON_CreateArray();
    for (int i = 0; i < n; i++) {
        double d = cJSON_GetObjectItem(items[i], "damage")->valuedouble;
        if (d > 0.7) {
            double reduce = (d - 0.5) * 40.0;
            /* round to 1 decimal */
            reduce = round(reduce * 10.0) / 10.0;
            cJSON *obj = cJSON_CreateObject();
            cJSON_AddStringToObject(obj, "splice_id",
                cJSON_GetObjectItem(items[i], "splice_id")->valuestring);
            cJSON_AddNumberToObject(obj, "reduce_tension_pct", reduce);
            cJSON_AddItemToArray(recs, obj);
        }
    }
    cJSON_AddItemToObject(report, "recommendations", recs);

    char *out_str = cJSON_PrintUnformatted(report);
    FILE *of = fopen(output, "w");
    fprintf(of, "%s\n", out_str);
    fclose(of);
    free(out_str);
    cJSON_Delete(report);
    cJSON_Delete(fatigue);
    free(items);
}

/* ── main ────────────────────────────────────────────────────────── */

int main(int argc, char *argv[]) {
    if (argc < 2) {
        fprintf(stderr, "Usage: splice-tracker <store|query|compute|report> [options]\n");
        return 1;
    }
    const char *cmd = argv[1];
    if (!strcmp(cmd, "store")) cmd_store(argc - 2, argv + 2);
    else if (!strcmp(cmd, "query")) cmd_query(argc - 2, argv + 2);
    else if (!strcmp(cmd, "compute")) cmd_compute(argc - 2, argv + 2);
    else if (!strcmp(cmd, "report")) cmd_report(argc - 2, argv + 2);
    else { fprintf(stderr, "Unknown subcommand: %s\n", cmd); return 1; }
    return 0;
}
CEOF

cd /app && make clean && make
