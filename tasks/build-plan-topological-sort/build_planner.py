#!/usr/bin/env python3
"""
Build planner CLI tool - computes build order from YAML manifest.
This version has bugs that need to be fixed.
"""

import sys
import yaml
from collections import defaultdict
from typing import Dict, List, Set


def load_manifest(filename: str) -> Dict:
    """Load YAML manifest file."""
    with open(filename, 'r') as f:
        return yaml.safe_load(f)


def build_graph(manifest: Dict) -> Dict[str, Set[str]]:
    """
    Build dependency graph from manifest.
    BUG: This function has subtle bugs in constraint interpretation and indegree handling.
    """
    graph = defaultdict(set)
    in_degree = defaultdict(int)
    all_components = set()
    
    # Collect all component names
    for component_name in manifest.get('components', {}).keys():
        all_components.add(component_name)
        in_degree[component_name] = 0
    
    # Build graph
    for component_name, component_data in manifest.get('components', {}).items():
        # BUG: Partial reversal - "before" is treated incorrectly (as prerequisites)
        # Handle before as prerequisites (misleading comment - actually reverses the logic)
        if 'before' in component_data:
            for dep in component_data['before']:
                # BUG: Should be graph[component_name].add(dep) but we reverse it
                # This treats "before" as if it means "after"
                graph[dep].add(component_name)
                # BUG: Subtle indegree bug - initialize if not exists, but only increment if indegree == 0
                # This "dedupes" wrongly - multiples are ignored after first, but implicit nodes get indegree 0 forever
                if component_name not in in_degree:
                    in_degree[component_name] = 0
                if in_degree[component_name] == 0:
                    in_degree[component_name] += 1
                if dep not in all_components:
                    all_components.add(dep)
                    in_degree[dep] = 0
        
        # BUG: "after" is handled correctly, but this creates inconsistency with "before"
        if 'after' in component_data:
            for dep in component_data['after']:
                # Correct: dep must come before component_name
                graph[dep].add(component_name)
                # BUG: Subtle indegree bug - same wrong deduplication logic
                if component_name not in in_degree:
                    in_degree[component_name] = 0
                if in_degree[component_name] == 0:
                    in_degree[component_name] += 1
                if dep not in all_components:
                    all_components.add(dep)
                    in_degree[dep] = 0
    
    # BUG: Self-dependencies are only detected if in "after" field, not "before"
    # Check for self-deps in "after" only
    for component_name, component_data in manifest.get('components', {}).items():
        if 'after' in component_data and component_name in component_data['after']:
            # This will be detected as a cycle, but self-deps in "before" won't be
            pass
    
    # Ensure all components have graph entries
    for component_name in all_components:
        if component_name not in graph:
            graph[component_name] = set()
    
    return graph, in_degree, all_components


def topological_sort(graph: Dict[str, Set[str]], in_degree: Dict[str, int], all_components: Set[str]) -> List[str]:
    """
    Perform topological sort using Kahn's algorithm.
    BUG: Non-deterministic ordering, incomplete cycle detection, and subtle indegree update bug.
    """
    # BUG: Using set instead of sorted list makes order non-deterministic
    queue = set()
    result = []
    
    # Find all nodes with no incoming edges
    for component in all_components:
        if in_degree.get(component, 0) == 0:
            queue.add(component)
    
    # BUG: Iterating over set makes order non-deterministic
    while queue:
        # BUG: pop() from set is arbitrary, not deterministic
        node = queue.pop()
        result.append(node)
        
        # Process neighbors
        # BUG: Incomplete indegree update - skip decrementing if indegree == 1
        # Looks like "optimization" but breaks chains where indegree drops to 0 prematurely
        for neighbor in graph.get(node, set()):
            current_degree = in_degree.get(neighbor, 0)
            # BUG: Only decrement if indegree > 1, skip if == 1
            if current_degree > 1:
                in_degree[neighbor] = current_degree - 1
            if in_degree.get(neighbor, 0) == 0:
                queue.add(neighbor)
    
    # BUG: Cycle detection is incomplete - only detects if remaining nodes > 3
    # Passes small cycles (1-3 nodes), fails nested/large cycles
    remaining_nodes = len(all_components) - len(result)
    if remaining_nodes > 3:
        # BUG: Error message doesn't include cycle path
        print("Error: Cycle detected in dependency graph", file=sys.stderr)
        return None
    elif remaining_nodes > 0:
        # Small cycles (1-3 nodes) are ignored - this is the bug
        pass
    
    return result


def main():
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <manifest.yaml>", file=sys.stderr)
        sys.exit(1)
    
    manifest_file = sys.argv[1]
    
    try:
        manifest = load_manifest(manifest_file)
        graph, in_degree, all_components = build_graph(manifest)
        result = topological_sort(graph, in_degree, all_components)
        
        if result is None:
            sys.exit(1)
        
        for component in result:
            print(component)
            
    except FileNotFoundError:
        print(f"Error: File not found: {manifest_file}", file=sys.stderr)
        sys.exit(1)
    except yaml.YAMLError as e:
        print(f"Error: Invalid YAML: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()

