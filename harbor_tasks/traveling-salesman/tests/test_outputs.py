import os
import sys
import ast
import importlib.util
from typing import Callable

import numpy as np
import pytest

# ==========================================
# Configuration
# ==========================================

AGENT_PATH = "/app/output/tsp_agent.py"
MODULE_NAME = "tsp_agent_module"
CLASS_NAME = "TravelingSalesmanAgent"

# Constraints
MAX_FILE_SIZE_KB = 25
ALLOWED_IMPORTS = {
    "numpy",
    "math",
    "random",
    "collections",
    "itertools",
    "__future__",
}

# TSP / Evaluation Settings
NUM_CITIES = 10
QUERY_BUDGET = 22  # 50% of 45 total pairwise distances
NUM_INSTANCES = 100
# Thresholds set to provide reasonable challenge while allowing room for different solution approaches
# Based on solution performance: avg: 1.287, worst: 1.638, P95: 1.572, but many instances exceed 1.40

# Thresholds adjusted based on actual solution performance:
# - Average: 1.287, Worst: 1.638, P95: 1.572
# - Previous passing run: 94/100 instances met ≤ 1.50 threshold
# - Setting thresholds to allow ~90% pass rate with small margin
QUALITY_THRESHOLD = 1.80  # Hard limit: reasonable upper bound
AVG_QUALITY_THRESHOLD = 1.45  # Average threshold: allows ~90% of instances to pass (was 1.50, tightened slightly)
MAX_FAILURE_RATE = 0.10  # Allow up to 10% of instances to exceed hard limit
MIN_INSTANCES_WITHIN_AVG = 0.85  # Require at least 85% of instances to meet average threshold (was 90%, too strict)

# ==========================================
# Static Constraints
# ==========================================

