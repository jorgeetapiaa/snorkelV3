/*
 * alloctest_leak.c — buddy allocator coalescing test
 *
 * Allocates and frees a series of large blocks. After all frees,
 * the buddy allocator should have coalesced buddies and be able
 * to satisfy a single allocation spanning multiple original blocks.
 *
 * Expected output when all bugs fixed:
 *   PASS buddy_coalescing
 *
 * Exit 0 on pass, 1 on failure.
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "slab.h"
#include "buddy.h"
#include "slab_internal.h"

#define HEAP_SIZE (16 * 1024 * 1024)  /* 16 MiB */
#define BLOCK_SIZE (MIN_BLOCK_SIZE * 4)  /* 16 KiB blocks */
#define NUM_BLOCKS 64

static int failures = 0;

static void test_buddy_coalescing(void)
{
    /* Allocate many large blocks then free them all */
    void *ptrs[NUM_BLOCKS];
    memset(ptrs, 0, sizeof(ptrs));

    for (int i = 0; i < NUM_BLOCKS; i++) {
        ptrs[i] = slab_malloc(BLOCK_SIZE);
        if (!ptrs[i]) {
            fprintf(stderr, "FAIL buddy_coalescing: alloc %d failed\n", i);
            failures++;
            /* Free what we got */
            for (int j = 0; j < i; j++) slab_free(ptrs[j]);
            return;
        }
        memset(ptrs[i], 0xBB, BLOCK_SIZE);
    }

    for (int i = 0; i < NUM_BLOCKS; i++) slab_free(ptrs[i]);

    /*
     * After freeing all blocks, the buddy allocator should coalesce
     * buddies back into larger blocks. We check that we can re-allocate
     * a single large block (requiring coalesced space).
     * If coalescing is broken, the allocator will fail here
     * due to fragmentation.
     */
    size_t large = BLOCK_SIZE * (NUM_BLOCKS / 2);
    void *big = slab_malloc(large);
    if (!big) {
        fprintf(stderr, "FAIL buddy_coalescing: cannot alloc %zu bytes after coalesce "
                        "(buddy coalescing likely broken)\n", large);
        failures++;
        return;
    }
    slab_free(big);
    printf("PASS buddy_coalescing\n");
}

int main(void)
{
    if (slab_init(HEAP_SIZE) != 0) {
        fprintf(stderr, "slab_init failed\n");
        return 1;
    }
    test_buddy_coalescing();
    slab_destroy();
    return failures ? 1 : 0;
}
