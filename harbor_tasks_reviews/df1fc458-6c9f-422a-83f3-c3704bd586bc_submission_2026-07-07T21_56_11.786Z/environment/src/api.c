#define _POSIX_C_SOURCE 200809L
#include "radiocal.h"
#include <curl/curl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

typedef struct { char *data; size_t len; } Buf;
static size_t write_cb(char *ptr, size_t size, size_t nmemb, void *userdata) {
    size_t n = size * nmemb;
    Buf *b = (Buf *)userdata;
    char *p = realloc(b->data, b->len + n + 1);
    if (!p) return 0;
    b->data = p;
    memcpy(b->data + b->len, ptr, n);
    b->len += n;
    b->data[b->len] = 0;
    return n;
}

int api_fetch(const RadiocalConfig *cfg, char **body, char *err, size_t errsz) {
    *body = NULL;
    CURLcode global = curl_global_init(CURL_GLOBAL_DEFAULT);
    if (global != CURLE_OK) { set_error(err, errsz, "curl_global_failed"); return -1; }
    const char *token = getenv(cfg->token_env);
    char auth[1024];
    struct curl_slist *headers = NULL;
    headers = curl_slist_append(headers, "Content-Type: application/json");
    if (token && *token) {
        snprintf(auth, sizeof(auth), "Authorization: Bearer %s", token);
        headers = curl_slist_append(headers, auth);
    }
    char payload[256];
    snprintf(payload, sizeof(payload), "{\"run_id\":\"%s\",\"generation\":%d}", cfg->run_id, cfg->generation);
    for (int attempt = 0; attempt <= cfg->retry_limit; ++attempt) {
        CURL *curl = curl_easy_init();
        if (!curl) { curl_slist_free_all(headers); set_error(err, errsz, "curl_init_failed"); return -1; }
        Buf b = {0};
        curl_easy_setopt(curl, CURLOPT_URL, cfg->endpoint);
        curl_easy_setopt(curl, CURLOPT_POST, 1L);
        curl_easy_setopt(curl, CURLOPT_POSTFIELDS, payload);
        curl_easy_setopt(curl, CURLOPT_HTTPHEADER, headers);
        curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, write_cb);
        curl_easy_setopt(curl, CURLOPT_WRITEDATA, &b);
        curl_easy_setopt(curl, CURLOPT_CONNECTTIMEOUT_MS, (long)cfg->connect_timeout_ms);
        curl_easy_setopt(curl, CURLOPT_TIMEOUT_MS, (long)(cfg->connect_timeout_ms + 5000));
        curl_easy_setopt(curl, CURLOPT_SSL_VERIFYPEER, cfg->tls_verify ? 1L : 0L);
        curl_easy_setopt(curl, CURLOPT_SSL_VERIFYHOST, cfg->tls_verify ? 2L : 0L);
        CURLcode rc = curl_easy_perform(curl);
        long status = 0;
        curl_easy_getinfo(curl, CURLINFO_RESPONSE_CODE, &status);
        curl_easy_cleanup(curl);
        if (rc == CURLE_OK && status >= 200 && status < 300 && b.data) {
            curl_slist_free_all(headers);
            *body = b.data;
            return 0;
        }
        free(b.data);
        if (attempt < cfg->retry_limit && cfg->retry_backoff_ms > 0) {
            struct timespec delay;
            delay.tv_sec = cfg->retry_backoff_ms / 1000;
            delay.tv_nsec = (long)(cfg->retry_backoff_ms % 1000) * 1000000L;
            nanosleep(&delay, NULL);
        }
    }
    curl_slist_free_all(headers);
    set_error(err, errsz, "api_fetch_failed:redacted_endpoint");
    return -1;
}
