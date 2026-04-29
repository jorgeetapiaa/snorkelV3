export function tagsForOrchid(item) {
  const tags = new Set(item.tags);
  tags.add(item.family);
  tags.add(item.profile);
  if (item.prestige >= 4) tags.add("showy");
  if (item.rough_hardiness >= 4) tags.add("durable");
  if (item.size === 1) tags.add("compact");
  return [...tags];
}

export function countMatchingTags(a, b) {
  const right = new Set(b);
  let matches = 0;
  for (const tag of a) {
    if (right.has(tag)) matches += 1;
  }
  return matches;
}
