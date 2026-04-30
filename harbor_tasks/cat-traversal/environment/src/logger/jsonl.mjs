import fs from "node:fs";
import path from "node:path";

export function ensureParent(targetPath) {
  fs.mkdirSync(path.dirname(targetPath), { recursive: true });
}

export function appendJsonLine(targetPath, value) {
  ensureParent(targetPath);
  fs.appendFileSync(targetPath, `${JSON.stringify(value)}\n`, "utf8");
}
