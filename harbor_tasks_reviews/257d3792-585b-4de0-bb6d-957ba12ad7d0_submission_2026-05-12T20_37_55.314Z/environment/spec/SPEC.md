# ROBDD Engine — Algorithm Reference

## JSON input schema

**Formula expressions** (in `formulas[i].expr` and recursively). Compound nodes use `op` as the type discriminator key:
- `{"op": "var", "name": str}` — leaf, references `variable_order`.
- `{"op": "const", "value": bool}` — leaf TRUE/FALSE.
- `{"op": "not", "arg": <expr>}` — unary negation. Child key is `arg`.
- `{"op": "and"|"or"|"xor"|"nand"|"nor", "args": [<expr>, ...]}` — n-ary; child key is `args`.
- `{"op": "implies", "left": <expr>, "right": <expr>}`, `{"op": "iff", "left": <expr>, "right": <expr>}` — binary.
- `{"op": "at_least"|"at_most"|"exactly", "k": int, "args": [<expr>, ...]}` — cardinality.
- `{"op": "majority", "args": [<expr>, ...]}` — rewritten by NNF; never in output.

**Operations** (in `operations[i]`). Each has `name`, `op`, and per-op fields:
- `op == "and"|"or"|"xor"|"implies"|"iff"`: `left: str`, `right: str`.
- `op == "not"`: `operand: str` (note: NNF `not` uses `arg`, but operation entries use `operand`).
- `op == "ite"`: `cond: str`, `then: str`, `else: str`.
- `op == "compose"`: `target: str`, `var: str`, `with: str`.
- `op == "restrict"`: `target: str`, `var: str`, `value: bool`.
- `op == "exists"|"forall"`: `target: str`, `vars: [str]`.
- `op == "relprod"`: `left: str`, `right: str`, `vars: [str]`. Semantics: `exists vars (and left right)`.
- `op == "swap_pair"`: `target: str`, `var_a: str`, `var_b: str`.

**Queries** (in `queries[i]`). Each has `target: str`, `kind: str`, plus per-kind fields:
- `kind == "evaluate"`: `assignment: {<var_name>: bool}`.
- `kind == "weighted_model_count_mod"`: `weights: {<var_name>: int}`, `modulus: int`.
- `kind == "kth_lex_model"`: `k: int`.
- All other kinds have no extra fields.

## NNF normalization

Push every `not` to leaves so it wraps only a `var`. Rules:
- `not(not e)` → recurse positively on `e`.
- `not(and)` / `not(or)` → `or` / `and` of negated args.
- `xor`: positive recurses positively; negated negates `args[0]` only.
- `implies(a,b)`: positive → `or(¬a, b)`; negated → `and(a, ¬b)`.
- `iff(a,b)`: positive → `or(and(a,b), and(¬a,¬b))`; negated → `xor(a, b)` over positive args.
- `nand` → `not(and)`; `nor` → `not(or)`.
- `at_least(k)` negated → `at_most(k-1)`; `at_most(k)` negated → `at_least(k+1)`.
- `exactly(k)` negated → `or(at_least(k+1), at_most(k-1))`.
- `majority(args)`: positive → `at_least(floor(n/2)+1, args)`; negated → `at_most(floor(n/2), args)`.

`at_least`, `at_most`, `exactly` survive into the manifest unchanged. `majority` never appears in the manifest.

## Manager and mkNode

Single shared node table. Node 0 is FALSE, node 1 is TRUE; internal nodes follow with sequential ids.

`mkNode(var, low, high)` returns `low` when `low == high`; otherwise looks up `(var, low, high)` in the unique table or allocates the next id. Positive var: `mkNode(idx, 0, 1)`. Negated var (leaf-not from NNF): `mkNode(idx, 1, 0)`.

Four memo tables: `apply`, `ite`, `compose`, `restrict`. They accumulate across all formula builds and operation applications and are never reset. `manager.json`'s `apply_calls` is the apply-memo size after every formula has been built; `extended.json`'s four `*_calls` are the memo sizes after every operation has also been applied, captured before any query runs.

## BDD construction

Multi-arg `and`/`or`/`xor` fold left-to-right: `acc = build(args[0])`; for each `args[i]`, `acc = apply(op, acc, build(args[i]))`.

Cardinality construction uses top-down ITE recursion:
- `at_least(k, args)`: top-down ITE recursion processing args left-to-right. Each recursive case calls `ite` (counts toward `ite_calls`) but does **not** call `apply`.
- `at_most(k, args)`: symmetric top-down recursion (not as `not at_least`); same `ite_calls` accounting.
- `exactly(k, args)`: build `at_least(k, args)` and `at_most(k, args)` independently, then one `apply("and", ...)` call combining them. Only that single apply call enters the apply memo from this step.

Operations on existing roots:
- `not f` = `apply("xor", f, 1)`.
- `implies(a,b)` = `apply("or", apply("xor", a, 1), b)`.
- `iff(a,b)` = `apply("xor", apply("xor", a, b), 1)`.
- `exists(var, f)` = `apply("or", restrict(var, false, f), restrict(var, true, f))`.
- `forall(var, f)` = `apply("and", restrict(var, false, f), restrict(var, true, f))`.
- `swap_pair(target, var_a, var_b)`: restrict var_a false/true to get `f_aF`, `f_aT`; restrict var_b true/false on each to get `f_TT, f_TF, f_FT, f_FF`; then `low = ite(b_node, f_TF, f_FF)`, `high = ite(b_node, f_TT, f_FT)`, `result = ite(a_node, high, low)`.

