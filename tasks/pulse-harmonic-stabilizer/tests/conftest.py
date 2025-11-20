import ast
import sys
from pathlib import Path

import pytest

SCRIPT_PATH = Path("/app/pulse_harmonic_stabilizer.py")

# Ensure the module can be imported
if str(SCRIPT_PATH.parent) not in sys.path:
    sys.path.insert(0, str(SCRIPT_PATH.parent))


@pytest.fixture(scope="session")
def solution_source() -> str:
    """Load the source of the candidate solution module."""
    return SCRIPT_PATH.read_text(encoding="utf-8")


@pytest.fixture(scope="session")
def solution_ast(solution_source: str) -> ast.AST:
    """Parse the solution module into an AST."""
    return ast.parse(solution_source)


def _get_compute_func_node(module_ast: ast.AST) -> ast.FunctionDef:
    """Locate the compute_min_total_charge function in the module AST."""
    for node in module_ast.body:
        if isinstance(node, ast.FunctionDef) and node.name == "compute_min_total_charge":
            return node
    pytest.fail(
        "compute_min_total_charge function not found in pulse_harmonic_stabilizer module"
    )


@pytest.fixture(scope="session")
def compute_func_ast(solution_ast: ast.AST) -> ast.FunctionDef:
    """Fixture that returns the AST node for compute_min_total_charge."""
    return _get_compute_func_node(solution_ast)


def test_space_complexity_constraint(compute_func_ast: ast.FunctionDef) -> None:
    """Verify that compute_min_total_charge does not allocate dynamic containers.

    The constant-space requirement applies only to the implementation of
    compute_min_total_charge itself. Helper CLI code that parses pulses.txt is
    allowed to build a list of input integers, as described in task.yaml.
    """
    forbidden = (
        ast.List,
        ast.Dict,
        ast.Set,
        ast.ListComp,
        ast.DictComp,
        ast.SetComp,
    )
    for node in ast.walk(compute_func_ast):
        if isinstance(node, forbidden):
            pytest.fail(
                "Forbidden dynamic structure detected inside compute_min_total_charge; "
                "violates the constant-space constraint."
            )


def test_no_recursion_in_compute(compute_func_ast: ast.FunctionDef) -> None:
    """Ensure compute_min_total_charge is implemented iteratively, without recursion."""
    for node in ast.walk(compute_func_ast):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id == "compute_min_total_charge":
                pytest.fail(
                    "Recursion detected: compute_min_total_charge must not call itself; "
                    "the implementation must be purely iterative."
                )


def _load_solution_module():
    """Load and return the solution module."""
    import pulse_harmonic_stabilizer
    return pulse_harmonic_stabilizer


@pytest.fixture(scope="session")
def compute_function():
    """Import and return the compute_min_total_charge function from the solution module."""
    module = _load_solution_module()
    return module.compute_min_total_charge
