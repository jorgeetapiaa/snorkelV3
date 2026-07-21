#!/usr/bin/env node
import { spawn, type ChildProcess } from "node:child_process";
import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import {
  applyDispatch,
  campaignResult,
  createState,
  observationFor,
  type Dispatch,
} from "../railway/engine.ts";

interface HostMessage {
  kind: "ready" | "action" | "error";
  action?: Dispatch;
  error?: string;
}

function finish(payload: object, code = 0): void {
  process.stdout.write(`${JSON.stringify(payload)}\n`);
  process.exitCode = code;
}

function nextMessage(child: ChildProcess): Promise<HostMessage> {
  return new Promise((resolve, reject) => {
    function cleanup(): void {
      child.off("message", onMessage);
      child.off("error", onError);
      child.off("exit", onExit);
    }
    function onMessage(message: unknown): void {
      cleanup();
      resolve(message as HostMessage);
    }
    function onError(error: Error): void {
      cleanup();
      reject(error);
    }
    function onExit(code: number | null): void {
      cleanup();
      reject(new Error(`policy process exited ${code}`));
    }
    child.once("message", onMessage);
    child.once("error", onError);
    child.once("exit", onExit);
  });
}

if (process.argv.length !== 4) {
  finish(
    { status: "error", error: "usage: replay-railway POLICY_PATH CAMPAIGN_PATH" },
    2,
  );
} else {
  let child: ChildProcess | null = null;
  try {
    const campaign = JSON.parse(await readFile(process.argv[3], "utf8"));
    const state = createState(campaign);
    const host = fileURLToPath(new URL("./policy-host.ts", import.meta.url));
    child = spawn(
      process.execPath,
      ["--experimental-strip-types", host, process.argv[2]],
      {
        cwd: process.cwd(),
        stdio: ["ignore", "ignore", "pipe", "ipc"],
      },
    );
    const readyPromise = nextMessage(child);
    let childError = "";
    child.stderr!.setEncoding("utf8");
    child.stderr!.on("data", (chunk: string) => {
      childError += chunk;
    });
    const ready = await readyPromise;
    if (ready.kind !== "ready") {
      throw new Error(
        ready.error ?? `policy failed to initialize: ${childError.trim()}`,
      );
    }
    let decisions = 0;

    while (state.tick < state.campaign.max_ticks) {
      const current = campaignResult(state);
      if (current.status === "complete") {
        finish({ ...current, decisions });
        break;
      }
      const responsePromise = nextMessage(child);
      child.send!({
        kind: "observation",
        observation: observationFor(state),
      });
      const response = await responsePromise;
      if (response.kind !== "action" || !response.action) {
        throw new Error(
          response.error ??
            `policy stopped before returning a dispatch: ${childError.trim()}`,
        );
      }
      decisions += 1;
      applyDispatch(state, response.action);
    }

    if (process.exitCode === undefined) {
      const result = campaignResult(state);
      finish(
        result.status === "complete"
          ? { ...result, decisions }
          : {
              ...result,
              status: "failed",
              end_reason: "timetable_expired",
              decisions,
            },
      );
    }
  } catch (error) {
    finish(
      {
        status: "error",
        error: error instanceof Error ? error.message : String(error),
      },
      1,
    );
  } finally {
    if (child) {
      if (child.connected) child.disconnect();
      child.kill("SIGTERM");
    }
  }
}
