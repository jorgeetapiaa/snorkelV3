export function buildPopularityWeights(count) {
  return Array.from({ length: count }, (_, index) => {
    const rank = index + 1;
    return {
      rank,
      weight: 1 / (rank ** 0.88),
    };
  });
}
