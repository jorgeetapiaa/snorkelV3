import { Random } from "../../util/rng.mjs";

function gaussianWeight(distSq, sigma) {
  return Math.exp(-distSq / (2 * sigma * sigma));
}

export function buildHeatmap(rng, cfg) {
  const { width, height, heatmap_peak_count, heatmap_peak_sigma, heatmap_noise_floor } = cfg;
  const peaks = [];
  for (let i = 0; i < heatmap_peak_count; i += 1) {
    peaks.push({
      row: rng.int(1, height - 2),
      col: rng.int(1, width - 2),
      strength: 0.7 + rng.next() * 0.6,
    });
  }
  const heatmap = [];
  for (let r = 0; r < height; r += 1) {
    const row = [];
    for (let c = 0; c < width; c += 1) {
      let value = heatmap_noise_floor + rng.next() * heatmap_noise_floor * 0.5;
      for (const peak of peaks) {
        const distSq = (r - peak.row) ** 2 + (c - peak.col) ** 2;
        value += peak.strength * gaussianWeight(distSq, heatmap_peak_sigma);
      }
      row.push(Number(value.toFixed(6)));
    }
    heatmap.push(row);
  }
  return { heatmap, peaks };
}

export function buildBaseSequence(rng, heatmap, horizonShots, width, height) {
  const cells = [];
  for (let r = 0; r < height; r += 1) {
    for (let c = 0; c < width; c += 1) {
      const tieBreak = rng.next();
      cells.push({ row: r, col: c, weight: heatmap[r][c], tieBreak });
    }
  }
  cells.sort((a, b) => {
    if (b.weight !== a.weight) return b.weight - a.weight;
    return b.tieBreak - a.tieBreak;
  });
  return cells.slice(0, Math.min(horizonShots, cells.length)).map((cell) => [cell.row, cell.col]);
}

export { Random };
