import { ACTIONS, MAX_ACTIONS_PER_WORKER } from "../constants.mjs";
import { DIRS } from "../../util/grid.mjs";

function parseString(value) {
  const tokens = String(value || "").trim().split(/\s+/).filter(Boolean);
  const actions = [];
  for (let i = 0; i < tokens.length && actions.length < MAX_ACTIONS_PER_WORKER; ) {
    const verb = tokens[i]?.toUpperCase();
    if (verb === "WAIT") {
      actions.push({ verb: "WAIT", dir: null });
      i += 1;
      continue;
    }
    const dir = tokens[i + 1]?.toUpperCase();
    if (ACTIONS.includes(verb) && DIRS[dir]) {
      actions.push({ verb, dir });
      i += 2;
    } else {
      actions.push({ verb: "WAIT", dir: null, error: `ignored invalid token near ${tokens[i] || ""}` });
      i += 1;
    }
  }
  if (!actions.length) actions.push({ verb: "WAIT", dir: null });
  return actions;
}

export function parseWorkerActions(raw) {
  if (Array.isArray(raw)) return parseString(raw.join(" "));
  return parseString(raw);
}

export function normalizeTurnActions(body, workers) {
  const source = body?.actions || body?.commands || {};
  const result = new Map();
  for (const worker of workers) {
    result.set(worker.id, parseWorkerActions(source[worker.id]));
  }
  return result;
}
