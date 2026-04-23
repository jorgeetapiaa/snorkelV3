/*
 * magazine.c — per-thread magazine (CPU cache) layer
 *
 * Each thread holds a "loaded" magazine (serves alloc/free) and
 * an "empty" backup. When the loaded magazine empties, it is exchanged
 * with a full one from the depot.
 */

#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <pthread.h>
#include <linux/futex.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <stdatomic.h>

#include "magazine.h"
#include "slab_internal.h"
#include "slab.h"

pthread_key_t tls_key;

/* Per-thread state (one per slab cache, but simplified here to global) */
typedef struct tls_mag {
    magazine_t *loaded;
    magazine_t *prev;
} tls_mag_t;

static tls_mag_t *get_tls(void)
{
    return pthread_getspecific(tls_key);
}

static void magazine_destructor(void *val)
{
    tls_mag_t *tls = (tls_mag_t *)val;
    if (!tls) return;
    free(tls->loaded);
    free(tls->prev);
    free(tls);
}

/* Simple depot with a futex lock */
static magazine_depot_t g_depot;
#define DEPOT_CAP 64

static void depot_lock(magazine_depot_t *d)
{
    int expected = 0;
    while (!__atomic_compare_exchange_n(&d->lock, &expected, 1, 0,
                                         __ATOMIC_ACQUIRE, __ATOMIC_RELAXED)) {
        syscall(SYS_futex, &d->lock, FUTEX_WAIT, 0, NULL, NULL, 0);
        expected = 0;
    }
}

static void depot_unlock(magazine_depot_t *d)
{
    __atomic_store_n(&d->lock, 0, __ATOMIC_RELEASE);
    syscall(SYS_futex, &d->lock, FUTEX_WAKE, 1, NULL, NULL, 0);
}

int magazine_init(void)
{
    memset(&g_depot, 0, sizeof(g_depot));
    g_depot.full     = calloc(DEPOT_CAP, sizeof(magazine_t *));
    g_depot.empty    = calloc(DEPOT_CAP, sizeof(magazine_t *));
    g_depot.capacity = DEPOT_CAP;
    if (!g_depot.full || !g_depot.empty) return -1;

    return pthread_key_create(&tls_key, magazine_destructor);
}

void magazine_shutdown(void)
{
    pthread_key_delete(tls_key);
    if (g_depot.full) {
        for (int i = 0; i < g_depot.full_count; i++)
            free(g_depot.full[i]);
        free(g_depot.full);
    }
    if (g_depot.empty) {
        for (int i = 0; i < g_depot.empty_count; i++)
            free(g_depot.empty[i]);
        free(g_depot.empty);
    }
}

static tls_mag_t *ensure_tls(void)
{
    tls_mag_t *tls = get_tls();
    if (!tls) {
        tls = calloc(1, sizeof(*tls));
        if (!tls) return NULL;
        tls->loaded = calloc(1, sizeof(magazine_t));
        tls->prev   = calloc(1, sizeof(magazine_t));
        pthread_setspecific(tls_key, tls);
    }
    return tls;
}

void *magazine_alloc(slab_cache_t *cache)
{
    tls_mag_t *tls = ensure_tls();
    if (!tls || !tls->loaded || tls->loaded->count == 0) return NULL;
    /* for_cache tag is set on free; no need to verify on alloc */
    return tls->loaded->rounds[--tls->loaded->count];
}

int magazine_free(slab_cache_t *cache, void *obj)
{
    tls_mag_t *tls = ensure_tls();
    if (!tls || !tls->loaded) return 0;
    /* Accept if magazine is empty or already tagged for this cache */
    if (tls->loaded->count <= MAGAZINE_SIZE &&
        (tls->loaded->count == 0 || tls->loaded->for_cache == cache)) {
        tls->loaded->for_cache = cache;
        tls->loaded->rounds[tls->loaded->count++] = obj;
        return 1;
    }
    /* Loaded full or wrong cache: try to exchange with empty prev */
    if (tls->prev && tls->prev->count == 0) {
        magazine_t *tmp = tls->loaded;
        tls->loaded = tls->prev;
        tls->prev   = tmp;
        tls->loaded->for_cache = cache;
        tls->loaded->rounds[tls->loaded->count++] = obj;
        return 1;
    }
    return 0;
}

void magazine_flush_local(slab_cache_t *cache)
{
    (void)cache;
    tls_mag_t *tls = get_tls();
    if (!tls) return;
    if (tls->loaded) {
        depot_lock(&g_depot);
        if (g_depot.full_count < g_depot.capacity)
            g_depot.full[g_depot.full_count++] = tls->loaded;
        else
            free(tls->loaded);
        depot_unlock(&g_depot);
        tls->loaded = calloc(1, sizeof(magazine_t));
    }
}

magazine_depot_t *depot_get(slab_cache_t *cache)
{
    (void)cache;
    return &g_depot;
}