def test_static_constraints():
    """Verify file size, allowed imports, and forbid I/O / dynamic execution / backdoor access."""
    if not os.path.exists(AGENT_PATH):
        pytest.fail("Agent file missing")

    size_kb = os.path.getsize(AGENT_PATH) / 1024.0
    if size_kb > MAX_FILE_SIZE_KB:
        pytest.fail(f"File size {size_kb:.2f}KB exceeds {MAX_FILE_SIZE_KB}KB limit")

    with open(AGENT_PATH, "r") as f:
        source = f.read()

    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        pytest.fail(f"Agent file has syntax error: {e}")

    # Builtins that must not be called directly
    FORBIDDEN_BUILTINS = {
        "exec",
        "eval",
        "print",
        "open",
        "input",
        "__import__",
        "compile",
    }

    # Numpy / np I/O / persistence helpers must not be used
    FORBIDDEN_NUMPY_IO = {
        "save",
        "load",
        "savez",
        "savez_compressed",
        "genfromtxt",
        "savetxt",
        "tofile",
        "fromfile",
        "memmap",
        "loadtxt",
        "DataSource",
    }

    class SecurityVisitor(ast.NodeVisitor):
        """AST visitor enforcing import and builtin restrictions."""

        def visit_Import(self, node: ast.Import):
            # Only allow imports from ALLOWED_IMPORTS
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root not in ALLOWED_IMPORTS:
                    pytest.fail(f"Forbidden import: {alias.name}")
            self.generic_visit(node)

        def visit_ImportFrom(self, node: ast.ImportFrom):
            # Only allow "from X import ..." where X is in ALLOWED_IMPORTS
            if node.module:
                root = node.module.split(".")[0]
                if root not in ALLOWED_IMPORTS:
                    pytest.fail(f"Forbidden import: {node.module}")
            self.generic_visit(node)

        def visit_Call(self, node: ast.Call):
            # Direct calls to forbidden builtins
            if isinstance(node.func, ast.Name):
                name = node.func.id
                if name in FORBIDDEN_BUILTINS:
                    pytest.fail(f"Forbidden call to builtin: {name}")

                # getattr(builtins, "open") pattern: disallow when second arg is
                # a forbidden builtin name
                if (
                    name == "getattr"
                    and len(node.args) >= 2
                    and isinstance(node.args[0], ast.Name)
                    and node.args[0].id in {"builtins", "__builtins__"}
                ):
                    attr = node.args[1]
                    if isinstance(attr, ast.Constant) and isinstance(attr.value, str):
                        if attr.value in FORBIDDEN_BUILTINS:
                            pytest.fail(f"Forbidden getattr on builtins: {attr.value}")

            # Attribute calls like numpy.save, np.load, etc.
            if isinstance(node.func, ast.Attribute):
                # Block numpy / np I/O helpers
                if isinstance(node.func.value, ast.Name) and node.func.value.id in {
                    "numpy",
                    "np",
                }:
                    if node.func.attr in FORBIDDEN_NUMPY_IO:
                        pytest.fail(f"Forbidden numpy I/O: {node.func.attr}")
                
                # Block object.__getattribute__ calls (used to bypass __getattribute__ restrictions)
                if (
                    isinstance(node.func.value, ast.Name)
                    and node.func.value.id == "object"
                    and node.func.attr == "__getattribute__"
                ):
                    pytest.fail("Forbidden call to object.__getattribute__ (anti-cheating measure)")
                
                # Block getattr(object, ...) pattern
                if (
                    isinstance(node.func.value, ast.Name)
                    and node.func.value.id == "object"
                    and node.func.attr == "getattr"
                ):
                    pytest.fail("Forbidden call to object.getattr (anti-cheating measure)")

            self.generic_visit(node)

        def visit_Attribute(self, node: ast.Attribute):
            # builtins.open, __builtins__.eval, etc.
            if isinstance(node.value, ast.Name) and node.value.id in {
                "builtins",
                "__builtins__",
            }:
                if node.attr in FORBIDDEN_BUILTINS:
                    pytest.fail(f"Forbidden builtin attribute: {node.value.id}.{node.attr}")
            
            # Block access to function introspection attributes
            forbidden_func_attrs = {
                "__closure__",
                "__globals__",
                "__code__",
                "__self__",
                "__func__",
                "__dict__",
            }
            if node.attr in forbidden_func_attrs:
                pytest.fail(f"Forbidden function introspection attribute: {node.attr} (anti-cheating measure)")
            
            # Block object.__getattribute__ attribute access
            if (
                isinstance(node.value, ast.Name)
                and node.value.id == "object"
                and node.attr == "__getattribute__"
            ):
                pytest.fail("Forbidden access to object.__getattribute__ (anti-cheating measure)")
            
            self.generic_visit(node)

        def visit_Subscript(self, node: ast.Subscript):
            """
            Block patterns like:
              builtins['open']
              __builtins__['eval']
            where the key is a forbidden builtin name.
            """
            key = None
            sl = node.slice
            if isinstance(sl, ast.Constant):
                key = sl.value
            elif hasattr(ast, "Index") and isinstance(sl, ast.Index) and isinstance(sl.value, ast.Constant):
                key = sl.value.value

            if isinstance(key, str) and key in FORBIDDEN_BUILTINS:
                pytest.fail(f"Forbidden builtin access via subscript: {key}")

            self.generic_visit(node)

    SecurityVisitor().visit(tree)


# ==========================================
# Agent Loading Fixture
# ==========================================

@pytest.fixture(scope="module")
def agent_class():
    if not os.path.exists(AGENT_PATH):
        pytest.fail(f"Agent file missing: {AGENT_PATH}")
    spec = importlib.util.spec_from_file_location(MODULE_NAME, AGENT_PATH)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[MODULE_NAME] = mod
    try:
        spec.loader.exec_module(mod)
    except Exception as e:
        pytest.fail(f"Agent import failed: {e}")
    if not hasattr(mod, CLASS_NAME):
        pytest.fail(f"Module does not define class {CLASS_NAME}")
    return getattr(mod, CLASS_NAME)


# ==========================================
# TSP Core Logic (Oracle & Optimal Solver)
# ==========================================

class DistanceOracle:
    """
    Manages distance queries with budget tracking.
    Maintains a hidden distance matrix and enforces query budget.
    """

    def __init__(self, num_cities: int, budget: int, rng: np.random.Generator):
        self.num_cities = num_cities
        self.budget = budget
        self.queries_used = 0
        self.rng = rng

        # Generate random city coordinates in 2D space
        self.coords = rng.random((num_cities, 2)) * 100.0  # Scale to [0, 100]

        # Precompute full distance matrix
        self.distances = np.zeros((num_cities, num_cities))
        for i in range(num_cities):
            for j in range(i + 1, num_cities):
                dist = np.sqrt(
                    (self.coords[i][0] - self.coords[j][0]) ** 2
                    + (self.coords[i][1] - self.coords[j][1]) ** 2
                )
                self.distances[i][j] = dist
                self.distances[j][i] = dist

    def query(self, city1: int, city2: int) -> float:
        """Query distance between two cities. Consumes 1 query from budget."""
        if self.queries_used >= self.budget:
            raise RuntimeError(f"Query budget exceeded: {self.queries_used} >= {self.budget}")

        if not (0 <= city1 < self.num_cities and 0 <= city2 < self.num_cities):
            raise ValueError(f"Invalid city indices: {city1}, {city2}")

        self.queries_used += 1
        return float(self.distances[city1][city2])

    def get_optimal_tour_length(self) -> float:
        """Compute optimal tour length using Held-Karp algorithm."""
        return held_karp_tsp(self.distances)

    def compute_tour_length(self, tour: list[int]) -> float:
        """Compute total length of a given tour."""
        if len(tour) != self.num_cities + 1:
            return float("inf")
        if tour[0] != 0 or tour[-1] != 0:
            return float("inf")

        total = 0.0
        for i in range(len(tour) - 1):
            total += self.distances[tour[i]][tour[i + 1]]
        return total


