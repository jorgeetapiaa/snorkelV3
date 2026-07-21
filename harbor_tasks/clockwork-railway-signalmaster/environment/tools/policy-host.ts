#!/usr/bin/env node
import { pathToFileURL } from "node:url";
import type { Dispatch, Observation } from "../railway/engine.ts";

interface PolicyModule {
  dispatchTick(observation: Observation): Dispatch | Promise<Dispatch>;
}

interface ObservationMessage {
  kind: "observation";
  observation: Observation;
}

if (process.argv.length !== 3) {
  process.stderr.write("usage: policy-host POLICY_PATH\n");
  process.exit(2);
}

try {
  const policyUrl = `${pathToFileURL(process.argv[2]).href}?host=${Date.now()}`;
  const policy = (await import(policyUrl)) as Partial<PolicyModule>;
  if (typeof policy.dispatchTick !== "function") {
    throw new Error("policy must export dispatchTick");
  }
  if (typeof process.send !== "function") {
    throw new Error("policy host requires an IPC channel");
  }
  process.send({ kind: "ready" });
  process.on("message", async (rawMessage: unknown) => {
    const message = rawMessage as Partial<ObservationMessage>;
    if (message.kind !== "observation" || !message.observation) return;
    try {
      const action = await policy.dispatchTick!(message.observation);
      process.send!({ kind: "action", action });
    } catch (error) {
      process.send!({
        kind: "error",
        error: error instanceof Error ? error.message : String(error),
      });
    }
  });
} catch (error) {
  const message = error instanceof Error ? error.message : String(error);
  if (typeof process.send === "function") {
    process.send({ kind: "error", error: message });
  } else {
    process.stderr.write(`${message}\n`);
  }
  process.exitCode = 1;
}
