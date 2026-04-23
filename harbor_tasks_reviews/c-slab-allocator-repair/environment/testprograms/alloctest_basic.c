/*
 * alloctest_basic.c — basic alloc/free cycle tests
 *
 * Validates allocation cycles, freelist integrity, zero-initialisation,
 * pointer alignment, and slot reuse after free.
 *
 * Expected output when all bugs fixed:
 *   PASS basic_cycle
 *   PASS alloc_zero
 *   PASS alignment_check
 *   PASS reuse_after_free
 *
 * Exit 0 on all pass, 1 on any failure.
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include "slab.h"
#include "pool.h"

#define HEAP_SIZE (8 * 1024 * 1024)

static int failures = 0;

#define EXPECT(cond, msg) do { \
    if (!(cond)) { fprintf(stderr, "FAIL %s: %s\n", __func__, msg); failures++; } \
    else { printf("PASS %s\n", __func__); } \
} while(0)

static void test_basic_cycle(void)
{
    void *p = slab_malloc(64);
    if (!p) { fprintf(stderr, "FAIL test_basic_cycle: alloc returned NULL\n"); failures++; return; }
    memset(p, 0xAB, 64);
    slab_free(p);

    /* Second alloc should reuse the freed slot */
    void *q = slab_malloc(64);
    if (!q) { fprintf(stderr, "FAIL test_basic_cycle: second alloc returned NULL\n"); failures++; return; }
    memset(q, 0xCD, 64);
    slab_free(q);
    printf("PASS test_basic_cycle\n");
}

static void test_alloc_zero(void)
{
    void *p = slab_calloc(1, 128);
    EXPECT(p != NULL, "calloc returned NULL");
    if (!p) return;
    int ok = 1;
    for (int i = 0; i < 128; i++) if (((uint8_t *)p)[i] != 0) { ok = 0; break; }
    EXPECT(ok, "calloc memory not zeroed");
    slab_free(p);
}

static void test_alignment_check(void)
{
    /* Allocations must be at least 8-byte aligned */
    for (int i = 0; i < 16; i++) {
        void *p = slab_malloc(32);
        if (!p) { fprintf(stderr, "FAIL test_alignment_check: alloc %d NULL\n", i); failures++; return; }
        if ((uintptr_t)p % 8 != 0) {
            fprintf(stderr, "FAIL test_alignment_check: ptr %p not 8-aligned\n", p);
            failures++;
            slab_free(p);
            return;
        }
        slab_free(p);
    }
    printf("PASS test_alignment_check\n");
}

static void test_reuse_after_free(void)
{
    /* Repeatedly alloc-free to ensure freelist cycling works */
    void *ptrs[8];
    for (int round = 0; round < 10; round++) {
        for (int i = 0; i < 8; i++) {
            ptrs[i] = slab_malloc(16);
            if (!ptrs[i]) {
                fprintf(stderr, "FAIL test_reuse_after_free: alloc NULL round %d i %d\n", round, i);
                failures++;
                return;
            }
            memset(ptrs[i], round & 0xFF, 16);
        }
        for (int i = 0; i < 8; i++) slab_free(ptrs[i]);
    }
    printf("PASS test_reuse_after_free\n");
}

static void test_pool_commit_limit(void)
{
    FILE *pp = popen("/app/bin/poolprobe", "r");
    if (!pp) {
        fprintf(stderr, "FAIL test_pool_commit_limit: cannot run poolprobe\n");
        failures++;
        return;
    }
    unsigned expected = 0;
    if (fscanf(pp, "POOL_COMMIT_MAX=%u", &expected) != 1 || expected == 0) {
        pclose(pp);
        fprintf(stderr, "FAIL test_pool_commit_limit: bad poolprobe output\n");
        failures++;
        return;
    }
    pclose(pp);

    object_pool_t *pool = pool_create("ptest", 32, 256);
    if (!pool) {
        fprintf(stderr, "FAIL test_pool_commit_limit: pool_create failed\n");
        failures++;
        return;
    }

    void *ptrs[256];
    unsigned got = 0;
    for (unsigned i = 0; i < 256; i++) {
        ptrs[i] = pool_get(pool);
        if (!ptrs[i]) break;
        got++;
    }
    for (unsigned i = 0; i < got; i++) pool_put(pool, ptrs[i]);
    pool_destroy(pool);

    if (got != expected) {
        fprintf(stderr, "FAIL test_pool_commit_limit: committed %u objects, expected %u\n",
                got, expected);
        failures++;
        return;
    }
    printf("PASS test_pool_commit_limit\n");
}

int main(void)
{
    if (slab_init(HEAP_SIZE) != 0) {
        fprintf(stderr, "slab_init failed\n");
        return 1;
    }
    test_basic_cycle();
    test_alloc_zero();
    test_alignment_check();
    test_reuse_after_free();
    test_pool_commit_limit();
    slab_destroy();
    return failures ? 1 : 0;
}
