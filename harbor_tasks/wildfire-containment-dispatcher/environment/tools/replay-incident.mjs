#!/usr/bin/env node
import { spawn } from "node:child_process";
import { readFile } from "node:fs/promises";
import { createInterface } from "node:readline";
import {
  applyAction,
  createState,
  incidentResult,
  observationFor,
} from "../emberline/engine.mjs";

function emit(payload, code = 0) {
  process.stdout.write(`${JSON.stringify(payload)}\n`);
  process.exitCode = code;
}

if (process.argv.length !== 4) {
  emit({ status: "error", error: "usage: replay-incident CONTROLLER_PATH INCIDENT_PATH" }, 2);
} else {
  const incident = JSON.parse(await readFile(process.argv[3], "utf8"));
  const state = createState(incident);
  const child = spawn(process.execPath, [process.argv[2]], {
    cwd: process.cwd(),
    stdio: ["pipe", "pipe", "pipe"],
  });
  const lines = createInterface({ input: child.stdout, crlfDelay: Infinity });
  const actions = lines[Symbol.asyncIterator]();
  let diagnostics = "";
  child.stderr.setEncoding("utf8");
  child.stderr.on("data", (chunk) => {
    diagnostics += chunk;
  });

  try {
    while (state.turn < state.incident.turns && !state.failed) {
      child.stdin.write(`${JSON.stringify(observationFor(state))}\n`);
      const response = await actions.next();
      if (response.done) {
        throw new Error(`controller stopped before responding: ${diagnostics.trim()}`);
      }
      let action;
      try {
        action = JSON.parse(response.value);
      } catch {
        throw new Error("controller must write exactly one JSON action line per observation");
      }
      applyAction(state, action);
    }
    const result = incidentResult(state);
    emit(result, result.status === "complete" ? 0 : 1);
  } catch (error) {
    emit({ status: "error", error: error.message }, 1);
  } finally {
    child.stdin.end();
    child.kill("SIGTERM");
  }
}
