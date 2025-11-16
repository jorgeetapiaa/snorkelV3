#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "bmssp.h"
#include "graph.h"
#include "frontier_ds.h"
#include "pivots.h"
#include "util.h"

/* Binary heap for base case (mini-Dijkstra) */
typedef struct {
    int *heap;
    int *pos;   /* pos[v] = position of v in heap, -1 if not in heap */
    int size;
    int capacity;
} MinHeap;

static MinHeap* heap_create(int capacity) {
    MinHeap *h = (MinHeap*)malloc(sizeof(MinHeap));
    h->heap = (int*)malloc(capacity * sizeof(int));
    h->pos = (int*)malloc(capacity * sizeof(int));
    h->size = 0;
    h->capacity = capacity;
    
    for (int i = 0; i < capacity; i++) {
        h->pos[i] = -1;
    }
    
    return h;
}

static void heap_free(MinHeap *h) {
    free(h->heap);
    free(h->pos);
    free(h);
}

static void heap_swap(MinHeap *h, int i, int j) {
    int temp = h->heap[i];
    h->heap[i] = h->heap[j];
    h->heap[j] = temp;
    
    h->pos[h->heap[i]] = i;
    h->pos[h->heap[j]] = j;
}

static void heap_bubble_up(MinHeap *h, int i) {
    while (i > 0) {
        int parent = (i - 1) / 2;
        if (dhat[h->heap[i]] < dhat[h->heap[parent]] ||
            (dhat[h->heap[i]] == dhat[h->heap[parent]] && path_compare(h->heap[i], h->heap[parent]) < 0)) {
            heap_swap(h, i, parent);
            i = parent;
        } else {
            break;
        }
    }
}

static void heap_bubble_down(MinHeap *h, int i) {
    while (1) {
        int left = 2 * i + 1;
        int right = 2 * i + 2;
        int smallest = i;
        
        if (left < h->size && (dhat[h->heap[left]] < dhat[h->heap[smallest]] ||
            (dhat[h->heap[left]] == dhat[h->heap[smallest]] && path_compare(h->heap[left], h->heap[smallest]) < 0))) {
            smallest = left;
        }
        
        if (right < h->size && (dhat[h->heap[right]] < dhat[h->heap[smallest]] ||
            (dhat[h->heap[right]] == dhat[h->heap[smallest]] && path_compare(h->heap[right], h->heap[smallest]) < 0))) {
            smallest = right;
        }
        
        if (smallest != i) {
            heap_swap(h, i, smallest);
            i = smallest;
        } else {
            break;
        }
    }
}

static void heap_insert(MinHeap *h, int v) {
    if (h->pos[v] != -1) {
        /* Already in heap, update position */
        heap_bubble_up(h, h->pos[v]);
        return;
    }
    
    h->heap[h->size] = v;
    h->pos[v] = h->size;
    h->size++;
    heap_bubble_up(h, h->size - 1);
}

static int heap_extract_min(MinHeap *h) {
    if (h->size == 0) return -1;
    
    int min_v = h->heap[0];
    h->pos[min_v] = -1;
    
    h->heap[0] = h->heap[h->size - 1];
    h->pos[h->heap[0]] = 0;
    h->size--;
    
    if (h->size > 0) {
        heap_bubble_down(h, 0);
    }
    
    return min_v;
}

static int heap_is_empty(MinHeap *h) {
    return h->size == 0;
}

/* Base case: Algorithm 2 from the paper */
void base_case(double B, const int *S, int Ssz,
               const Graph *G, int k,
               double *B_out, int **U_out, int *U_size_out) {
    
    
    int n = G->n;
    MinHeap *heap = heap_create(n);
    
    /* Initialize heap with sources */
    for (int i = 0; i < Ssz; i++) {
        if (S[i] >= 0 && S[i] < n && dhat[S[i]] < B) {
            heap_insert(heap, S[i]);
        }
    }
    
    /* Completed vertices */
    int *U = (int*)malloc(n * sizeof(int));
    int U_size = 0;
    int *completed = (int*)calloc(n, sizeof(int));
    
    /* Extract up to k+1 vertices */
    while (!heap_is_empty(heap) && U_size <= k) {
        int u = heap_extract_min(heap);
        
        if (dhat[u] >= B || completed[u]) continue;
        
        U[U_size++] = u;
        completed[u] = 1;
        
        /* Relax edges from u */
        Edge *e = G->adj[u];
        while (e) {
            double new_dist = dhat[u] + e->weight;
            if (new_dist < B) {
                if (relax_edge(e->to, u, new_dist)) {
                    heap_insert(heap, e->to);
                }
            }
            e = e->next;
        }
    }
    
    /* Determine B' */
    *B_out = B;
    if (!heap_is_empty(heap)) {
        int next_v = heap->heap[0];
        *B_out = dhat[next_v];
    }
    
    *U_out = U;
    *U_size_out = U_size;
    
    free(completed);
    heap_free(heap);
}

