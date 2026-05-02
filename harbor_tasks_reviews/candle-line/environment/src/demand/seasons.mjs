export function seasonalFactor(target, week, horizon) {
  const distance = Math.abs(target.peakWeek - week);
  const wrapped = Math.min(distance, horizon - distance);
  return 1 + target.swing * Math.cos((wrapped / horizon) * Math.PI * 2);
}
