function splitmix64(seed) {
  let state = BigInt.asUintN(64, BigInt(seed));
  return () => {
    state = BigInt.asUintN(64, state + 0x9e3779b97f4a7c15n);
    let z = state;
    z = BigInt.asUintN(64, (z ^ (z >> 30n)) * 0xbf58476d1ce4e5b9n);
    z = BigInt.asUintN(64, (z ^ (z >> 27n)) * 0x94d049bb133111ebn);
    z ^= z >> 31n;
    return Number(z & 0xffffffffn) / 0x100000000;
  };
}

export function createRng(seed) {
  const nextFloat = splitmix64(Number(seed) || 1);
  return {
    float(min = 0, max = 1) {
      return min + (max - min) * nextFloat();
    },
    int(min, max) {
      return Math.floor(this.float(min, max + 1));
    },
    pick(items) {
      return items[this.int(0, items.length - 1)];
    },
    chance(probability) {
      return nextFloat() < probability;
    },
    shuffle(items) {
      const copy = items.slice();
      for (let index = copy.length - 1; index > 0; index -= 1) {
        const swapIndex = this.int(0, index);
        [copy[index], copy[swapIndex]] = [copy[swapIndex], copy[index]];
      }
      return copy;
    },
  };
}