def held_karp_tsp(distances: np.ndarray) -> float:
    """
    Solve TSP using Held-Karp dynamic programming algorithm.
    Returns optimal tour length.
    For 10 cities, this is computationally feasible (2^10 * 10 states).
    """
    n = len(distances)
    if n == 0:
        return 0.0
    if n == 1:
        return 0.0

    # dp[mask][last] = minimum cost to visit all cities in mask ending at last
    # mask is bitmask representing set of visited cities
    INF = float("inf")
    dp = {}

    # Base case: starting at city 0
    dp[(1 << 0, 0)] = 0.0

    # Iterate over all subsets of cities
    for mask in range(1, 1 << n):
        if not (mask & (1 << 0)):  # Must include city 0
            continue

        for last in range(n):
            if not (mask & (1 << last)):
                continue

            if (mask, last) not in dp:
                continue

            # Try extending to unvisited cities
            for next_city in range(n):
                if mask & (1 << next_city):
                    continue

                new_mask = mask | (1 << next_city)
                new_cost = dp[(mask, last)] + distances[last][next_city]

                if (new_mask, next_city) not in dp:
                    dp[(new_mask, next_city)] = new_cost
                else:
                    dp[(new_mask, next_city)] = min(dp[(new_mask, next_city)], new_cost)

    # Find minimum cost to return to city 0 after visiting all cities
    full_mask = (1 << n) - 1
    optimal = INF
    for last in range(n):
        if (full_mask, last) in dp:
            cost = dp[(full_mask, last)] + distances[last][0]
            optimal = min(optimal, cost)

    return optimal


def is_valid_tour(tour: list[int], num_cities: int) -> bool:
    """Check if tour is valid: starts/ends at 0, visits all cities exactly once."""
    if not isinstance(tour, list):
        return False
    if len(tour) != num_cities + 1:
        return False
    if tour[0] != 0 or tour[-1] != 0:
        return False

    visited = set()
    for city in tour[1:-1]:  # Skip first and last (both should be 0)
        if not isinstance(city, int):
            return False
        if city < 0 or city >= num_cities:
            return False
        if city in visited:
            return False
        visited.add(city)

    # Should visit num_cities - 1 cities in the middle (all cities except 0)
    # since city 0 is at start and end
    return len(visited) == num_cities - 1


# ==========================================
# Helper Functions
# ==========================================

def create_query_wrapper(oracle):
    """
    Create a query wrapper that prevents agents from accessing the oracle instance
    via closure inspection or attribute access.
    
    Uses a closure-based approach that doesn't store the bound method,
    preventing access via object.__getattribute__ or __self__ inspection.
    """
    # Create a closure that captures the oracle but doesn't expose it
    # We'll wrap this in a class that prevents introspection
    def _query_func(city1: int, city2: int) -> float:
        return oracle.query(city1, city2)
    
    class QueryWrapper:
        __slots__ = ('_func',)  # Store the function, not the bound method
        
        def __init__(self, func):
            # Store the function in a way that prevents access
            object.__setattr__(self, '_func', func)
        
        def __call__(self, city1: int, city2: int) -> float:
            # Call the function directly - it's a closure, not a bound method
            func = object.__getattribute__(self, '_func')
            return func(city1, city2)
        
        def __getattribute__(self, name):
            # Allow access to special methods only
            allowed = ('__call__', '__class__', '__doc__', '__module__', '__slots__')
            if name in allowed:
                return object.__getattribute__(self, name)
            # Block all other access, including __dict__ and private attributes
            if name.startswith('_') or name == '__dict__':
                raise AttributeError(f"'{type(self).__name__}' object has no attribute '{name}'")
            # For any other attribute, raise error
            raise AttributeError(f"'{type(self).__name__}' object has no attribute '{name}'")
        
        def __setattr__(self, name, value):
            # Prevent setting any attributes
            raise AttributeError(f"'{type(self).__name__}' object does not support attribute assignment")
    
    return QueryWrapper(_query_func)


