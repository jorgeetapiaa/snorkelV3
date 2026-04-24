import fs from "node:fs";
import path from "node:path";
import { clone } from "../util/clone.mjs";

function ensureParent(filePath) {
  fs.mkdirSync(path.dirname(filePath), { recursive: true });
}

function appendJSONL(filePath, payload) {
  ensureParent(filePath);
  fs.appendFileSync(filePath, `${JSON.stringify(payload)}\n`, "utf8");
}

export function safeCopy(value) {
  return clone(value);
}

export class JSONLLogger {
  constructor(runtimeDir, accessPath, eventPath, tracePath) {
    this.runtimeDir = runtimeDir;
    this.accessPath = accessPath;
    this.eventPath = eventPath;
    this.tracePath = tracePath;
    fs.mkdirSync(runtimeDir, { recursive: true });
  }

  access(payload) {
    appendJSONL(this.accessPath, { ts_unix: Date.now() / 1000, ...safeCopy(payload) });
  }

  event(type, payload) {
    appendJSONL(this.eventPath, {
      ts_unix: Date.now() / 1000,
      type,
      ...safeCopy(payload),
    });
  }

  trace(category, payload) {
    appendJSONL(this.tracePath, {
      ts_unix: Date.now() / 1000,
      category,
      ...safeCopy(payload),
    });
  }
}
