import { HUNT_PRIORITY, HUNT_VECTORS } from "../levels.mjs";

function inBounds(state, row, col) {
  return row >= 0 && col >= 0 && row < state.height && col < state.width;
}

function huntCandidates(row, col) {
  return HUNT_PRIORITY.map((dir) => {
    const [dr, dc] = HUNT_VECTORS[dir];
    return { row: row + dr, col: col + dc, dir };
  });
}

function nextFreshShot(state) {
  while (state.shotCursor < state.baseSequence.length) {
    const candidate = state.baseSequence[state.shotCursor];
    state.shotCursor += 1;
    const key = `${candidate[0]},${candidate[1]}`;
    if (!state.alreadyShot.has(key)) {
      return candidate;
    }
  }
  return null;
}

function nextHuntShot(state) {
  while (state.huntQueue.length > 0) {
    const candidate = state.huntQueue.shift();
    const key = `${candidate.row},${candidate.col}`;
    if (!inBounds(state, candidate.row, candidate.col)) continue;
    if (state.alreadyShot.has(key)) continue;
    return [candidate.row, candidate.col];
  }
  return null;
}

export function pushHuntFollowups(state, hitRow, hitCol) {
  const followups = huntCandidates(hitRow, hitCol);
  let added = 0;
  for (const f of followups) {
    if (added >= state.hunt_followup_count) break;
    if (!inBounds(state, f.row, f.col)) continue;
    const key = `${f.row},${f.col}`;
    if (state.alreadyShot.has(key)) continue;
    state.huntQueue.push(f);
    added += 1;
  }
}

export function nextShot(state) {
  const huntShot = nextHuntShot(state);
  if (huntShot) return { coord: huntShot, source: "hunt" };
  const baseShot = nextFreshShot(state);
  if (baseShot) return { coord: baseShot, source: "base" };
  return null;
}
