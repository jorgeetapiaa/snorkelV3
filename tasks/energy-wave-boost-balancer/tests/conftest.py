"""Shared fixtures and static-analysis utilities for the energy boost task tests."""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Callable, Dict, List, Set

import pytest

SOLUTION_PATH = Path("/app/energy_boost_balancer.py")

PROHIBITED_SEQUENCE_METHODS = {
    "append",
    "extend",
    "insert",
    "pop",
    "remove",
    "clear",
}
PROHIBITED_CONSTRUCTORS = {"list", "tuple", "set", "dict", "deque"}
COMPREHENSION_NODES = (ast.ListComp, ast.SetComp, ast.DictComp)


def _read_solution_source() -> str:
    if not SOLUTION_PATH.exists():
        pytest.fail(
            "Solution file /app/energy_boost_balancer.py must exist for this task."
        )
    return SOLUTION_PATH.read_text()


@pytest.fixture(scope="module")
def solution_code() -> str:
    """Raw source code of the participant's solution."""
    return _read_solution_source()


@pytest.fixture(scope="module")
def solution_ast(solution_code: str) -> ast.AST:
    """Parsed AST of the solution."""
    return ast.parse(solution_code)


@pytest.fixture(scope="module")
def defined_functions(solution_ast: ast.AST) -> Dict[str, ast.FunctionDef]:
    """Map of function names to their AST nodes."""
    functions: Dict[str, ast.FunctionDef] = {}
    for node in ast.walk(solution_ast):
        if isinstance(node, ast.FunctionDef):
            functions[node.name] = node

    if "compute_min_total_boost" not in functions:
        pytest.fail(
            "Required function 'compute_min_total_boost' is missing from "
            "energy_boost_balancer.py"
        )
    return functions


@pytest.fixture(scope="module")
def compute_function(solution_code: str) -> Callable[[list[int]], int]:
    """Callable handle to compute_min_total_boost defined by the agent."""
    namespace: Dict[str, object] = {"__builtins__": __builtins__}
    compiled = compile(solution_code, filename="energy_boost_balancer.py", mode="exec")
    exec(compiled, namespace, namespace)
    func = namespace.get("compute_min_total_boost")
    if not callable(func):
        pytest.fail(
            "compute_min_total_boost must be defined as a callable function "
            "in energy_boost_balancer.py"
        )
    return func  # type: ignore[return-value]


def _is_constant(node: ast.AST) -> bool:
    """Return True if the AST node is provably constant-sized."""
    if isinstance(node, ast.Constant):
        return True
    if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
        return all(_is_constant(elt) for elt in node.elts)
    if isinstance(node, ast.Dict):
        return all(
            (key is None or _is_constant(key)) and _is_constant(value)
            for key, value in zip(node.keys, node.values)
            if value is not None
        )
    return False


def _build_call_graph(functions: Dict[str, ast.FunctionDef]) -> Dict[str, Set[str]]:
    graph: Dict[str, Set[str]] = {name: set() for name in functions}
    for name, func in functions.items():
        for node in ast.walk(func):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                called = node.func.id
                if called in functions:
                    graph[name].add(called)
    return graph


def _reachable_from(graph: Dict[str, Set[str]], start: str) -> Set[str]:
    if start not in graph:
        return set()

    visited: Set[str] = set()
    stack: List[str] = [start]

    while stack:
        current = stack.pop()
        if current in visited:
            continue
        visited.add(current)
        stack.extend(graph[current])
    return visited


def _detect_dynamic_allocations(
    functions: Dict[str, ast.FunctionDef],
) -> List[str]:
    """Return descriptions of constructs that allocate O(n) auxiliary storage."""
    violations: List[str] = []

    graph = _build_call_graph(functions)
    targets = _reachable_from(graph, "compute_min_total_boost")
    if not targets:
        targets = {"compute_min_total_boost"}

    for func_name in targets:
        func_node = functions.get(func_name)
        if func_node is None:
            continue

        for node in ast.walk(func_node):
            if isinstance(node, COMPREHENSION_NODES):
                violations.append(
                    f"{func_name}: comprehension detected (builds proportional container)"
                )
                continue

            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult):
                if isinstance(node.left, ast.List) or isinstance(node.right, ast.List):
                    other_side = node.right if isinstance(node.left, ast.List) else node.left
                    if not _is_constant(other_side):
                        violations.append(
                            f"{func_name}: list multiplication by non-constant size detected"
                        )
                        continue

            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Subscript):
                if isinstance(node.value.slice, ast.Slice):
                    slice_node = node.value.slice
                    if (
                        slice_node.lower is None
                        and slice_node.upper is None
                        and slice_node.step is None
                    ):
                        violations.append(
                            f"{func_name}: list slicing copy (value[:]) detected"
                        )
                        continue

            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    constructor_name = node.func.id
                    if constructor_name in PROHIBITED_CONSTRUCTORS:
                        if any(not _is_constant(arg) for arg in node.args):
                            violations.append(
                                f"{func_name}: call to {constructor_name}() with variable-sized argument"
                            )
                            continue
                elif isinstance(node.func, ast.Attribute):
                    if node.func.attr in PROHIBITED_SEQUENCE_METHODS:
                        violations.append(
                            f"{func_name}: call to {node.func.attr}() indicates dynamic sequence growth"
                        )
                        continue

    return violations


def _detect_recursive_cycles(
    functions: Dict[str, ast.FunctionDef],
) -> List[str]:
    """Return string representations of recursion cycles among local functions."""
    graph = _build_call_graph(functions)

    cycles: List[str] = []
    visited: Set[str] = set()
    stack: List[str] = []

    def dfs(current: str) -> None:
        visited.add(current)
        stack.append(current)
        for neighbor in graph[current]:
            if neighbor not in visited:
                dfs(neighbor)
            elif neighbor in stack:
                idx = stack.index(neighbor)
                cycle = stack[idx:] + [neighbor]
                cycles.append(" -> ".join(cycle))
        stack.pop()

    for node in graph:
        if node not in visited:
            dfs(node)

    unique_cycles: List[str] = []
    seen: Set[str] = set()
    for cycle in cycles:
        if cycle not in seen:
            seen.add(cycle)
            unique_cycles.append(cycle)

    return unique_cycles


@pytest.fixture(scope="module")
def space_violations(defined_functions: Dict[str, ast.FunctionDef]) -> List[str]:
    """List of reasons why the solution violates the O(1) space constraint."""
    return _detect_dynamic_allocations(defined_functions)


@pytest.fixture(scope="module")
def recursion_cycles(
    defined_functions: Dict[str, ast.FunctionDef]
) -> List[str]:
    """List of recursion cycles among solution-defined functions."""
    return _detect_recursive_cycles(defined_functions)

