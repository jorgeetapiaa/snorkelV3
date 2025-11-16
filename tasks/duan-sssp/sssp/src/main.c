#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include "graph.h"
#include "transform.h"
#include "bmssp.h"
#include "util.h"

/* Example graph for testing */
static Graph* create_example_graph(void) {
    /* Create a small graph with 8 vertices
     * 
     *     1.0     2.0
     *  0 ----> 1 ----> 2
     *  |       |       |
     *  | 3.0   | 1.5   | 2.5
     *  v       v       v
     *  3 ----> 4 ----> 5
     *     2.0     1.0
     *  |               |
     *  | 4.0           | 3.0
     *  v               v
     *  6 ----------->  7
     *        5.0
     */
    
    Graph *G = graph_create(8);
    
    graph_add_edge(G, 0, 1, 1.0);
    graph_add_edge(G, 0, 3, 3.0);
    graph_add_edge(G, 1, 2, 2.0);
    graph_add_edge(G, 1, 4, 1.5);
    graph_add_edge(G, 2, 5, 2.5);
    graph_add_edge(G, 3, 4, 2.0);
    graph_add_edge(G, 3, 6, 4.0);
    graph_add_edge(G, 4, 5, 1.0);
    graph_add_edge(G, 5, 7, 3.0);
    graph_add_edge(G, 6, 7, 5.0);
    
    return G;
}

static void print_graph_info(const Graph *G) {
    printf("Graph: %d vertices, %d edges\n", G->n, G->m);
    printf("Degree distribution:\n");
    for (int v = 0; v < G->n; v++) {
        printf("  Vertex %d: in-degree=%d, out-degree=%d\n", 
               v, G->in_degree[v], G->out_degree[v]);
    }
}

static void print_distances(int n, int source) {
    printf("\nShortest distances from vertex %d:\n", source);
    for (int v = 0; v < n; v++) {
        if (dhat[v] == INFINITY) {
            printf("  d[%d] = ∞\n", v);
        } else {
            printf("  d[%d] = %.2f (pred=%d)\n", v, dhat[v], Pred[v]);
        }
    }
}

int main(int argc __attribute__((unused)), char *argv[] __attribute__((unused))) {
    printf("=================================================\n");
    printf("O(m log^(2/3) n) SSSP Algorithm Implementation\n");
    printf("Based on: Duan, Mao, Mao, Shu, Yin (2025)\n");
    printf("=================================================\n\n");
    
    /* Create example graph */
    Graph *G_original = create_example_graph();
    printf("Original graph:\n");
    print_graph_info(G_original);
    
    /* Transform to constant-degree graph */
    printf("\n--- Transforming to constant-degree graph ---\n");
    TransformResult *tr = transform_to_constant_degree(G_original);
    Graph *G = tr->transformed;
    
    printf("Transformed graph:\n");
    print_graph_info(G);
    
    /* Verify constant degree */
    int max_in = 0, max_out = 0;
    for (int v = 0; v < G->n; v++) {
        if (G->in_degree[v] > max_in) max_in = G->in_degree[v];
        if (G->out_degree[v] > max_out) max_out = G->out_degree[v];
    }
    printf("Max in-degree: %d, Max out-degree: %d\n", max_in, max_out);
    
    /* Set parameters */
    int n = G->n;
    int source_orig = 0;
    int source = tr->original_to_first[source_orig];
    
    /* Calculate parameters as per paper */
    double log_n = log(n) / log(2);
    int k = (int)floor(pow(log_n, 1.0/3.0));
    int t = (int)floor(pow(log_n, 2.0/3.0));
    int l = (int)ceil(log_n / t);
    
    if (k < 1) k = 1;
    if (t < 1) t = 1;
    if (l < 1) l = 1;
    
    printf("\n--- Algorithm parameters ---\n");
    printf("n = %d\n", n);
    printf("log(n) = %.2f\n", log_n);
    printf("k = floor(log^(1/3) n) = %d\n", k);
    printf("t = floor(log^(2/3) n) = %d\n", t);
    printf("l = ceil(log(n)/t) = %d\n", l);
    printf("Source vertex: %d (original), %d (transformed)\n", source_orig, source);
    
    /* Initialize distance arrays */
    init_distance_arrays(n, source);
    
    /* Run BMSSP */
    printf("\n--- Running BMSSP algorithm ---\n");
    
    int *S = (int*)malloc(sizeof(int));
    S[0] = source;
    
    int *U;
    int U_size;
    double B_final;
    
    BMSSP(l, INFINITY, S, 1, G, k, t, &B_final, &U, &U_size);
    
    
    printf("Algorithm completed.\n");
    printf("Vertices computed: %d\n", U_size);
    printf("Final boundary: %.2f\n", B_final);
    
    /* Print distances in transformed graph */
    printf("\n--- Results (transformed graph) ---\n");
    print_distances(n, source);
    
    /* Map distances back to original graph */
    double *dhat_original = (double*)malloc(G_original->n * sizeof(double));
    map_distances_back(tr, dhat, dhat_original);
    
    printf("\n--- Results (original graph) ---\n");
    printf("Shortest distances from vertex %d:\n", source_orig);
    for (int v = 0; v < G_original->n; v++) {
        if (dhat_original[v] == INFINITY) {
            printf("  d[%d] = ∞\n", v);
        } else {
            printf("  d[%d] = %.2f\n", v, dhat_original[v]);
        }
    }
    
    /* Verify correctness with Bellman-Ford */
    printf("\n--- Verification with Bellman-Ford ---\n");
    double *bf_dist = (double*)malloc(G_original->n * sizeof(double));
    for (int v = 0; v < G_original->n; v++) {
        bf_dist[v] = INFINITY;
    }
    bf_dist[source_orig] = 0.0;
    
    for (int iter = 0; iter < G_original->n - 1; iter++) {
        for (int u = 0; u < G_original->n; u++) {
            if (bf_dist[u] == INFINITY) continue;
            Edge *e = G_original->adj[u];
            while (e) {
                double new_dist = bf_dist[u] + e->weight;
                if (new_dist < bf_dist[e->to]) {
                    bf_dist[e->to] = new_dist;
                }
                e = e->next;
            }
        }
    }
    
    printf("Bellman-Ford distances:\n");
    int correct = 1;
    for (int v = 0; v < G_original->n; v++) {
        printf("  d[%d] = %.2f", v, bf_dist[v]);
        if (fabs(bf_dist[v] - dhat_original[v]) > 1e-6) {
            printf("  [MISMATCH: algorithm gave %.2f]", dhat_original[v]);
            correct = 0;
        }
        printf("\n");
    }
    
    if (correct) {
        printf("\n✓ All distances match Bellman-Ford!\n");
    } else {
        printf("\n✗ Some distances don't match.\n");
    }
    
    /* Cleanup */
    free(S);
    free(U);
    free(dhat_original);
    free(bf_dist);
    free_distance_arrays();
    transform_free(tr);
    graph_free(G_original);
    
    printf("\n=================================================\n");
    printf("Algorithm execution completed successfully.\n");
    printf("=================================================\n");
    
    return 0;
}

