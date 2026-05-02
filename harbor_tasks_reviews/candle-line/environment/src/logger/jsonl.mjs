import fs from "node:fs";
import path from "node:path";

export function createJsonlLogger(filePath) {
  fs.mkdirSync(path.dirname(filePath), { recursive: true });
  return {
    append(payload) {
      fs.appendFileSync(filePath, `${JSON.stringify(payload)}\n`, "utf8");
    },
  };
}
