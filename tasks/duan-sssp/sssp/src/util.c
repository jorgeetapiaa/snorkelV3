#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "util.h"
#include "graph.h"

/* Reconstruct path from source to vertex v */
void reconstruct_path(int v, int *path, int *path_len) {
    int len = 0;
    int temp[10000]; /* temporary storage */
    
    int curr = v;
    while (Pred[curr] != curr && len < 10000) {
        temp[len++] = curr;
        curr = Pred[curr];
    }
    temp[len++] = curr; /* add source */
    
    /* Reverse to get path from source to v */
    for (int i = 0; i < len; i++) {
        path[i] = temp[len - 1 - i];
    }
    *path_len = len;
}

/* Lexicographic path comparison.
 * Tuple: ⟨l, α, v_α, v_{α-1}, …, v_1⟩
 * where l = d̂[v], α = depth, v_i are vertices on path
 */
int path_compare(int u, int v) {
    /* Compare distances first */
    if (dhat[u] < dhat[v]) return -1;
    if (dhat[u] > dhat[v]) return 1;
    
    /* Distances equal, compare depths */
    if (DepthAlpha[u] < DepthAlpha[v]) return -1;
    if (DepthAlpha[u] > DepthAlpha[v]) return 1;
    
    /* Reconstruct paths and compare lexicographically */
    int path_u[10000], path_v[10000];
    int len_u, len_v;
    
    reconstruct_path(u, path_u, &len_u);
    reconstruct_path(v, path_v, &len_v);
    
    /* Compare paths vertex by vertex (excluding source) */
    int min_len = len_u < len_v ? len_u : len_v;
    for (int i = 1; i < min_len; i++) {
        if (path_u[i] < path_v[i]) return -1;
        if (path_u[i] > path_v[i]) return 1;
    }
    
    /* Paths are equal up to min_len */
    if (len_u < len_v) return -1;
    if (len_u > len_v) return 1;
    
    return 0;
}

/* Relax edge to vertex v via predecessor pred with distance new_dist.
 * Updates if new distance is better according to lexicographic ordering.
 */
int relax_edge(int v, int pred, double new_dist) {
    /* If new distance is strictly better, always update */
    if (new_dist < dhat[v]) {
        dhat[v] = new_dist;
        Pred[v] = pred;
        DepthAlpha[v] = DepthAlpha[pred] + 1;
        return 1;
    }
    
    /* If distances are equal, use lexicographic comparison */
    if (new_dist == dhat[v]) {
        /* Temporarily update to compare paths */
        double old_dist = dhat[v];
        int old_pred = Pred[v];
        int old_depth = DepthAlpha[v];
        
        dhat[v] = new_dist;
        Pred[v] = pred;
        DepthAlpha[v] = DepthAlpha[pred] + 1;
        
        /* Compare old path vs new path to v */
        /* We need to compare paths, but v's path has changed.
         * Instead, compare predecessor paths and v itself.
         */
        
        /* Simpler approach: compare pred to old_pred's paths, then break tie by vertex ID */
        int cmp = path_compare(pred, old_pred);
        if (cmp < 0) {
            /* New path is lexicographically smaller, keep it */
            return 1;
        } else {
            /* Restore old values */
            dhat[v] = old_dist;
            Pred[v] = old_pred;
            DepthAlpha[v] = old_depth;
            return 0;
        }
    }
    
    return 0;
}

