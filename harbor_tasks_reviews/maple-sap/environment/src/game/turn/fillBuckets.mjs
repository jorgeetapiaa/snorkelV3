export function fillBuckets(state) {
  let filled = 0;
  for (const tree of state.trees) {
    if (!tree.tapped) continue;
    if (tree.bucketUnits >= state.config.bucketCapacity) continue;
    tree.bucketUnits += 1;
    filled += 1;
  }
  state.summary.bucketFills += filled;
  return filled;
}
