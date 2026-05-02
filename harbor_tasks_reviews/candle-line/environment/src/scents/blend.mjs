import { sum } from "../util/math.mjs";

export function weightedBlend(components) {
  const totalWeight = Math.max(1e-9, sum(components.map((component) => component.weight)));
  const dimensionCount = components[0]?.profile?.length || 0;
  const vector = Array.from({ length: dimensionCount }, () => 0);
  for (const component of components) {
    const share = component.weight / totalWeight;
    for (let index = 0; index < dimensionCount; index += 1) {
      vector[index] += component.profile[index] * share;
    }
  }
  return vector;
}
