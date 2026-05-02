export function profileDistance(left, right) {
  let total = 0;
  for (let index = 0; index < left.length; index += 1) {
    const diff = left[index] - right[index];
    total += diff * diff;
  }
  return Math.sqrt(total);
}
