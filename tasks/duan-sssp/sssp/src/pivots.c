#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "pivots.h"
#include "graph.h"
#include "util.h"

/* FindPivots: Algorithm 1 from the paper.
 * 
 * Runs k rounds of Bellman-Ford-style relaxations.
 * Builds forest F based on lexicographic ordering.
 * Returns pivot set P (roots with subtree size ≥ k) and witness set W.
 */

typedef struct {
    int *parent;      /* parent in forest F */
    int *subtree_size; /* size of subtree rooted at each vertex */
    int *in_W;        /* whether vertex is in witness set W */
} ForestInfo;

static void init_forest(ForestInfo *fi, int n) {
    fi->parent = (int*)malloc(n * sizeof(int));
    fi->subtree_size = (int*)malloc(n * sizeof(int));
    fi->in_W = (int*)calloc(n, sizeof(int));
    
    for (int i = 0; i < n; i++) {
        fi->parent[i] = -1; /* initially, no parent */
        fi->subtree_size[i] = 1; /* each vertex is its own subtree */
    }
}

static void free_forest(ForestInfo *fi) {
    free(fi->parent);
    free(fi->subtree_size);
    free(fi->in_W);
}

static int find_root(ForestInfo *fi, int v) __attribute__((unused));
static int find_root(ForestInfo *fi, int v) {
    while (fi->parent[v] != -1) {
        v = fi->parent[v];
    }
    return v;
}

static void update_subtree_sizes(ForestInfo *fi, int n) {
    /* Reset subtree sizes */
    for (int i = 0; i < n; i++) {
        fi->subtree_size[i] = 1;
    }
    
    /* Bottom-up traversal: add each node's size to its parent */
    for (int v = 0; v < n; v++) {
        if (fi->parent[v] != -1) {
            fi->subtree_size[fi->parent[v]] += fi->subtree_size[v];
        }
    }
}

PivotResult* find_pivots(double B, const int *S, int Ssz, int k, const Graph *G) {
    int n = G->n;
    
    /* Save original dhat values */
    double *dhat_orig = (double*)malloc(n * sizeof(double));
    int *Pred_orig = (int*)malloc(n * sizeof(int));
    int *DepthAlpha_orig = (int*)malloc(n * sizeof(int));
    
    memcpy(dhat_orig, dhat, n * sizeof(double));
    memcpy(Pred_orig, Pred, n * sizeof(int));
    memcpy(DepthAlpha_orig, DepthAlpha, n * sizeof(int));
    
    /* Initialize forest */
    ForestInfo fi;
    init_forest(&fi, n);
    
    /* Run k rounds */
    for (int round = 0; round < k; round++) {
        int *Wi = (int*)calloc(n, sizeof(int)); /* witnesses in this round */
        int Wi_count = 0;
        
        /* Relax edges from all vertices in S ∪ W */
        for (int i = 0; i < n; i++) {
            if (i < Ssz && S[i] >= 0 && S[i] < n) {
                /* Vertex is in S */
                if (dhat[S[i]] < B) {
                    /* Relax edges from S[i] */
                    Edge *e = G->adj[S[i]];
                    while (e) {
                        double new_dist = dhat[S[i]] + e->weight;
                        if (new_dist < B) {
                            if (relax_edge(e->to, S[i], new_dist)) {
                                Wi[e->to] = 1;
                                Wi_count++;
                            }
                        }
                        e = e->next;
                    }
                }
            }
            
            /* Also relax from vertices in W */
            if (fi.in_W[i]) {
                if (dhat[i] < B) {
                    Edge *e = G->adj[i];
                    while (e) {
                        double new_dist = dhat[i] + e->weight;
                        if (new_dist < B) {
                            if (relax_edge(e->to, i, new_dist)) {
                                Wi[e->to] = 1;
                                Wi_count++;
                            }
                        }
                        e = e->next;
                    }
                }
            }
        }
        
        /* Add Wi to W */
        for (int v = 0; v < n; v++) {
            if (Wi[v]) {
                fi.in_W[v] = 1;
            }
        }
        
        free(Wi);
    }
    
    /* Build forest F based on Pred[] and lexicographic ordering */
    for (int v = 0; v < n; v++) {
        if (Pred[v] != -1 && Pred[v] != v && dhat[v] < B) {
            /* Check if Pred[v] satisfies lexicographic equality condition */
            /* The condition is: dhat[v] == dhat[Pred[v]] + weight(Pred[v], v) */
            /* and path to v is lexicographically minimal */
            fi.parent[v] = Pred[v];
        }
    }
    
    /* Update subtree sizes */
    update_subtree_sizes(&fi, n);
    
    /* Select pivots: roots with subtree size ≥ k */
    int *P_temp = (int*)malloc(n * sizeof(int));
    int P_count = 0;
    
    for (int v = 0; v < n; v++) {
        if (fi.parent[v] == -1 && fi.subtree_size[v] >= k && dhat[v] < B) {
            P_temp[P_count++] = v;
        }
    }
    
    /* Count vertices in W */
    int W_count = 0;
    for (int v = 0; v < n; v++) {
        if (fi.in_W[v]) W_count++;
    }
    
    /* Prepare result */
    PivotResult *pr = (PivotResult*)malloc(sizeof(PivotResult));
    pr->Psz = P_count;
    pr->P = (int*)malloc(P_count * sizeof(int));
    memcpy(pr->P, P_temp, P_count * sizeof(int));
    
    pr->Wsz = W_count;
    pr->W = (int*)malloc(W_count * sizeof(int));
    int w_idx = 0;
    for (int v = 0; v < n; v++) {
        if (fi.in_W[v]) {
            pr->W[w_idx++] = v;
        }
    }
    
    /* Restore original dhat values */
    memcpy(dhat, dhat_orig, n * sizeof(double));
    memcpy(Pred, Pred_orig, n * sizeof(int));
    memcpy(DepthAlpha, DepthAlpha_orig, n * sizeof(int));
    
    free(dhat_orig);
    free(Pred_orig);
    free(DepthAlpha_orig);
    free(P_temp);
    free_forest(&fi);
    
    return pr;
}

void pivot_result_free(PivotResult *pr) {
    if (!pr) return;
    free(pr->P);
    free(pr->W);
    free(pr);
}

