#ifndef POOL_H
#define POOL_H

#include <stddef.h>
#include <stdint.h>

/* Three-tier slab allocator for the simulation engine.
 *
 *   tier 0 (cold): rarely accessed entity archive blocks (long-lived).
 *   tier 1 (warm): per-frame transient buffers.
 *   tier 2 (hot ): per-entity component records (high churn).
 *
 * Each tier is a buddy-style allocator over a contiguous arena of slots.
 * Inside one tier the smallest unit is one slot; larger requests use
 * power-of-two groupings of contiguous slots.  Block indices carry the
 * tier base offset, so a block index alone uniquely identifies the slot
 * across tiers.
 */

#define POOL_NUM_TIERS         3
#define POOL_TIER_HOT          2
#define POOL_TIER_WARM         1
#define POOL_TIER_COLD         0

#define POOL_TIER_BASE_HOT     0
#define POOL_TIER_BASE_WARM    256
#define POOL_TIER_BASE_COLD    320

#define POOL_TIER_SLOTS_HOT    256
#define POOL_TIER_SLOTS_WARM   64
#define POOL_TIER_SLOTS_COLD   64

#define POOL_MAX_LEVEL         8     /* up to 256 slots per tier */
#define POOL_SLOT_BYTES        128   /* one entity record fits in one slot */

typedef struct pool_block pool_block_t;
struct pool_block {
    int            index;        /* tier-base-offset block index */
    int            level;        /* 0 = single slot, k = 2^k slots */
    pool_block_t*  next_free;
};

typedef struct {
    int            base;         /* tier base offset (POOL_TIER_BASE_*) */
    int            num_slots;    /* slot count for this tier */
    int            max_level;    /* highest power-of-two level supported */
    pool_block_t*  free_lists[POOL_MAX_LEVEL + 1];
    uint8_t*       arena;        /* contiguous bytes for this tier */
    pool_block_t*  block_meta;   /* parallel array of metadata, one per slot */
} pool_tier_t;

typedef struct {
    pool_tier_t tier[POOL_NUM_TIERS];
} pool_t;

/* Lifecycle. */
int   pool_init(pool_t* pool);
void  pool_destroy(pool_t* pool);

/* Hot-tier allocation: returns pointer to one slot from the hot tier or
 * NULL if exhausted.  The returned slot is NOT zeroed; callers must
 * initialise it before the next read. */
void* alloc_hot(pool_t* pool);
void  free_hot(pool_t* pool, void* ptr);

/* Generic tier allocation by level. */
void* pool_alloc(pool_t* pool, int tier_id, int level);
void  pool_free (pool_t* pool, int tier_id, void* ptr);

/* Free-block accounting helpers used by tests. */
int   pool_free_count(const pool_tier_t* tier, int level);
int   pool_total_free_slots(const pool_tier_t* tier);

#endif /* POOL_H */
