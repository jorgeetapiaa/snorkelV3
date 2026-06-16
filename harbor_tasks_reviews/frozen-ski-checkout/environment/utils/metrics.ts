const counters = new Map<string, number>();
const histograms = new Map<string, number[]>();

export function incrementCounter(name: string, amount = 1): void {
  counters.set(name, (counters.get(name) ?? 0) + amount);
}

export function recordHistogram(name: string, value: number): void {
  const values = histograms.get(name) ?? [];
  values.push(value);
  histograms.set(name, values);
}

export function getCounter(name: string): number {
  return counters.get(name) ?? 0;
}

export function getHistogramAvg(name: string): number {
  const values = histograms.get(name) ?? [];
  return values.length === 0 ? 0 : values.reduce((a, b) => a + b, 0) / values.length;
}
