/* bench_alloc -- micro-benchmark used during engine development.
 * Allocates and frees a fixed number of hot-tier slots and prints the
 * total free count at the end.  Built only when explicitly invoked. */
#include "../alloc/pool.h"

#include <stdio.h>
#include <time.h>

#define BENCH_ITERS 1024

int main(void)
{
    pool_t p;
    void* slot;
    int i;
    struct timespec t0, t1;

    if (pool_init(&p) != 0) {
        fprintf(stderr, "init failed\n");
        return 1;
    }
    clock_gettime(CLOCK_MONOTONIC, &t0);
    for (i = 0; i < BENCH_ITERS; ++i) {
        slot = alloc_hot(&p);
        if (!slot) break;
        free_hot(&p, slot);
    }
    clock_gettime(CLOCK_MONOTONIC, &t1);
    double secs = (t1.tv_sec - t0.tv_sec) + (t1.tv_nsec - t0.tv_nsec) / 1e9;
    fprintf(stderr, "completed=%d secs=%.6f\n", i, secs);
    pool_destroy(&p);
    return 0;
}
