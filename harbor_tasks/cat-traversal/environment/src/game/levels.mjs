export function levelConfig(level) {
  const configs = {
    1: {
      level: 1,
      width: 10,
      height: 10,
      horizon: 15,
      buildingHighCount: 4,
      buildingLowCount: 5,
      powerplantCount: 1,
      mudCount: 2,
      spikeCount: 1,
      boulderCount: 2,
      budget: 220,
    },
    2: {
      level: 2,
      width: 14,
      height: 14,
      horizon: 15,
      buildingHighCount: 7,
      buildingLowCount: 9,
      powerplantCount: 2,
      mudCount: 4,
      spikeCount: 2,
      boulderCount: 4,
      budget: 380,
    },
    3: {
      level: 3,
      width: 18,
      height: 18,
      horizon: 15,
      buildingHighCount: 12,
      buildingLowCount: 16,
      powerplantCount: 3,
      mudCount: 6,
      spikeCount: 4,
      boulderCount: 6,
      budget: 600,
    },
  };
  return configs[level] ?? configs[1];
}
