import fs from "node:fs";
import path from "node:path";

export function safeCopy(value) {
  return JSON.parse(JSON.stringify(value ?? null));
}

export class JSONLLogger {
  constructor(runtimeDir, accessPath, eventPath, tracePath) {
    this.runtimeDir = runtimeDir;
    this.accessPath = accessPath;
    this.eventPath = eventPath;
    this.tracePath = tracePath;
    fs.mkdirSync(runtimeDir, { recursive: true });
    for (const filePath of [accessPath, eventPath, tracePath]) fs.mkdirSync(path.dirname(filePath), { recursive: true });
  }

  write(filePath, payload) {
    const row = { ts_unix: Date.now() / 1000, ...safeCopy(payload) };
    fs.appendFileSync(filePath, `${JSON.stringify(row)}\n`, "utf8");
  }

  access(payload) {
    this.write(this.accessPath, payload);
  }

  event(event, payload = {}) {
    this.write(this.eventPath, { event, ...safeCopy(payload) });
  }

  trace(category, payload = {}) {
    this.write(this.tracePath, { category, ...safeCopy(payload) });
  }
}