/* BMSSP: Algorithm 3 from the paper */
void BMSSP(int l, double B, const int *S, int Ssz,
           const Graph *G, int k, int t,
           double *B_out, int **U_out, int *U_size_out) {
    
    
    int n = G->n;
    
    /* Base case: l == 0 */
    if (l == 0) {
        base_case(B, S, Ssz, G, k, B_out, U_out, U_size_out);
        return;
    }
    
    /* Initialize data structure */
    int M = k;
    FrontierDS ds;
    ds_init(&ds, M, B, n);
    
    /* Add sources to DS */
    for (int i = 0; i < Ssz; i++) {
        if (S[i] >= 0 && S[i] < n && dhat[S[i]] < B) {
            ds_insert(&ds, S[i], dhat[S[i]]);
        }
    }
    
    /* Completed vertices */
    int *U = (int*)malloc(n * sizeof(int));
    int U_size = 0;
    int *completed = (int*)calloc(n, sizeof(int));
    
    double current_B = B;
    int threshold = k * (1 << (l * t));
    
    /* Main loop */
    while (!ds_is_empty(&ds)) {
        
        /* Check threshold */
        if (U_size >= threshold) {
            break;
        }
        
        /* Pull from DS */
        int *S_prime = (int*)malloc(M * sizeof(int));
        int S_prime_size;
        double B_prime;
        
        ds_pull(&ds, S_prime, &S_prime_size, &B_prime);
        
        if (S_prime_size == 0) {
            free(S_prime);
            break;
        }
        
        /* Recursively solve BMSSP(l-1, B', S') */
        int *U_i;
        int U_i_size;
        double B_i;
        
        BMSSP(l - 1, B_prime, S_prime, S_prime_size, G, k, t, &B_i, &U_i, &U_i_size);
        
        /* Add U_i to U */
        for (int j = 0; j < U_i_size; j++) {
            if (!completed[U_i[j]]) {
                U[U_size++] = U_i[j];
                completed[U_i[j]] = 1;
            }
        }
        
        /* Relax edges from U_i and update DS */
        KV *new_items = (KV*)malloc(G->m * sizeof(KV));
        int new_items_count = 0;
        
        for (int j = 0; j < U_i_size; j++) {
            int u = U_i[j];
            Edge *e = G->adj[u];
            
            while (e) {
                int v = e->to;
                double new_dist = dhat[u] + e->weight;
                if (new_dist < current_B && !completed[v]) {
                    relax_edge(v, u, new_dist);
                    
                    /* Add to DS if vertex has finite distance and isn't completed */
                    if (dhat[v] < INFINITY && !completed[v]) {
                        new_items[new_items_count].key = v;
                        new_items[new_items_count].val = dhat[v];
                        new_items_count++;
                    }
                }
                e = e->next;
            }
        }
        
        /* Batch prepend new items */
        if (new_items_count > 0) {
            ds_batch_prepend(&ds, new_items, new_items_count);
        }
        
        free(new_items);
        free(U_i);
        free(S_prime);
    }
    
    
    /* FindPivots if threshold exceeded */
    if (U_size >= threshold) {
        PivotResult *pr = find_pivots(current_B, S, Ssz, k, G);
        
        /* Process pivots */
        if (pr->Psz > 0) {
            /* Recursively solve for each pivot */
            for (int i = 0; i < pr->Psz; i++) {
                int pivot = pr->P[i];
                
                int *pivot_source = (int*)malloc(sizeof(int));
                pivot_source[0] = pivot;
                
                int *U_p;
                int U_p_size;
                double B_p;
                
                BMSSP(l, current_B, pivot_source, 1, G, k, t, &B_p, &U_p, &U_p_size);
                
                /* Add U_p to U */
                for (int j = 0; j < U_p_size; j++) {
                    if (!completed[U_p[j]]) {
                        U[U_size++] = U_p[j];
                        completed[U_p[j]] = 1;
                    }
                }
                
                free(U_p);
                free(pivot_source);
            }
        }
        
        pivot_result_free(pr);
    }
    
    
    *B_out = current_B;
    *U_out = U;
    *U_size_out = U_size;
    
    free(completed);
    ds_free(&ds);
}

