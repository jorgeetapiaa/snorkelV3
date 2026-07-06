# coil

A command-line utility that assigns an integer label to each node of a directed graph.

## Files

- `coil/index.js` - command-line entry point.
- `coil/solver.js` - node-labeling logic, exposed as `label(graph)`.
- `examples/` - sample input/output pairs used as fixtures (`example_001.json` and so on),
  each `{"input": <graph>, "output": <labels>}`.

## Graph format

A graph is `{"n": N, "edges": [[u, v], ...]}`: `N` nodes with ids `0` to `N-1`, and each
`[u, v]` a directed edge from `u` to `v`. Directed cycles are allowed. A labeling is an array
of `N` integers, one per node in node-index order.

## Usage

    node . apply input.json output.json

`input.json` is `{"graph": <graph>}`; the labeling is written to `output.json` as
`{"labels": <array>}`.

No dependencies; runs offline.