## Core operations

`apply(op, a, b)` for `op ∈ {and, or, xor}`: short-circuits when both operands are terminals — returns immediately **without** adding any entry to the apply memo; otherwise Shannon-expands on `min(var_index)` and memoizes on `(op, a, b)`. Only non-terminal cases ever enter the memo. `apply_calls` is the size of that memo table (number of distinct `(op, a, b)` keys stored), not a call counter.

`ite(c, t, e)` short-circuits (no memo entry) when `c==1` → `t`, `c==0` → `e`, `t==e` → `t`, `(t,e)==(1,0)` → `c`. The `(t,e)==(0,1)` arm returns `apply("xor", c, 1)` — that apply call enters the apply memo but leaves no ite memo entry. Otherwise Shannon-expands on `min(var_index)` of the three operands and memoizes on `(c, t, e)`.

`restrict(var, val, f)`: short-circuits when `f` is terminal, `f.var_index > var`, or `f.var_index == var` (returns `f.high` if val, else `f.low`); otherwise recurses and memoizes on `(var, val, f)`.

`compose(var, g, f)`: short-circuits when `f` is terminal or `f.var_index > var`; all other cases including `f.var_index == var` recurse and memoize on `(var, g, f)`. The `f.var_index == var` case returns `ite(g, f.high, f.low)`.

## Query semantics

- `is_satisfiable`: `root != 0`.
- `model_count`: each skipped variable level multiplies by 2.
- `node_count`: distinct reachable ids including terminals.
- `evaluate`: top-down walk using the query's `assignment`.
- `lex_smallest_model`: `{var_name: bool}` over all `variable_order` entries, false-before-true at each level with `variable_order[0]` most significant; `null` if unsat.
- `weighted_model_count_mod`: `Σ_models Π_v (w[v] if true else (modulus + 1 − w[v]) mod modulus) mod modulus`; skipped variables sum over both polarities.
- `path_count`: distinct root-to-TRUE paths; skipped variables do not multiply paths.
- `essential_vars`: names (in `variable_order` order) where restricting either polarity yields FALSE; empty if unsat.
- `support_vars`: names whose `var_index` appears in any reachable internal node, in `variable_order` order.
- `kth_lex_model`: same shape as `lex_smallest_model`; `null` when unsat / `k < 0` / `k >= model_count`. Walk `variable_order` from index 0 with `(node, level, k)`. At each level, `count(n, lvl)` = number of satisfying assignments of variables at indices `lvl, lvl+1, …, num_vars-1` reachable from `n`; for the TRUE terminal `count(1, lvl) = 2^(num_vars − lvl)`, for FALSE `count(0, lvl) = 0`. False branch precedes true in lex order. If `k < count(low_subtree, lvl+1)` assign false and recurse; otherwise assign true and recurse with `k - count(low_subtree, lvl+1)`. When the variable is skipped (node's `var_index > lvl`), both subtrees are `n` itself. When `n = 1` (TRUE terminal) and `lvl < num_vars`, the same skip rule applies for every remaining level: `count(1, lvl+1) = 2^(num_vars − lvl − 1)`, so assign `var_order[lvl] = (k >= 2^(num_vars−lvl−1))`; if true, subtract `2^(num_vars−lvl−1)` from `k`; advance `lvl`. All trailing variables must be explicitly assigned this way — do not default them all to false.
- `canonical_hash_64`: 64-bit FNV-1a (offset basis `14695981039346656037`, prime `1099511628211`). Walk reachable nodes in ascending id, folding: for terminals, `id` (8 BE) ‖ `0xff` ‖ value byte (`0x01`/`0x00`); for internals, `id` (8 BE) ‖ `0x00` ‖ `var_index` (4 BE) ‖ `low` (8 BE) ‖ `high` (8 BE). Fold each byte as `h = ((h XOR b) * prime) mod 2^64`. Emit as a JSON integer (not a string).

## Output schemas

Node table entries: `{"id": int, "kind": "terminal", "value": bool}` or `{"id": int, "kind": "internal", "var_index": int, "low": int, "high": int}`. NNF expression nodes use `"op"` as the discriminator key — never `"kind"`, `"type"`, or `"tag"`. The `extended.json` node table is a strict prefix-extension of `manager.json`'s. `node_count` for an operation is the count of distinct ids reachable from its root (terminals included). `satisfiable_count` / `unsatisfiable_count` count only `is_satisfiable` queries with `result == true` / `result == false`.

```
manifest.json
{"variable_order": [str], "num_vars": int,
 "formulas": [{"name": str, "expr": <nnf-expr>}],
 "operations": [<verbatim>], "queries": [<verbatim>],
 "stats": {"num_formulas": int, "num_operations": int, "num_queries": int}}

manager.json
{"node_table": [<node>],
 "formulas": {<name>: {"root": int}},
 "stats": {"total_nodes": int, "internal_nodes": int,
           "terminal_nodes": 2, "apply_calls": int}}

extended.json
{"node_table": [<node>],
 "formulas": {<name>: {"root": int}},
 "operations": {<op_name>: {"root": int, "node_count": int}},
 "stats": {"total_nodes": int, "internal_nodes": int,
           "apply_calls": int, "ite_calls": int,
           "compose_calls": int, "restrict_calls": int}}

queries.json
{"results": [{"index": int, "target": str, "kind": str, "result": <result>}],
 "stats": {"total_queries": int,
           "satisfiable_count": int, "unsatisfiable_count": int}}
```
