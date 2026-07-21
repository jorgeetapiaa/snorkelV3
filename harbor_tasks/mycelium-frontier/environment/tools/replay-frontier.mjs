#!/usr/bin/env node
import { spawn } from "node:child_process";
import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { replayPlan, validateCampaign } from "../frontier/engine.mjs";

function emit(payload, code = 0) {
  process.stdout.write(`${JSON.stringify(payload)}\n`);
  process.exitCode = code;
}

if (process.argv.length !== 4) {
  emit({ status: "error", error: "usage: replay-frontier PLAYER_PATH CAMPAIGN_PATH" }, 2);
} else {
  try {
    const campaign = validateCampaign(JSON.parse(await readFile(process.argv[3], "utf8")));
    const host = fileURLToPath(new URL("./player-host.mjs", import.meta.url));
    const child = spawn(process.execPath, [host, process.argv[2]], {
      cwd: process.cwd(),
      stdio: ["pipe", "pipe", "pipe"],
    });
    let stdout = "";
    let stderr = "";
    child.stdout.setEncoding("utf8");
    child.stderr.setEncoding("utf8");
    child.stdout.on("data", (chunk) => {
      stdout += chunk;
    });
    child.stderr.on("data", (chunk) => {
      stderr += chunk;
    });
    child.stdin.end(JSON.stringify(campaign));
    const code = await new Promise((resolve) => child.once("close", resolve));
    if (code !== 0) throw new Error(`player exited ${code}: ${stderr.trim()}`);
    const plan = JSON.parse(stdout);
    const result = replayPlan(campaign, plan);
    emit(result, result.end_reason === "frontier_fruited" ? 0 : 1);
  } catch (error) {
    emit({ status: "error", error: error.message }, 1);
  }
}