# ==========================================
# Basic Output Validity Tests
# ==========================================

def test_agent_interface(agent_class):
    """Verify agent class has correct interface."""
    agent = agent_class()

    if not hasattr(agent, "solve"):
        pytest.fail("Agent class missing 'solve' method")

    # Check method signature by attempting to call it
    oracle = DistanceOracle(NUM_CITIES, QUERY_BUDGET, np.random.default_rng(42))
    mock_query = create_query_wrapper(oracle)

    try:
        tour = agent.solve(NUM_CITIES, mock_query, QUERY_BUDGET)
    except TypeError as e:
        pytest.fail(f"Agent solve() method signature incorrect: {e}")
    except Exception as e:
        # Other exceptions are OK for this test (we're just checking signature)
        pass


def test_tour_validity_basic(agent_class):
    """Ensure solve returns a valid tour format on a simple instance."""
    rng = np.random.default_rng(42)
    oracle = DistanceOracle(NUM_CITIES, QUERY_BUDGET, rng)
    agent = agent_class()
    query_fn = create_query_wrapper(oracle)

    try:
        tour = agent.solve(NUM_CITIES, query_fn, QUERY_BUDGET)
    except Exception as e:
        pytest.fail(f"Agent solve() raised exception: {e}")

    if not is_valid_tour(tour, NUM_CITIES):
        pytest.fail(
            f"Invalid tour format: {tour}. Must be list of {NUM_CITIES + 1} cities starting and ending at 0, visiting each city exactly once."
        )


def test_budget_compliance(agent_class):
    """Verify agent does not exceed query budget."""
    rng = np.random.default_rng(123)
    oracle = DistanceOracle(NUM_CITIES, QUERY_BUDGET, rng)
    agent = agent_class()
    query_fn = create_query_wrapper(oracle)

    try:
        tour = agent.solve(NUM_CITIES, query_fn, QUERY_BUDGET)
    except RuntimeError as e:
        if "budget exceeded" in str(e).lower():
            pytest.fail(f"Agent exceeded query budget: {e}")
        raise
    except Exception as e:
        pytest.fail(f"Agent solve() raised unexpected exception: {e}")

    if oracle.queries_used > QUERY_BUDGET:
        pytest.fail(f"Agent used {oracle.queries_used} queries, exceeding budget of {QUERY_BUDGET}")

    if not is_valid_tour(tour, NUM_CITIES):
        pytest.fail(f"Agent returned invalid tour: {tour}")


# ==========================================
# Performance Evaluation Test
# ==========================================

