export function makeTree(id, x, y, grade) {
  return {
    id: `t${id}`,
    x,
    y,
    grade,
    tapped: false,
    bucketUnits: 0,
    knownGrade: null,
    sampleCounts: { LOW: 0, MEDIUM: 0, HIGH: 0 },
    lastSample: null,
    collectedUnits: 0,
  };
}
