export function createIdFactory(prefix) {
  let counter = 0;
  return function nextId() {
    counter += 1;
    return `${prefix}${String(counter).padStart(4, "0")}`;
  };
}
