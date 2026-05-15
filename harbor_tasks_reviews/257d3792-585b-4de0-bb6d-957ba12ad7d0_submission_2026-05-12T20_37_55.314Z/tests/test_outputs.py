"""Verifier for the Haskell ROBDD engine task (brutal edition).

The agent must build a single Haskell binary at /opt/bdd-engine/bin/bdd-engine
that consumes /srv/bdd-spec/spec.json and emits four pipeline files under
/var/lib/bdd-engine. Beyond the standard ROBDD core (NNF, mkNode, apply, ite,
compose, restrict, exists/forall) this fixture also exercises:
  - nand and nor operators in NNF (must rewrite under negation)
  - at_least / at_most / exactly cardinality constraints, both in NNF
    (with bespoke negation rules) and in BDD construction (via ITE recursion)
  - the relprod relational-product operation (exists vars in (and a b))
  - three new query kinds: path_count, essential_vars, canonical_hash_64
"""

import json
import os

SPEC_PATH = "/srv/bdd-spec/spec.json"
MANIFEST_OUT = "/var/lib/bdd-engine/manifest.json"
MANAGER_OUT = "/var/lib/bdd-engine/manager.json"
EXTENDED_OUT = "/var/lib/bdd-engine/extended.json"
QUERIES_OUT = "/var/lib/bdd-engine/queries.json"
HS_SRC = "/opt/bdd-engine/src/Main.hs"
HS_BIN = "/opt/bdd-engine/bin/bdd-engine"


