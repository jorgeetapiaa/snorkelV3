/*
 * alloctest_threaded.c — multi-threaded magazine / futex tests
 *
 * Expected output when all bugs fixed:
 *   PASS threaded_alloc_free
 *   PASS magazine_tls_flush
 *
 * Exit 0 on pass, 1 on failure.
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <pthread.h>
#include "slab.h"
#include "magazine.h"

#define HEAP_SIZE  (16 * 1024 * 1024)
#define NUM_THREADS 8
#define OPS_PER_THREAD 512

static int failures = 0;

typedef struct { int tid; int result; } thread_arg_t;

static void *worker(void *arg)
{
    thread_arg_t *a = arg;
    void *ptrs[16];

    for (int round = 0; round < OPS_PER_THREAD / 16; round++) {
        for (int i = 0; i < 16; i++) {
            ptrs[i] = slab_malloc(64);
            if (!ptrs[i]) { a->result = -1; return NULL; }
            memset(ptrs[i], a->tid & 0xFF, 64);
        }
        for (int i = 0; i < 16; i++) slab_free(ptrs[i]);
    }
    a->result = 0;
    return NULL;
}

static void test_threaded_alloc_free(void)
{
    pthread_t threads[NUM_THREADS];
    thread_arg_t args[NUM_THREADS];

    for (int i = 0; i < NUM_THREADS; i++) {
        args[i].tid = i; args[i].result = 0;
        pthread_create(&threads[i], NULL, worker, &args[i]);
    }
    for (int i = 0; i < NUM_THREADS; i++) {
        pthread_join(threads[i], NULL);
        if (args[i].result != 0) {
            fprintf(stderr, "FAIL threaded_alloc_free: thread %d failed\n", i);
            failures++;
            return;
        }
    }
    printf("PASS threaded_alloc_free\n");
}

typedef struct { slab_cache_t *cache; int alloc_count; int *leaked; } tls_arg_t;

static void *tls_worker(void *arg)
{
    tls_arg_t *a = arg;
    void *ptrs[32];
    for (int i = 0; i < 32; i++) {
        ptrs[i] = slab_cache_alloc(a->cache);
        if (!ptrs[i]) return NULL;
    }
    /* Free all back — they go into thread-local magazine */
    for (int i = 0; i < 32; i++) slab_cache_free(a->cache, ptrs[i]);
    /* Thread exits here; magazines should be flushed by TLS destructor */
    return NULL;
}

static void test_magazine_tls_flush(void)
{
    slab_cache_t *cache = slab_cache_create("tls_test", 64, 8, 0);
    if (!cache) { fprintf(stderr, "FAIL: cache create\n"); failures++; return; }

    slab_stats_reset();
    pthread_t t;
    tls_arg_t arg = { cache, 32, NULL };
    pthread_create(&t, NULL, tls_worker, &arg);
    pthread_join(t, NULL);

    /*
     * After the thread exits, its magazines should have been flushed
     * via the TLS destructor. If the destructor is not registered,
     * the objects sit in an unreachable magazine forever — total_frees
     * will be less than total_allocs when checking stats.
     */
    slab_stats_snapshot_t snap;
    slab_stats_get(&snap);

    /* We expect allocs == frees (objects returned via destructor path) */
    if (snap.total_allocs != snap.total_frees) {
        fprintf(stderr, "FAIL magazine_tls_flush: allocs=%llu frees=%llu "
                        "(TLS destructor not called?)\n",
                (unsigned long long)snap.total_allocs,
                (unsigned long long)snap.total_frees);
        failures++;
        slab_cache_destroy(cache);
        return;
    }
    printf("PASS magazine_tls_flush\n");
    slab_cache_destroy(cache);
}

int main(void)
{
    if (slab_init(HEAP_SIZE) != 0) {
        fprintf(stderr, "slab_init failed\n");
        return 1;
    }
    test_threaded_alloc_free();
    test_magazine_tls_flush();
    slab_destroy();
    return failures ? 1 : 0;
}
