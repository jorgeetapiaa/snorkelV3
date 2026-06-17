function daysAgo(days, baseDate = new Date()) {
  const date = new Date(baseDate);
  date.setDate(date.getDate() - days);
  return date;
}

function daysBetween(a, b = new Date()) {
  const first = new Date(a).getTime();
  const second = new Date(b).getTime();
  return Math.abs(second - first) / (1000 * 60 * 60 * 24);
}

function isWithinDays(date, days, baseDate = new Date()) {
  return new Date(date).getTime() >= daysAgo(days, baseDate).getTime();
}

module.exports = { daysAgo, daysBetween, isWithinDays };