# ─── NNF normalization (with cardinality and nand/nor) ────────────
def nnf(expr, negated=False):
    op = expr["op"]
    if op == "var":
        if negated:
            return {"op": "not", "arg": {"op": "var", "name": expr["name"]}}
        return {"op": "var", "name": expr["name"]}
    if op == "const":
        v = expr["value"]
        return {"op": "const", "value": (not v) if negated else v}
    if op == "not":
        return nnf(expr["arg"], not negated)
    if op == "implies":
        a, b = expr["left"], expr["right"]
        if negated:
            return {"op": "and", "args": [nnf(a, False), nnf(b, True)]}
        return {"op": "or", "args": [nnf(a, True), nnf(b, False)]}
    if op == "iff":
        a, b = expr["left"], expr["right"]
        if negated:
            return {"op": "xor", "args": [nnf(a, False), nnf(b, False)]}
        return {"op": "or", "args": [
            {"op": "and", "args": [nnf(a, False), nnf(b, False)]},
            {"op": "and", "args": [nnf(a, True), nnf(b, True)]},
        ]}
    if op in ("and", "or"):
        flipped = {"and": "or", "or": "and"}[op] if negated else op
        return {"op": flipped, "args": [nnf(a, negated) for a in expr["args"]]}
    if op == "xor":
        if negated:
            head = nnf(expr["args"][0], True)
            tail = [nnf(a, False) for a in expr["args"][1:]]
            return {"op": "xor", "args": [head] + tail}
        return {"op": "xor", "args": [nnf(a, False) for a in expr["args"]]}
    if op == "nand":
        # nand(args) ≡ not(and(args)) ≡ or(not args)
        new_op = "and" if negated else "or"
        flip = not negated
        return {"op": new_op, "args": [nnf(a, flip) for a in expr["args"]]}
    if op == "nor":
        # nor(args) ≡ not(or(args)) ≡ and(not args)
        new_op = "or" if negated else "and"
        flip = not negated
        return {"op": new_op, "args": [nnf(a, flip) for a in expr["args"]]}
    if op == "at_least":
        k = expr["k"]
        args_nnf = [nnf(a, False) for a in expr["args"]]
        if negated:
            return {"op": "at_most", "k": k - 1, "args": args_nnf}
        return {"op": "at_least", "k": k, "args": args_nnf}
    if op == "at_most":
        k = expr["k"]
        args_nnf = [nnf(a, False) for a in expr["args"]]
        if negated:
            return {"op": "at_least", "k": k + 1, "args": args_nnf}
        return {"op": "at_most", "k": k, "args": args_nnf}
    if op == "exactly":
        k = expr["k"]
        args_nnf = [nnf(a, False) for a in expr["args"]]
        if negated:
            return {"op": "or", "args": [
                {"op": "at_least", "k": k + 1, "args": args_nnf},
                {"op": "at_most", "k": k - 1, "args": args_nnf},
            ]}
        return {"op": "exactly", "k": k, "args": args_nnf}
    if op == "majority":
        # majority(args) is true when strictly more than half are true,
        # i.e. at_least floor(n/2)+1. Negated, that becomes at_most floor(n/2).
        n = len(expr["args"])
        threshold = (n // 2) + 1
        args_nnf = [nnf(a, False) for a in expr["args"]]
        if negated:
            return {"op": "at_most", "k": n // 2, "args": args_nnf}
        return {"op": "at_least", "k": threshold, "args": args_nnf}
    raise ValueError(f"unknown op: {op}")


# ─── BDD manager ──────────────────────────────────────────────────
class BDD:
    def __init__(self):
        self.nodes = [
            {"id": 0, "kind": "terminal", "value": False},
            {"id": 1, "kind": "terminal", "value": True},
        ]
        self.unique = {}
        self.apply_memo = {}
        self.ite_memo = {}
        self.compose_memo = {}
        self.restrict_memo = {}

    def is_terminal(self, n):
        return self.nodes[n]["kind"] == "terminal"

    def var_of(self, n):
        nd = self.nodes[n]
        return nd["var_index"] if nd["kind"] == "internal" else 1 << 30

    def mk_node(self, var, low, high):
        if low == high:
            return low
        key = (var, low, high)
        if key in self.unique:
            return self.unique[key]
        new_id = len(self.nodes)
        self.nodes.append({
            "id": new_id, "kind": "internal",
            "var_index": var, "low": low, "high": high,
        })
        self.unique[key] = new_id
        return new_id

    def apply(self, op, a, b):
        if self.is_terminal(a) and self.is_terminal(b):
            av = self.nodes[a]["value"]
            bv = self.nodes[b]["value"]
            r = {"and": av and bv, "or": av or bv, "xor": av != bv}[op]
            return 1 if r else 0
        key = (op, a, b)
        if key in self.apply_memo:
            return self.apply_memo[key]
        av = self.var_of(a)
        bv = self.var_of(b)
        top = min(av, bv)
        if av == top:
            a_low, a_high = self.nodes[a]["low"], self.nodes[a]["high"]
        else:
            a_low = a_high = a
        if bv == top:
            b_low, b_high = self.nodes[b]["low"], self.nodes[b]["high"]
        else:
            b_low = b_high = b
        rl = self.apply(op, a_low, b_low)
        rh = self.apply(op, a_high, b_high)
        r = self.mk_node(top, rl, rh)
        self.apply_memo[key] = r
        return r

    def neg(self, n):
        return self.apply("xor", n, 1)

    def ite(self, c, t, e):
        if c == 1:
            return t
        if c == 0:
            return e
        if t == e:
            return t
        if t == 1 and e == 0:
            return c
        if t == 0 and e == 1:
            return self.neg(c)
        key = (c, t, e)
        if key in self.ite_memo:
            return self.ite_memo[key]
        cv = self.var_of(c)
        tv = self.var_of(t)
        ev = self.var_of(e)
        top = min(cv, tv, ev)

        def cof(n, var):
            if self.is_terminal(n) or self.nodes[n]["var_index"] != var:
                return n, n
            return self.nodes[n]["low"], self.nodes[n]["high"]

        cl, ch = cof(c, top)
        tl, th = cof(t, top)
        el, eh = cof(e, top)
        rl = self.ite(cl, tl, el)
        rh = self.ite(ch, th, eh)
        r = self.mk_node(top, rl, rh)
        self.ite_memo[key] = r
        return r

    def restrict(self, var, val, f):
        if self.is_terminal(f):
            return f
        node = self.nodes[f]
        v = node["var_index"]
        if v > var:
            return f
        if v == var:
            return node["high"] if val else node["low"]
        key = (var, val, f)
        if key in self.restrict_memo:
            return self.restrict_memo[key]
        rl = self.restrict(var, val, node["low"])
        rh = self.restrict(var, val, node["high"])
        r = self.mk_node(v, rl, rh)
        self.restrict_memo[key] = r
        return r

    def compose(self, var, g, f):
        if self.is_terminal(f):
            return f
        v = self.nodes[f]["var_index"]
        if v > var:
            return f
        key = (var, g, f)
        if key in self.compose_memo:
            return self.compose_memo[key]
        if v < var:
            rl = self.compose(var, g, self.nodes[f]["low"])
            rh = self.compose(var, g, self.nodes[f]["high"])
            var_node = self.mk_node(v, 0, 1)
            r = self.ite(var_node, rh, rl)
        else:
            r = self.ite(g, self.nodes[f]["high"], self.nodes[f]["low"])
        self.compose_memo[key] = r
        return r

    def exists_var(self, var, f):
        return self.apply("or", self.restrict(var, False, f), self.restrict(var, True, f))

    def forall_var(self, var, f):
        return self.apply("and", self.restrict(var, False, f), self.restrict(var, True, f))

    def reachable(self, root):
        seen = set()
        stack = [root]
        while stack:
            n = stack.pop()
            if n in seen:
                continue
            seen.add(n)
            nd = self.nodes[n]
            if nd["kind"] == "internal":
                stack.append(nd["low"])
                stack.append(nd["high"])
        return seen

    def model_count(self, root, num_vars):
        memo = {}

        def go(n, level):
            if n == 0:
                return 0
            if n == 1:
                return 1 << (num_vars - level)
            if (n, level) in memo:
                return memo[(n, level)]
            nd = self.nodes[n]
            v = nd["var_index"]
            skipped = v - level
            cl = go(nd["low"], v + 1)
            ch = go(nd["high"], v + 1)
            r = (1 << skipped) * (cl + ch)
            memo[(n, level)] = r
            return r

        return go(root, 0)

    def evaluate(self, root, assignment_by_idx):
        cur = root
        while not self.is_terminal(cur):
            nd = self.nodes[cur]
            cur = nd["high"] if assignment_by_idx[nd["var_index"]] else nd["low"]
        return self.nodes[cur]["value"]

    def lex_smallest(self, root, num_vars, var_order):
        if root == 0:
            return None
        cur = root
        next_var = 0
        out = {}
        while True:
            if cur == 1:
                for i in range(next_var, num_vars):
                    out[var_order[i]] = False
                return out
            nd = self.nodes[cur]
            v = nd["var_index"]
            for i in range(next_var, v):
                out[var_order[i]] = False
            if nd["low"] != 0:
                out[var_order[v]] = False
                cur = nd["low"]
            else:
                out[var_order[v]] = True
                cur = nd["high"]
            next_var = v + 1

    def weighted_model_count_mod(self, root, weights_by_idx, modulus):
        memo = {}

        def go(n):
            if n == 0:
                return 0
            if n == 1:
                return 1 % modulus
            if n in memo:
                return memo[n]
            nd = self.nodes[n]
            v = nd["var_index"]
            w = weights_by_idx[v] % modulus
            wn = (modulus + 1 - w) % modulus
            ch = go(nd["high"])
            cl = go(nd["low"])
            r = (w * ch + wn * cl) % modulus
            memo[n] = r
            return r

        return go(root)

    def path_count(self, root):
        memo = {}

        def go(n):
            if n == 0:
                return 0
            if n == 1:
                return 1
            if n in memo:
                return memo[n]
            nd = self.nodes[n]
            cl = go(nd["low"])
            ch = go(nd["high"])
            r = cl + ch
            memo[n] = r
            return r

        return go(root)

    def essential_vars(self, root, var_order, var_idx):
        if root == 0:
            return []
        out = []
        for name in var_order:
            idx = var_idx[name]
            lo = self.restrict(idx, False, root)
            hi = self.restrict(idx, True, root)
            if lo == 0 or hi == 0:
                out.append(name)
        return out

    def support_vars(self, root, var_order):
        if root in (0, 1):
            return []
        indices = set()
        for nid in self.reachable(root):
            nd = self.nodes[nid]
            if nd["kind"] == "internal":
                indices.add(nd["var_index"])
        return [var_order[i] for i in sorted(indices)]

    def model_count_from(self, node, level, num_vars):
        memo = {}

        def go(n, lvl):
            if n == 0:
                return 0
            if n == 1:
                return 1 << (num_vars - lvl)
            if (n, lvl) in memo:
                return memo[(n, lvl)]
            nd = self.nodes[n]
            v = nd["var_index"]
            skipped = v - lvl
            cl = go(nd["low"], v + 1)
            ch = go(nd["high"], v + 1)
            r = (1 << skipped) * (cl + ch)
            memo[(n, lvl)] = r
            return r

        return go(node, level)

    def kth_lex_model(self, root, k, num_vars, var_order):
        if root == 0:
            return None
        total = self.model_count(root, num_vars)
        if k < 0 or k >= total:
            return None
        out = {}
        level = 0
        cur = root
        remaining = k
        while cur != 1:
            nd = self.nodes[cur]
            v = nd["var_index"]
            skipped = v - level
            per_combo = self.model_count_from(cur, v, num_vars)
            combo_idx = remaining // per_combo
            sub_k = remaining % per_combo
            for j in range(skipped):
                bit = (combo_idx >> (skipped - 1 - j)) & 1
                out[var_order[level + j]] = bool(bit)
            level = v
            remaining = sub_k
            low_count = (
                self.model_count_from(nd["low"], v + 1, num_vars)
                if nd["low"] != 0 else 0
            )
            if remaining < low_count:
                out[var_order[v]] = False
                cur = nd["low"]
            else:
                out[var_order[v]] = True
                cur = nd["high"]
                remaining -= low_count
            level = v + 1
        for j in range(level, num_vars):
            bit = (remaining >> (num_vars - 1 - j)) & 1
            out[var_order[j]] = bool(bit)
        return out

    def canonical_hash_64(self, root):
        FNV_OFFSET = 14695981039346656037
        FNV_PRIME = 1099511628211
        MASK = (1 << 64) - 1
        ids = sorted(self.reachable(root))
        h = FNV_OFFSET
        for nid in ids:
            nd = self.nodes[nid]
            payload = nid.to_bytes(8, "big")
            if nd["kind"] == "terminal":
                payload += b"\xff"
                payload += b"\x01" if nd["value"] else b"\x00"
            else:
                payload += b"\x00"
                payload += nd["var_index"].to_bytes(4, "big")
                payload += nd["low"].to_bytes(8, "big")
                payload += nd["high"].to_bytes(8, "big")
            for byte in payload:
                h = ((h ^ byte) * FNV_PRIME) & MASK
        return h


# ─── Build expression tree into BDD (with cardinality) ────────────
def build_at_least(mgr, args, k, var_idx):
    n = len(args)
    if k <= 0:
        return 1
    if k > n:
        return 0
    if n == 0:
        return 0
    head = args[0]
    rest = args[1:]
    a0 = build_nnf(mgr, head, var_idx)
    r_with = build_at_least(mgr, rest, k - 1, var_idx)
    r_without = build_at_least(mgr, rest, k, var_idx)
    return mgr.ite(a0, r_with, r_without)


def build_at_most(mgr, args, k, var_idx):
    n = len(args)
    if k >= n:
        return 1
    if k < 0:
        return 0
    if n == 0:
        return 1
    head = args[0]
    rest = args[1:]
    a0 = build_nnf(mgr, head, var_idx)
    r_with = build_at_most(mgr, rest, k - 1, var_idx)
    r_without = build_at_most(mgr, rest, k, var_idx)
    return mgr.ite(a0, r_with, r_without)


def build_nnf(mgr, expr, var_idx):
    op = expr["op"]
    if op == "var":
        return mgr.mk_node(var_idx[expr["name"]], 0, 1)
    if op == "const":
        return 1 if expr["value"] else 0
    if op == "not":
        inner = expr["arg"]
        if inner["op"] == "var":
            return mgr.mk_node(var_idx[inner["name"]], 1, 0)
        if inner["op"] == "const":
            return 0 if inner["value"] else 1
        raise ValueError("not in NNF: nested not")
    if op in ("and", "or", "xor"):
        result = build_nnf(mgr, expr["args"][0], var_idx)
        for sub in expr["args"][1:]:
            other = build_nnf(mgr, sub, var_idx)
            result = mgr.apply(op, result, other)
        return result
    if op == "at_least":
        return build_at_least(mgr, expr["args"], expr["k"], var_idx)
    if op == "at_most":
        return build_at_most(mgr, expr["args"], expr["k"], var_idx)
    if op == "exactly":
        a = build_at_least(mgr, expr["args"], expr["k"], var_idx)
        b = build_at_most(mgr, expr["args"], expr["k"], var_idx)
        return mgr.apply("and", a, b)
    raise ValueError(f"NNF builder saw {op}")


# ─── End-to-end reference computation ─────────────────────────────
_REF_CACHE = None


def reference():
    global _REF_CACHE
    if _REF_CACHE is not None:
        return _REF_CACHE
    with open(SPEC_PATH) as f:
        spec = json.load(f)
    var_order = spec["variable_order"]
    var_idx = {n: i for i, n in enumerate(var_order)}
    num_vars = len(var_order)

    formulas_nnf = [{"name": f["name"], "expr": nnf(f["expr"])} for f in spec["formulas"]]

    mgr = BDD()
    formula_roots = []
    for f in formulas_nnf:
        root = build_nnf(mgr, f["expr"], var_idx)
        formula_roots.append((f["name"], root))
    nodes_after_formulas = [dict(n) for n in mgr.nodes]
    apply_after_formulas = len(mgr.apply_memo)

    env = dict(formula_roots)
    op_roots = []
    for o in spec["operations"]:
        op = o["op"]
        if op in ("and", "or", "xor"):
            r = mgr.apply(op, env[o["left"]], env[o["right"]])
        elif op == "not":
            r = mgr.neg(env[o["operand"]])
        elif op == "implies":
            r = mgr.apply("or", mgr.neg(env[o["left"]]), env[o["right"]])
        elif op == "iff":
            r = mgr.neg(mgr.apply("xor", env[o["left"]], env[o["right"]]))
        elif op == "ite":
            r = mgr.ite(env[o["cond"]], env[o["then"]], env[o["else"]])
        elif op == "compose":
            r = mgr.compose(var_idx[o["var"]], env[o["with"]], env[o["target"]])
        elif op == "restrict":
            r = mgr.restrict(var_idx[o["var"]], o["value"], env[o["target"]])
        elif op == "exists":
            r = env[o["target"]]
            for vn in o["vars"]:
                r = mgr.exists_var(var_idx[vn], r)
        elif op == "forall":
            r = env[o["target"]]
            for vn in o["vars"]:
                r = mgr.forall_var(var_idx[vn], r)
        elif op == "relprod":
            conj = mgr.apply("and", env[o["left"]], env[o["right"]])
            r = conj
            for vn in o["vars"]:
                r = mgr.exists_var(var_idx[vn], r)
        elif op == "swap_pair":
            target = env[o["target"]]
            a_idx = var_idx[o["var_a"]]
            b_idx = var_idx[o["var_b"]]
            f_aT = mgr.restrict(a_idx, True, target)
            f_aF = mgr.restrict(a_idx, False, target)
            f_TT = mgr.restrict(b_idx, True, f_aT)
            f_TF = mgr.restrict(b_idx, False, f_aT)
            f_FT = mgr.restrict(b_idx, True, f_aF)
            f_FF = mgr.restrict(b_idx, False, f_aF)
            a_node = mgr.mk_node(a_idx, 0, 1)
            b_node = mgr.mk_node(b_idx, 0, 1)
            high = mgr.ite(b_node, f_TT, f_FT)
            low = mgr.ite(b_node, f_TF, f_FF)
            r = mgr.ite(a_node, high, low)
        else:
            raise ValueError(op)
        op_roots.append((o["name"], r))
        env[o["name"]] = r

    nodes_after_ops = [dict(n) for n in mgr.nodes]
    # Capture memo sizes here — extended.json reflects this snapshot.
    # Subsequent query evaluation (e.g. essential_vars calling restrict)
    # would otherwise inflate these counts and break the assertion.
    apply_after_ops = len(mgr.apply_memo)
    ite_after_ops = len(mgr.ite_memo)
    compose_after_ops = len(mgr.compose_memo)
    restrict_after_ops = len(mgr.restrict_memo)

    op_node_counts = {name: len(mgr.reachable(r)) for name, r in op_roots}

    all_roots = dict(formula_roots + op_roots)

    query_results = []
    for i, q in enumerate(spec["queries"]):
        root = all_roots[q["target"]]
        kind = q["kind"]
        if kind == "is_satisfiable":
            res = root != 0
        elif kind == "model_count":
            res = mgr.model_count(root, num_vars)
        elif kind == "node_count":
            res = len(mgr.reachable(root))
        elif kind == "evaluate":
            ass = {var_idx[k]: v for k, v in q["assignment"].items()}
            res = mgr.evaluate(root, ass)
        elif kind == "lex_smallest_model":
            res = mgr.lex_smallest(root, num_vars, var_order)
        elif kind == "weighted_model_count_mod":
            ws = {var_idx[k]: v for k, v in q["weights"].items()}
            res = mgr.weighted_model_count_mod(root, ws, q["modulus"])
        elif kind == "path_count":
            res = mgr.path_count(root)
        elif kind == "essential_vars":
            res = mgr.essential_vars(root, var_order, var_idx)
        elif kind == "canonical_hash_64":
            res = mgr.canonical_hash_64(root)
        elif kind == "support_vars":
            res = mgr.support_vars(root, var_order)
        elif kind == "kth_lex_model":
            res = mgr.kth_lex_model(root, q["k"], num_vars, var_order)
        else:
            raise ValueError(kind)
        query_results.append({"index": i, "target": q["target"], "kind": kind, "result": res})

    _REF_CACHE = {
        "spec": spec,
        "var_order": var_order,
        "var_idx": var_idx,
        "num_vars": num_vars,
        "formulas_nnf": formulas_nnf,
        "formula_roots": formula_roots,
        "op_roots": op_roots,
        "op_node_counts": op_node_counts,
        "nodes_after_formulas": nodes_after_formulas,
        "nodes_after_ops": nodes_after_ops,
        "apply_after_formulas": apply_after_formulas,
        "apply_total": apply_after_ops,
        "ite_total": ite_after_ops,
        "compose_total": compose_after_ops,
        "restrict_total": restrict_after_ops,
        "query_results": query_results,
    }
    return _REF_CACHE


def load_json(path):
    with open(path) as f:
        return json.load(f)


# ─── Source / binary presence ─────────────────────────────────────
def test_haskell_source_exists():
    """Verify Haskell source at /opt/bdd-engine/src/Main.hs exists and is pure Haskell."""
    assert os.path.exists(HS_SRC)
    with open(HS_SRC) as f:
        src = f.read()
    forbidden = (
        "System.Process",
        "callCommand", "callProcess", "readProcess", "createProcess",
        "spawnCommand", "spawnProcess", "rawSystem",
        "unsafePerformIO",
    )
    for token in forbidden:
        assert token not in src, (
            f"Main.hs uses {token!r} — shelling out or escaping the IO monad "
            "is not permitted; the engine must be pure Haskell."
        )


def test_haskell_binary_is_elf():
    """Verify the compiled binary is an executable ELF file."""
    assert os.path.exists(HS_BIN)
    assert os.access(HS_BIN, os.X_OK), "binary must be executable"
    with open(HS_BIN, "rb") as f:
        magic = f.read(4)
    assert magic == b"\x7fELF", "binary is not ELF — Haskell compilation likely skipped"


# ─── Stage 1: manifest.json ───────────────────────────────────────
def test_manifest_exists():
    """Verify manifest.json exists."""
    assert os.path.exists(MANIFEST_OUT)


def test_manifest_top_level():
    """Verify manifest has all required top-level keys."""
    d = load_json(MANIFEST_OUT)
    for k in ("variable_order", "num_vars", "formulas", "operations", "queries", "stats"):
        assert k in d, f"missing key {k}"


def test_manifest_variable_order():
    """Variable order must match spec exactly."""
    d = load_json(MANIFEST_OUT)
    r = reference()
    assert d["variable_order"] == r["var_order"]


def test_manifest_num_vars():
    """num_vars equals length of variable order."""
    d = load_json(MANIFEST_OUT)
    r = reference()
    assert d["num_vars"] == r["num_vars"]


def test_manifest_formulas_are_nnf():
    """Formula list must hold NNF-normalized expressions (with cardinality and nand/nor pushed)."""
    d = load_json(MANIFEST_OUT)
    r = reference()
    assert d["formulas"] == r["formulas_nnf"], (
        "formulas differ from NNF reference"
    )


def test_manifest_operations_preserved():
    """Operations array preserved verbatim from spec."""
    d = load_json(MANIFEST_OUT)
    r = reference()
    assert d["operations"] == r["spec"]["operations"]


def test_manifest_queries_preserved():
    """Queries array preserved verbatim from spec."""
    d = load_json(MANIFEST_OUT)
    r = reference()
    assert d["queries"] == r["spec"]["queries"]


def test_manifest_stats_counts():
    """Manifest stats report correct counts."""
    d = load_json(MANIFEST_OUT)
    r = reference()
    assert d["stats"]["num_formulas"] == len(r["spec"]["formulas"])
    assert d["stats"]["num_operations"] == len(r["spec"]["operations"])
    assert d["stats"]["num_queries"] == len(r["spec"]["queries"])


# ─── Stage 2: manager.json ────────────────────────────────────────
def test_manager_exists():
    """manager.json exists."""
    assert os.path.exists(MANAGER_OUT)


def test_manager_top_level():
    """Manager has node_table, formulas, stats."""
    d = load_json(MANAGER_OUT)
    for k in ("node_table", "formulas", "stats"):
        assert k in d


def test_manager_terminals():
    """Node ids 0 and 1 are FALSE and TRUE terminals."""
    d = load_json(MANAGER_OUT)
    assert d["node_table"][0] == {"id": 0, "kind": "terminal", "value": False}
    assert d["node_table"][1] == {"id": 1, "kind": "terminal", "value": True}


def test_manager_internal_reduced():
    """No internal node has low == high."""
    d = load_json(MANAGER_OUT)
    for n in d["node_table"]:
        if n["kind"] == "internal":
            assert n["low"] != n["high"], f"node {n['id']} not reduced"


def test_manager_internal_unique():
    """No two internal nodes share (var_index, low, high)."""
    d = load_json(MANAGER_OUT)
    seen = set()
    for n in d["node_table"]:
        if n["kind"] == "internal":
            k = (n["var_index"], n["low"], n["high"])
            assert k not in seen, f"duplicate node {k}"
            seen.add(k)


def test_manager_formula_roots():
    """Each formula's root id matches the reference."""
    d = load_json(MANAGER_OUT)
    r = reference()
    for name, root in r["formula_roots"]:
        assert d["formulas"][name]["root"] == root


def test_manager_stats():
    """Manager stats: total/internal/terminal/apply."""
    d = load_json(MANAGER_OUT)
    r = reference()
    assert d["stats"]["total_nodes"] == len(r["nodes_after_formulas"])
    assert d["stats"]["internal_nodes"] == len(r["nodes_after_formulas"]) - 2
    assert d["stats"]["terminal_nodes"] == 2
    assert d["stats"]["apply_calls"] == r["apply_after_formulas"]


def test_manager_node_ids_sequential():
    """Node ids are 0, 1, 2, … sequentially."""
    d = load_json(MANAGER_OUT)
    for i, n in enumerate(d["node_table"]):
        assert n["id"] == i


# ─── Stage 3: extended.json ───────────────────────────────────────
def test_extended_exists():
    """extended.json exists."""
    assert os.path.exists(EXTENDED_OUT)


def test_extended_top_level():
    """Extended has node_table, formulas, operations, stats."""
    d = load_json(EXTENDED_OUT)
    for k in ("node_table", "formulas", "operations", "stats"):
        assert k in d


def test_extended_table_extends_manager():
    """Extended node_table is a prefix-extension of manager's."""
    m = load_json(MANAGER_OUT)
    e = load_json(EXTENDED_OUT)
    assert len(e["node_table"]) >= len(m["node_table"])
    for i, (a, b) in enumerate(zip(m["node_table"], e["node_table"])):
        assert a == b, f"prefix differs at id {i}"


def test_extended_operation_roots():
    """Each operation's root id matches the reference."""
    d = load_json(EXTENDED_OUT)
    r = reference()
    for name, root in r["op_roots"]:
        assert d["operations"][name]["root"] == root


def test_extended_operation_node_counts():
    """Each operation's node_count equals the reachability count."""
    d = load_json(EXTENDED_OUT)
    r = reference()
    for name, expected in r["op_node_counts"].items():
        assert d["operations"][name]["node_count"] == expected, (
            f"op {name}: got {d['operations'][name]['node_count']}, expected {expected}"
        )


def test_extended_stats_total():
    """stats.total_nodes equals node_table length."""
    d = load_json(EXTENDED_OUT)
    assert d["stats"]["total_nodes"] == len(d["node_table"])


def test_extended_stats_apply_calls():
    """stats.apply_calls matches the reference apply memo size."""
    d = load_json(EXTENDED_OUT)
    r = reference()
    assert d["stats"]["apply_calls"] == r["apply_total"]


def test_extended_stats_ite_calls():
    """stats.ite_calls matches the reference ite memo size."""
    d = load_json(EXTENDED_OUT)
    r = reference()
    assert d["stats"]["ite_calls"] == r["ite_total"]


def test_extended_stats_compose_calls():
    """stats.compose_calls matches the reference compose memo size."""
    d = load_json(EXTENDED_OUT)
    r = reference()
    assert d["stats"]["compose_calls"] == r["compose_total"]


def test_extended_stats_restrict_calls():
    """stats.restrict_calls matches the reference restrict memo size."""
    d = load_json(EXTENDED_OUT)
    r = reference()
    assert d["stats"]["restrict_calls"] == r["restrict_total"]


def test_extended_formula_roots_unchanged():
    """Formula roots in extended.json equal those in manager.json."""
    m = load_json(MANAGER_OUT)
    e = load_json(EXTENDED_OUT)
    assert e["formulas"] == m["formulas"]


def test_extended_relprod_present():
    """Extended must include at least one relprod operation root."""
    r = reference()
    relprod_names = [o["name"] for o in r["spec"]["operations"] if o["op"] == "relprod"]
    assert relprod_names, "fixture must declare at least one relprod op"
    d = load_json(EXTENDED_OUT)
    for name in relprod_names:
        assert name in d["operations"], f"relprod {name} missing"


# ─── Stage 4: queries.json ────────────────────────────────────────
def test_queries_exists():
    """queries.json exists."""
    assert os.path.exists(QUERIES_OUT)


def test_queries_top_level():
    """queries.json has results and stats."""
    d = load_json(QUERIES_OUT)
    assert "results" in d
    assert "stats" in d


def test_queries_count():
    """Results length equals input query count."""
    d = load_json(QUERIES_OUT)
    r = reference()
    assert len(d["results"]) == len(r["query_results"])


def test_queries_indexes_sequential():
    """Results carry sequential indexes."""
    d = load_json(QUERIES_OUT)
    for i, q in enumerate(d["results"]):
        assert q["index"] == i


def test_queries_target_kind_preserved():
    """Each result preserves its target and kind."""
    d = load_json(QUERIES_OUT)
    r = reference()
    for got, exp in zip(d["results"], r["query_results"]):
        assert got["target"] == exp["target"]
        assert got["kind"] == exp["kind"]


def test_queries_results_match():
    """Each query's result equals the reference."""
    d = load_json(QUERIES_OUT)
    r = reference()
    for got, exp in zip(d["results"], r["query_results"]):
        assert got["result"] == exp["result"], (
            f"{exp['target']} {exp['kind']}: got {got['result']}, expected {exp['result']}"
        )


def test_queries_is_satisfiable_bool():
    """is_satisfiable returns booleans."""
    d = load_json(QUERIES_OUT)
    for q in d["results"]:
        if q["kind"] == "is_satisfiable":
            assert isinstance(q["result"], bool)


def test_queries_evaluate_bool():
    """evaluate returns booleans."""
    d = load_json(QUERIES_OUT)
    for q in d["results"]:
        if q["kind"] == "evaluate":
            assert isinstance(q["result"], bool)


def test_queries_model_count_int():
    """model_count returns non-negative integers within range."""
    d = load_json(QUERIES_OUT)
    r = reference()
    for q in d["results"]:
        if q["kind"] == "model_count":
            assert isinstance(q["result"], int)
            assert 0 <= q["result"] <= (1 << r["num_vars"])


def test_queries_node_count_int():
    """node_count returns positive integers."""
    d = load_json(QUERIES_OUT)
    for q in d["results"]:
        if q["kind"] == "node_count":
            assert isinstance(q["result"], int)
            assert q["result"] >= 1


def test_queries_lex_smallest_shape():
    """lex_smallest_model returns null or a complete assignment."""
    d = load_json(QUERIES_OUT)
    r = reference()
    for q in d["results"]:
        if q["kind"] == "lex_smallest_model":
            v = q["result"]
            if v is not None:
                assert isinstance(v, dict)
                assert set(v.keys()) == set(r["var_order"])
                for vv in v.values():
                    assert isinstance(vv, bool)


def test_queries_weighted_mod_int():
    """weighted_model_count_mod returns non-negative integers."""
    d = load_json(QUERIES_OUT)
    for q in d["results"]:
        if q["kind"] == "weighted_model_count_mod":
            assert isinstance(q["result"], int)
            assert q["result"] >= 0


def test_queries_path_count_int():
    """path_count returns non-negative integers."""
    d = load_json(QUERIES_OUT)
    for q in d["results"]:
        if q["kind"] == "path_count":
            assert isinstance(q["result"], int)
            assert q["result"] >= 0


def test_queries_path_count_distinct_from_model_count():
    """For at least one target, path_count must differ from model_count to verify the agent did not conflate them."""
    r = reference()
    pcs = {q["target"]: q["result"]
           for q in r["query_results"] if q["kind"] == "path_count"}
    mcs = {q["target"]: q["result"]
           for q in r["query_results"] if q["kind"] == "model_count"}
    common = set(pcs) & set(mcs)
    assert any(pcs[t] != mcs[t] for t in common), (
        "fixture must include a target where path_count != model_count"
    )


def test_queries_essential_vars_shape():
    """essential_vars returns a list of variable names from variable_order."""
    d = load_json(QUERIES_OUT)
    r = reference()
    valid = set(r["var_order"])
    for q in d["results"]:
        if q["kind"] == "essential_vars":
            assert isinstance(q["result"], list)
            for name in q["result"]:
                assert name in valid, f"unknown var {name!r}"


def test_queries_essential_vars_in_var_order():
    """essential_vars output respects variable_order ordering."""
    d = load_json(QUERIES_OUT)
    r = reference()
    order_idx = {n: i for i, n in enumerate(r["var_order"])}
    for q in d["results"]:
        if q["kind"] == "essential_vars":
            indices = [order_idx[n] for n in q["result"]]
            assert indices == sorted(indices), (
                f"essential_vars not in variable_order: {q['result']}"
            )


def test_queries_canonical_hash_64_int():
    """canonical_hash_64 returns a non-negative integer below 2^64."""
    d = load_json(QUERIES_OUT)
    for q in d["results"]:
        if q["kind"] == "canonical_hash_64":
            assert isinstance(q["result"], int)
            assert 0 <= q["result"] < (1 << 64)


def test_queries_support_vars_shape():
    """support_vars returns a sorted-by-variable_order list of variable names."""
    d = load_json(QUERIES_OUT)
    r = reference()
    valid = set(r["var_order"])
    order_idx = {n: i for i, n in enumerate(r["var_order"])}
    for q in d["results"]:
        if q["kind"] == "support_vars":
            assert isinstance(q["result"], list)
            for name in q["result"]:
                assert name in valid
            indices = [order_idx[n] for n in q["result"]]
            assert indices == sorted(indices), (
                f"support_vars not in variable_order: {q['result']}"
            )


def test_queries_kth_lex_model_shape():
    """kth_lex_model returns null or a complete assignment."""
    d = load_json(QUERIES_OUT)
    r = reference()
    expected_keys = set(r["var_order"])
    for q in d["results"]:
        if q["kind"] == "kth_lex_model":
            v = q["result"]
            if v is not None:
                assert isinstance(v, dict)
                assert set(v.keys()) == expected_keys
                for vv in v.values():
                    assert isinstance(vv, bool)


def test_queries_canonical_hash_64_distinct_per_root():
    """Distinct BDD roots in the fixture should produce distinct hashes."""
    r = reference()
    hashes_by_target = {
        q["target"]: q["result"]
        for q in r["query_results"]
        if q["kind"] == "canonical_hash_64"
    }
    targets = list(hashes_by_target.keys())
    assert len(set(hashes_by_target.values())) == len(targets), (
        "all hashes collided — agent likely returned a constant"
    )


def test_queries_stats_total():
    """stats.total_queries equals results length."""
    d = load_json(QUERIES_OUT)
    assert d["stats"]["total_queries"] == len(d["results"])


def test_queries_stats_satisfiable_count():
    """stats.satisfiable_count counts is_satisfiable kind == True."""
    d = load_json(QUERIES_OUT)
    expected = sum(
        1 for q in d["results"]
        if q["kind"] == "is_satisfiable" and q["result"] is True
    )
    assert d["stats"]["satisfiable_count"] == expected


def test_queries_stats_unsatisfiable_count():
    """stats.unsatisfiable_count counts is_satisfiable kind == False."""
    d = load_json(QUERIES_OUT)
    expected = sum(
        1 for q in d["results"]
        if q["kind"] == "is_satisfiable" and q["result"] is False
    )
    assert d["stats"]["unsatisfiable_count"] == expected


# ─── Anchor sanity checks ─────────────────────────────────────────
def test_anchor_sixteen_variables():
    """Spec declares exactly 16 variables."""
    r = reference()
    assert r["num_vars"] == 16


def test_anchor_sixteen_formulas():
    """Spec declares exactly 16 formulas."""
    r = reference()
    assert len(r["spec"]["formulas"]) == 16


def test_anchor_nineteen_operations():
    """Spec declares exactly 19 operations."""
    r = reference()
    assert len(r["spec"]["operations"]) == 19


def test_anchor_forty_one_queries():
    """Spec declares exactly 41 queries."""
    r = reference()
    assert len(r["spec"]["queries"]) == 41


def test_anchor_majority_in_formulas():
    """Fixture must include a majority constructor (NNF rewrites to at_least or at_most)."""
    r = reference()

    def has_majority(e):
        if e.get("op") == "majority":
            return True
        for k in ("args",):
            if k in e:
                if any(has_majority(a) for a in e[k]):
                    return True
        if "arg" in e:
            if has_majority(e["arg"]):
                return True
        if "left" in e:
            if has_majority(e["left"]) or has_majority(e["right"]):
                return True
        return False

    assert any(has_majority(f["expr"]) for f in r["spec"]["formulas"])


def test_anchor_swap_pair_in_operations():
    """Fixture must include at least one swap_pair operation."""
    r = reference()
    assert any(o["op"] == "swap_pair" for o in r["spec"]["operations"])


def test_anchor_g7_is_ite():
    """Operation g7 must be the ITE operation."""
    r = reference()
    g7 = next(o for o in r["spec"]["operations"] if o["name"] == "g7")
    assert g7["op"] == "ite"


def test_anchor_relprod_in_operations():
    """The fixture must include at least one relprod operation."""
    r = reference()
    assert any(o["op"] == "relprod" for o in r["spec"]["operations"])


def test_anchor_cardinality_in_formulas():
    """The fixture must include at_least, at_most, and exactly formulas."""
    r = reference()
    seen_ops = set()

    def walk(e):
        seen_ops.add(e.get("op"))
        if "args" in e:
            for a in e["args"]:
                walk(a)
        if "arg" in e:
            walk(e["arg"])
        if "left" in e:
            walk(e["left"])
            walk(e["right"])

    for f in r["spec"]["formulas"]:
        walk(f["expr"])
    assert "at_least" in seen_ops
    assert "at_most" in seen_ops
    assert "exactly" in seen_ops


def test_anchor_nand_nor_in_formulas():
    """The fixture must include nand and nor formulas."""
    r = reference()
    seen_ops = set()

    def walk(e):
        seen_ops.add(e.get("op"))
        if "args" in e:
            for a in e["args"]:
                walk(a)
        if "arg" in e:
            walk(e["arg"])
        if "left" in e:
            walk(e["left"])
            walk(e["right"])

    for f in r["spec"]["formulas"]:
        walk(f["expr"])
    assert "nand" in seen_ops
    assert "nor" in seen_ops
