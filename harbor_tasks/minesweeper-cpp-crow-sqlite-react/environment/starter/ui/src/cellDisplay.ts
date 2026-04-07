/**
 * Maps API board integers to the exact character(s) shown inside each cell button.
 * Milestone 3 browser checks read button innerText; hidden must be "." and counts
 * must be the digits "0" through "8" (do not leave zero-count cells blank).
 */
export function cellTextFromApiValue(value: number): string {
  if (value === -1) {
    return ".";
  }
  if (value === -2) {
    return "F";
  }
  return String(value);
}
