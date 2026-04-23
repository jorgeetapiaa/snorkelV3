import fs from "node:fs";
import path from "node:path";

export function safeCopy(value) {
  return JSON.parse(JSON.stringify(value ?? null));
}

export class JSONLLogger {
  constructor(runtimeDir, accessPath, eventPath, tracePath) {
    this.paths = { access: accessPath, event: eventPath, trace: tracePath };
    fs.mkdirSync(runtimeDir, { recursive: true });
    for (const filePath of Object.values(this.paths)) {
      fs.mkdirSync(path.dirname(filePath), { recursive: true });
      fs.appendFileSync(filePath, "", "utf8");
    }
  }

  write(kind, payload) {
    const filePath = this.paths[kind];
    if (!filePath) return;
    fs.appendFileSync(filePath, `${JSON.stringify({ ts_unix: Date.now() / 1000, ...payload })}\n`, "utf8");
  }

  access(payload) {
    this.write("access", payload);
  }

  event(event, fields = {}) {
    this.write("event", { event, fields: safeCopy(fields) });
  }

  trace(category, fields = {}) {
    this.write("trace", { category, fields: safeCopy(fields) });
  }
}
