import { GRADE_VALUE } from "../constants.mjs";

export function collectTree(state, worker, tree) {
  if (!tree) return { ok: false, detail: "no adjacent tree" };
  if (!tree.tapped || tree.bucketUnits <= 0) return { ok: false, detail: "bucket empty" };
  const free = state.config.capacity - worker.loadUnits;
  if (free <= 0) return { ok: false, detail: "worker full" };
  const units = Math.min(free, tree.bucketUnits);
  tree.bucketUnits -= units;
  tree.knownGrade = tree.grade;
  tree.collectedUnits += units;
  worker.loadUnits += units;
  worker.loadValue += units * GRADE_VALUE[tree.grade];
  state.summary.collectedUnits += units;
  return { ok: true, detail: `collected ${units}`, units, tree_id: tree.id, grade: tree.grade };
}
