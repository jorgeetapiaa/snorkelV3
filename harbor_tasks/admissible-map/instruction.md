**Admissible Map**

A map is a matrix consisting of symbols from the set {'U', 'L', 'D', 'R'}.

The map graph of a map matrix `a` is a directed graph with `n·m` vertices
numbered by pairs `(i, j)` with `1 ≤ i ≤ n` and `1 ≤ j ≤ m` (i is the row,
j is the column). For each cell `(i, j)` there is a directed edge
`(i, j) → (i + d_i(a_{i,j}), j + d_j(a_{i,j}))`, where `(d_i, d_j)` are
the row/column deltas for the symbol at that cell:

- `(d_i, d_j)('U') = (-1, 0)`
- `(d_i, d_j)('L') = (0, -1)`
- `(d_i, d_j)('D') = (1, 0)`
- `(d_i, d_j)('R') = (0, 1)`

A map graph is valid when every directed edge points to a vertex
inside the grid (i.e., all edges point to cells `(x, y)` with
`1 ≤ x ≤ n` and `1 ≤ y ≤ m`).

An admissible map is a map whose map graph is valid and whose graph
is a disjoint union of directed cycles (every vertex has out-degree
1 and the graph contains only cycles — no paths leading outside a
cycle).

A description of a map `a` is the concatenation of its rows — the
string `a_{1,1} a_{1,2} … a_{1,m} a_{2,1} … a_{n,m}`.

You are given a string `s`. Your task is to count how many substrings of
this string can serve as a description of some admissible map.

A substring of `s = s_1 s_2 … s_L` of length `L` is defined by indices
`p` and `q` (`1 ≤ p ≤ q ≤ L`) and equals `s_p s_{p+1} … s_q`. Two
substrings are considered different when their index pairs `(p, q)`
differ, even if the resulting strings are identical.

Input

  - A single line containing a string `s` of length between 1 and
    20000, inclusive. Each character of `s` is one of the symbols
    'U', 'L', 'D', or 'R'.

Output

  - Output a single integer: the number of substrings of `s` that
    constitute a description of some admissible map.

Success Criteria

  - Create a file `/app/solution.py` containing a function with the
    exact signature `solve(s: str) -> int` which returns the required
    integer count for the input string `s`.

Notes and constraints

  - A substring of length `len` may correspond to any grid shape
    `n × m` with `n·m = len` (rows laid out first). Count a substring
    as admissible if there exists at least one pair `(n, m)` and an
    arrangement of the substring into an `n×m` matrix that produces
    a valid map graph consisting only of cycles.

