
#define _POSIX_C_SOURCE 200809L
#include "radiocal.h"
#include <errno.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <unistd.h>

void set_error(char *err, size_t errsz, const char *fmt, ...) {
    if (!err || errsz == 0) return;
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(err, errsz, fmt, ap);
    va_end(ap);
}

char *read_text_file(const char *path, char *err, size_t errsz) {
    FILE *f = fopen(path, "rb");
    if (!f) { set_error(err, errsz, "open_failed:%s", path); return NULL; }
    if (fseek(f, 0, SEEK_END) != 0) { fclose(f); set_error(err, errsz, "seek_failed:%s", path); return NULL; }
    long len = ftell(f);
    if (len < 0) { fclose(f); set_error(err, errsz, "tell_failed:%s", path); return NULL; }
    rewind(f);
    char *buf = calloc((size_t)len + 1, 1);
    if (!buf) { fclose(f); set_error(err, errsz, "alloc_failed"); return NULL; }
    size_t got = fread(buf, 1, (size_t)len, f);
    fclose(f);
    buf[got] = '\0';
    return buf;
}

static int mkdir_one(const char *path) {
    if (!path || !*path) return 0;
    if (mkdir(path, 0775) == 0) return 0;
    if (errno == EEXIST) return 0;
    return -1;
}

int ensure_dir(const char *path, char *err, size_t errsz) {
    char tmp[1024];
    if (!path || strlen(path) >= sizeof(tmp)) { set_error(err, errsz, "bad_dir"); return -1; }
    strcpy(tmp, path);
    size_t n = strlen(tmp);
    if (n > 1 && tmp[n-1] == '/') tmp[n-1] = 0;
    for (char *p = tmp + 1; *p; ++p) {
        if (*p == '/') { *p = 0; if (mkdir_one(tmp) != 0) { set_error(err, errsz, "mkdir_failed:%s", tmp); return -1; } *p = '/'; }
    }
    if (mkdir_one(tmp) != 0) { set_error(err, errsz, "mkdir_failed:%s", tmp); return -1; }
    return 0;
}

int ensure_parent_dir(const char *path, char *err, size_t errsz) {
    char tmp[1024];
    if (!path || strlen(path) >= sizeof(tmp)) { set_error(err, errsz, "bad_path"); return -1; }
    strcpy(tmp, path);
    char *slash = strrchr(tmp, '/');
    if (!slash) return 0;
    if (slash == tmp) return 0;
    *slash = 0;
    return ensure_dir(tmp, err, errsz);
}

int write_text_file_atomic(const char *path, const char *content, char *err, size_t errsz) {
    if (ensure_parent_dir(path, err, errsz) != 0) return -1;
    char tmp[1100];
    if (snprintf(tmp, sizeof(tmp), "%s.tmp", path) >= (int)sizeof(tmp)) { set_error(err, errsz, "tmp_path_too_long"); return -1; }
    FILE *f = fopen(tmp, "wb");
    if (!f) { set_error(err, errsz, "open_tmp_failed:%s", tmp); return -1; }
    size_t len = strlen(content);
    if (fwrite(content, 1, len, f) != len) { fclose(f); unlink(tmp); set_error(err, errsz, "write_tmp_failed:%s", tmp); return -1; }
    if (fclose(f) != 0) { unlink(tmp); set_error(err, errsz, "close_tmp_failed:%s", tmp); return -1; }
    if (rename(tmp, path) != 0) { unlink(tmp); set_error(err, errsz, "promote_failed:%s", path); return -1; }
    return 0;
}

void fnv1a_hex(const void *data, size_t len, char out[32]) {
    const unsigned char *p = (const unsigned char *)data;
    uint64_t h = 1469598103934665603ULL;
    for (size_t i = 0; i < len; ++i) { h ^= (uint64_t)p[i]; h *= 1099511628211ULL; }
    snprintf(out, 32, "%016llx", (unsigned long long)h);
}

int has_parent_segment(const char *path) {
    if (!path) return 1;
    if (strcmp(path, "..") == 0) return 1;
    if (strncmp(path, "../", 3) == 0) return 1;
    if (strstr(path, "/../") != NULL) return 1;
    size_t n = strlen(path);
    return n >= 3 && strcmp(path + n - 3, "/..") == 0;
}

int path_under_app_run(const char *path) {
    return path && strncmp(path, "/app/run/", 9) == 0 && !has_parent_segment(path);
}
