const LEVELS = {
  1: {
    level: 1,
    width: 11,
    height: 11,
    turnLimit: 72,
    workerCount: 2,
    treeCount: 30,
    groveCount: 3,
    capacity: 10,
    bucketCapacity: 10,
    sampleAccuracy: 0.74,
  },
  2: {
    level: 2,
    width: 15,
    height: 15,
    turnLimit: 125,
    workerCount: 4,
    treeCount: 70,
    groveCount: 5,
    capacity: 10,
    bucketCapacity: 10,
    sampleAccuracy: 0.68,
  },
  3: {
    level: 3,
    width: 21,
    height: 21,
    turnLimit: 190,
    workerCount: 8,
    treeCount: 150,
    groveCount: 8,
    capacity: 10,
    bucketCapacity: 10,
    sampleAccuracy: 0.63,
  },
};

export function levelConfig(level) {
  return LEVELS[Number(level)] || LEVELS[1];
}
