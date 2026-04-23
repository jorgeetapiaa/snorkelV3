export function tapTree(state, tree) {
  if (!tree) return { ok: false, detail: "no adjacent tree" };
  if (!tree.tapped) {
    tree.tapped = true;
    state.summary.tapped += 1;
  }
  return { ok: true, detail: "tapped", tree_id: tree.id };
}
