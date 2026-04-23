/*
 * alloctest_stats.c — statistics accounting correctness tests
 *
 * Validates that live_bytes tracks the true in-use byte count across
 * a sequence of realloc escalations and a batch alloc/free cycle.
 * After all memory is freed, live_bytes must be within ±256 of zero.
 *
 * Expected output when all bugs fixed:
 *   PASS stats_realloc_no_drift
 *   PASS stats_live_bytes_zero
 *
 * Exit 0 on all pass, 1 on any failure.
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include "slab.h"

#define HEAP_SIZE (8 * 1024 * 1024)

static int failures = 0;

static void test_stats_realloc_no_drift(void)
{
    slab_stats_reset();

    /* Escalate: 8 → 16 → 32 → 64 → 128 → 256 → 512 → 1024 → 2048 */
    void *p = slab_malloc(8);
    if (!p) { fprintf(stderr, "FAIL stats_realloc_no_drift: initial alloc\n"); failures++; return; }

    for (int i = 1; i <= 8; i++) {
        size_t new_sz = (size_t)8 << i;   /* 16, 32, 64, 128, 256, 512, 1024, 2048 */
        void *q = slab_realloc(p, new_sz);
        if (!q) {
            fprintf(stderr, "FAIL stats_realloc_no_drift: realloc to %zu\n", new_sz);
            failures++;
            slab_free(p);
            return;
        }
        p = q;
    }
    slab_free(p);

    slab_stats_snapshot_t snap;
    slab_stats_get(&snap);

    /*
     * Each realloc should record only the delta once.
     * After the final free, live_bytes must be at or near 0.
     */
    int64_t drift = (int64_t)snap.live_bytes;
    if (drift < -256 || drift > 256) {
        fprintf(stderr, "FAIL stats_realloc_no_drift: live_bytes drift = %lld "
                        "(expected < 256)\n", (long long)drift);
        failures++;
        return;
    }
    printf("PASS stats_realloc_no_drift\n");
}

static void test_stats_live_bytes_zero(void)
{
    slab_stats_reset();

    void *ptrs[16];
    for (int i = 0; i < 16; i++) {
        ptrs[i] = slab_malloc(64);
        if (!ptrs[i]) {
            fprintf(stderr, "FAIL stats_live_bytes_zero: alloc %d failed\n", i);
            failures++;
            return;
        }
        memset(ptrs[i], 0xAA, 64);
    }
    for (int i = 0; i < 16; i++) slab_free(ptrs[i]);

    slab_stats_snapshot_t snap;
    slab_stats_get(&snap);

    int64_t live = (int64_t)snap.live_bytes;
    if (live < -64 || live > 64) {
        fprintf(stderr, "FAIL stats_live_bytes_zero: live_bytes = %lld after all frees\n",
                (long long)live);
        failures++;
        return;
    }
    printf("PASS stats_live_bytes_zero\n");
}

int main(void)
{
    if (slab_init(HEAP_SIZE) != 0) {
        fprintf(stderr, "slab_init failed\n");
        return 1;
    }
    test_stats_realloc_no_drift();
    test_stats_live_bytes_zero();
    slab_destroy();
    return failures ? 1 : 0;
}
