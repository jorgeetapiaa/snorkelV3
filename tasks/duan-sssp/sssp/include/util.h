#ifndef UTIL_H
#define UTIL_H

#include <math.h>

/* Utility functions */

/* Lexicographic path comparison.
 * Compares paths to u and v using tuple:
 * ⟨l, α, v_α, v_{α-1}, …, v_1⟩
 * 
 * Returns:
 *   -1 if path to u < path to v
 *    0 if paths are equal
 *   +1 if path to u > path to v
 */
int path_compare(int u, int v);

/* Update distance estimate for vertex v with new distance new_dist via predecessor pred.
 * Uses lexicographic ordering for tie-breaking.
 * Returns 1 if distance was updated, 0 otherwise.
 */
int relax_edge(int v, int pred, double new_dist);

/* Helper: reconstruct path from source to vertex v */
void reconstruct_path(int v, int *path, int *path_len);

/* Min/max helpers */
static inline int min_int(int a, int b) { return a < b ? a : b; }
static inline int max_int(int a, int b) { return a > b ? a : b; }
static inline double min_double(double a, double b) { return a < b ? a : b; }

/* Floor of log base 2 */
static inline int floor_log2(int n) {
    int l = 0;
    while ((1 << (l + 1)) <= n) l++;
    return l;
}

/* Ceil of log base 2 */
static inline int ceil_log2(int n) {
    if (n <= 1) return 0;
    return floor_log2(n - 1) + 1;
}

#endif /* UTIL_H */

