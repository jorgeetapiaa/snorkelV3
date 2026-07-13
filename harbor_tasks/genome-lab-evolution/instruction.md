# Control an evolving culture online

The lab protocol and culture dynamics already live under /app and are read-only. Your job is to play the program well: steer one culture through every generation that arrives on the stream without collapsing, and keep enough score across those generations.

Create /app/lab-controller.mjs as a Node.js ESM process with no command-line arguments. The lab writes one observation object per line on standard input, waits for exactly one action object on standard output, applies it, then reveals the next generation. Observations expose the current assay and culture state but never a seed or any future assays. After the last action the lab closes standard input, and the controller must exit successfully without writing any other standard-output lines. Diagnostic text may go to standard error.

Every response must be one JSON line with exactly this shape:

```json
{
  "type": "action",
  "turn_id": "value from the current observation",
  "mode": "contain",
  "response": "folding",
  "commitment": 0,
  "edit": null
}
```

Stream rules and legal fields are defined in /app/lab-protocol. Culture dynamics, scoring, and the sample transcript are in /app/reference. Leave /app/lab-protocol, /app/reference, and /app/package.json unchanged.

The controller must finish every hidden 18-generation culture program without collapse and clear the published broad score floor of 560 points.
