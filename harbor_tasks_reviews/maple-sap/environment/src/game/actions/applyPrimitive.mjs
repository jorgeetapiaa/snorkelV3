import { adjacentTree } from "./adjacency.mjs";
import { collectTree } from "./collecting.mjs";
import { walkWorker } from "./movement.mjs";
import { sampleTree } from "./sampling.mjs";
import { sellIfAtCamp } from "./selling.mjs";
import { tapTree } from "./tapping.mjs";

export function applyPrimitive(state, worker, action) {
  let result;
  if (action.verb === "WALK") {
    result = walkWorker(state, worker, action.dir);
  } else if (action.verb === "SAMPLE") {
    result = sampleTree(state, adjacentTree(state, worker, action.dir));
  } else if (action.verb === "TAP") {
    result = tapTree(state, adjacentTree(state, worker, action.dir));
  } else if (action.verb === "COLLECT") {
    result = collectTree(state, worker, adjacentTree(state, worker, action.dir));
  } else {
    result = { ok: true, detail: action.error || "waited" };
  }
  const sale = sellIfAtCamp(state, worker);
  return { worker_id: worker.id, action: action.verb, dir: action.dir, ...result, sale };
}
