/*
 * alloctest_canary.c — canary overflow detection tests
 *
 * Expected output when all bugs fixed:
 *   PASS canary_not_triggered_on_clean_obj
 *   PASS canary_detects_overflow
 *
 * Exit 0 on all pass, 1 on any failure.
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <signal.h>
#include <setjmp.h>
#include "slab.h"
#include "canary.h"

#define HEAP_SIZE (4 * 1024 * 1024)

static int failures = 0;
static sigjmp_buf abort_jmp;

static void sigabrt_handler(int sig)
{
    (void)sig;
    siglongjmp(abort_jmp, 1);
}

static void test_canary_not_triggered_on_clean_obj(void)
{
    slab_cache_t *cache = slab_cache_create("canary_test", 32, 8, CACHE_FLAG_CANARY);
    if (!cache) { fprintf(stderr, "FAIL: cache create failed\n"); failures++; return; }

    void *obj = slab_cache_alloc(cache);
    if (!obj) { fprintf(stderr, "FAIL: alloc failed\n"); failures++; slab_cache_destroy(cache); return; }

    memset(obj, 0x11, 32);  /* write only within bounds */
    /* Free should not abort */
    slab_cache_free(cache, obj);
    printf("PASS canary_not_triggered_on_clean_obj\n");
    slab_cache_destroy(cache);
}

static void test_canary_detects_overflow(void)
{
    slab_cache_t *cache = slab_cache_create("canary_overflow", 32, 8, CACHE_FLAG_CANARY);
    if (!cache) { fprintf(stderr, "FAIL: cache create failed\n"); failures++; return; }

    void *obj = slab_cache_alloc(cache);
    if (!obj) { fprintf(stderr, "FAIL: alloc failed\n"); failures++; slab_cache_destroy(cache); return; }

    /* Overflow: write to byte at offset 32 (the canary position) */
    ((uint8_t *)obj)[32] = ~canary_byte;  /* clobber the canary */

    /* slab_cache_free should detect this and abort() */
    struct sigaction sa = {0}, old;
    sa.sa_handler = sigabrt_handler;
    sigaction(SIGABRT, &sa, &old);

    int caught = 0;
    if (sigsetjmp(abort_jmp, 1) == 0) {
        slab_cache_free(cache, obj);
        /* If we reach here, canary was NOT detected — bug still present */
    } else {
        caught = 1;
    }
    sigaction(SIGABRT, &old, NULL);

    if (caught)
        printf("PASS canary_detects_overflow\n");
    else {
        fprintf(stderr, "FAIL canary_detects_overflow: overflow not caught\n");
        failures++;
    }
    slab_cache_destroy(cache);
}

int main(void)
{
    if (slab_init(HEAP_SIZE) != 0) {
        fprintf(stderr, "slab_init failed\n");
        return 1;
    }
    test_canary_not_triggered_on_clean_obj();
    test_canary_detects_overflow();
    slab_destroy();
    return failures ? 1 : 0;
}
