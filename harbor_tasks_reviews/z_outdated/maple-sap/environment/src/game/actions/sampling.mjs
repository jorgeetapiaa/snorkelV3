import { GRADES } from "../constants.mjs";

export function sampleTree(state, tree) {
  if (!tree) return { ok: false, detail: "no adjacent tree" };
  let hint = tree.grade;
  if (state.rng.float() > state.config.sampleAccuracy) {
    const alternatives = GRADES.filter((grade) => grade !== tree.grade);
    hint = state.rng.choice(alternatives);
  }
  tree.sampleCounts[hint] += 1;
  tree.lastSample = hint;
  state.summary.samples += 1;
  return { ok: true, detail: `sampled ${hint}`, hint, tree_id: tree.id };
}
