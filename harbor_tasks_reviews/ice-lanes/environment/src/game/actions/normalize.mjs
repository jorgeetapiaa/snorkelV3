const VALID = new Set(["WAIT", "MOVE", "BOARD", "UNBOARD", "DROPOFF", "PICKUP", "LOAD", "UNLOAD", "ROW", "MINE"]);
const DIRS = new Set(["N", "E", "S", "W"]);

function normalizeOne(row) {
  if (!row || typeof row !== "object") return null;
  const worker_id = String(row.worker_id || row.worker || "").trim();
  const action = String(row.action || "WAIT").trim().toUpperCase();
  const dir = row.dir === undefined ? null : String(row.dir).trim().toUpperCase();
  if (!worker_id || !VALID.has(action)) return null;
  if (action !== "WAIT" && !DIRS.has(dir)) return null;
  return { worker_id, action, dir };
}

export function normalizeActions(body, workers) {
  let rows = [];
  if (Array.isArray(body)) rows = body;
  else if (Array.isArray(body?.actions)) rows = body.actions;
  else if (body?.worker_id || body?.worker) rows = [body];
  const byWorker = new Map();
  for (const row of rows) {
    const action = normalizeOne(row);
    if (action && !byWorker.has(action.worker_id)) byWorker.set(action.worker_id, action);
  }
  return workers.map((worker) => byWorker.get(worker.id) || { worker_id: worker.id, action: "WAIT", dir: null });
}