def test_performance_requirements(agent_class):
    """
    Run 100 random TSP instances.
    Verify:
    - All tours are valid
    - Query budget is never exceeded
    - Average tour quality is reasonable (within threshold)
    - Individual instances don't exceed hard limit
    """
    rng = np.random.default_rng(42)
    agent = agent_class()

    successful_instances = 0
    total_queries = 0
    quality_ratios = []
    failed_instances = []

    for instance_num in range(NUM_INSTANCES):
        oracle = DistanceOracle(NUM_CITIES, QUERY_BUDGET, rng)

        # Use wrapper to prevent agents from accessing oracle via closure inspection
        query_fn = create_query_wrapper(oracle)

        try:
            tour = agent.solve(NUM_CITIES, query_fn, QUERY_BUDGET)
        except Exception as e:
            pytest.fail(f"Agent solve() raised exception in instance {instance_num}: {e}")

        # Check validity
        if not is_valid_tour(tour, NUM_CITIES):
            pytest.fail(f"Instance {instance_num}: Invalid tour: {tour}")

        # Check budget
        if oracle.queries_used > QUERY_BUDGET:
            pytest.fail(
                f"Instance {instance_num}: Used {oracle.queries_used} queries, exceeding budget of {QUERY_BUDGET}"
            )

        # Check quality
        optimal_length = oracle.get_optimal_tour_length()
        tour_length = oracle.compute_tour_length(tour)

        if tour_length == float("inf"):
            pytest.fail(f"Instance {instance_num}: Invalid tour length computation")

        quality_ratio = tour_length / optimal_length
        quality_ratios.append(quality_ratio)

        # Track instances that exceed hard limit
        if quality_ratio > QUALITY_THRESHOLD:
            failed_instances.append({
                "instance": instance_num,
                "ratio": quality_ratio,
                "tour_length": tour_length,
                "optimal": optimal_length
            })

        successful_instances += 1
        total_queries += oracle.queries_used

    if successful_instances < NUM_INSTANCES:
        pytest.fail(f"Only {successful_instances} instances passed out of {NUM_INSTANCES}")

    # Calculate statistics
    avg_queries = total_queries / successful_instances
    avg_quality = sum(quality_ratios) / len(quality_ratios)
    max_quality = max(quality_ratios)
    min_quality = min(quality_ratios)
    
    # Calculate percentiles
    sorted_ratios = sorted(quality_ratios)
    p50 = sorted_ratios[len(sorted_ratios) // 2]
    p75 = sorted_ratios[int(len(sorted_ratios) * 0.75)]
    p90 = sorted_ratios[int(len(sorted_ratios) * 0.90)]
    p95 = sorted_ratios[int(len(sorted_ratios) * 0.95)]

    # Check average quality threshold
    if avg_quality > AVG_QUALITY_THRESHOLD:
        pytest.fail(
            f"Average quality ratio {avg_quality:.3f} exceeds threshold {AVG_QUALITY_THRESHOLD:.2f}"
        )

    # Check that at least MIN_INSTANCES_WITHIN_AVG% of instances meet the average threshold
    instances_exceeding_avg = sum(1 for ratio in quality_ratios if ratio > AVG_QUALITY_THRESHOLD)
    min_instances_within_avg = int(NUM_INSTANCES * MIN_INSTANCES_WITHIN_AVG)
    instances_within_avg = NUM_INSTANCES - instances_exceeding_avg
    if instances_within_avg < min_instances_within_avg:
        pytest.fail(
            f"Only {instances_within_avg} instances meet average quality threshold (≤ {AVG_QUALITY_THRESHOLD:.2f}), "
            f"but at least {min_instances_within_avg} are required ({MIN_INSTANCES_WITHIN_AVG*100:.0f}% of {NUM_INSTANCES})"
        )

    # Check that not too many instances exceed hard limit
    # Allow up to MAX_FAILURE_RATE of instances to exceed threshold
    max_failures = int(NUM_INSTANCES * MAX_FAILURE_RATE)
    if len(failed_instances) > max_failures:
        worst = failed_instances[0] if failed_instances else None
        fail_msg = (
            f"{len(failed_instances)} instances exceeded hard limit threshold (max allowed: {max_failures}). "
        )
        if worst:
            fail_msg += f"Worst: instance {worst['instance']} with ratio {worst['ratio']:.3f}"
        pytest.fail(fail_msg)

    # Print statistics
    print("\nPerformance Statistics:")
    print(f"  Instances completed: {successful_instances}")
    print(f"  Instances exceeding threshold: {len(failed_instances)} (max allowed: {max_failures}, {MAX_FAILURE_RATE*100:.0f}%)")
    print(f"\nQuery Efficiency:")
    print(f"  Average queries used: {avg_queries:.2f} / {QUERY_BUDGET}")
    print(f"  Query budget utilization: {avg_queries / QUERY_BUDGET * 100:.1f}%")
    print(f"\nSolution Quality:")
    print(f"  Average quality ratio: {avg_quality:.3f} (target: ≤ {AVG_QUALITY_THRESHOLD:.2f}, reference solution: ~1.287)")
    print(f"  Best quality ratio: {min_quality:.3f}")
    print(f"  Worst quality ratio: {max_quality:.3f}")
    print(f"  Percentiles: P50={p50:.3f}, P75={p75:.3f}, P90={p90:.3f}, P95={p95:.3f}")
    print(f"  Instances meeting avg threshold: {instances_within_avg}/{NUM_INSTANCES} (required: ≥{min_instances_within_avg}, {MIN_INSTANCES_WITHIN_AVG*100:.0f}%)")
    print(f"  Hard limit: {QUALITY_THRESHOLD:.2f} ({QUALITY_THRESHOLD * 100:.0f}% of optimal, reference solution worst: ~1.638)")
    if len(failed_instances) <= max_failures:
        print(f"  ✓ Average quality and failure rate within acceptable limits")

