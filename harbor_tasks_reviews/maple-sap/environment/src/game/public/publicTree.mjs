export function publicTree(tree) {
  return {
    id: tree.id,
    x: tree.x,
    y: tree.y,
    tapped: tree.tapped,
    bucket_units: tree.bucketUnits,
    known_grade: tree.knownGrade,
    sample_counts: { ...tree.sampleCounts },
    last_sample: tree.lastSample,
    collected_units: tree.collectedUnits,
  };
}
