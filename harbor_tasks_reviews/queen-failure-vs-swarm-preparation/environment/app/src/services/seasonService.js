function inferSeason(date = new Date(), floralZone = 'mixed-crop') {
  const month = new Date(date).getUTCMonth() + 1;

  if (floralZone === 'mustard-belt' && [1, 2, 11, 12].includes(month)) {
    return 'major-nectar-flow';
  }

  if (floralZone === 'orchard-belt' && [3, 4].includes(month)) {
    return 'pollination-contract-window';
  }

  if ([6, 7, 8].includes(month)) return 'monsoon-dearth-risk';
  if ([9, 10].includes(month)) return 'post-monsoon-build-up';
  return 'maintenance-season';
}

module.exports = { inferSeason };
