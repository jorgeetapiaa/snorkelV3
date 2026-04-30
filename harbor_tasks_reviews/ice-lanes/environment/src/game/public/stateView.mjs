import { key, parseKey } from "../util/keys.mjs";

function publicWorker(worker) {
  return {
    id: worker.id,
    x: worker.x,
    y: worker.y,
    boarded_float_id: worker.boarded_float_id,
    carrying: worker.carrying,
    busy: worker.busy ? { action: worker.busy.action, remaining: worker.busy.remaining } : null
  };
}

function publicFloat(float) {
  return { ...float };
}

function knownCells(game) {
  return [...game.knownCells.entries()].map(([cellKey, type]) => ({ ...parseKey(cellKey), type })).sort((a, b) => a.y - b.y || a.x - b.x);
}

function looseBlocks(game) {
  return [...game.looseBlocks.entries()].map(([cellKey, count]) => ({ ...parseKey(cellKey), count })).sort((a, b) => a.y - b.y || a.x - b.x);
}

function minedCells(game) {
  return [...game.minedCells].map((cellKey) => parseKey(cellKey)).sort((a, b) => a.y - b.y || a.x - b.x);
}

function depletedCells(game) {
  return [...game.map.reserves.entries()]
    .filter(([cellKey, reserve]) => reserve <= 0 && game.knownCells.has(cellKey))
    .map(([cellKey]) => parseKey(cellKey))
    .sort((a, b) => a.y - b.y || a.x - b.x);
}

function mineOutputs(game) {
  return [...game.mineOutput.entries()]
    .filter(([cellKey]) => game.knownCells.has(cellKey))
    .map(([cellKey, count]) => ({ ...parseKey(cellKey), count }))
    .sort((a, b) => a.y - b.y || a.x - b.x);
}

export function publicState(game) {
  return {
    level: game.level,
    status: game.status,
    end_reason: game.end_reason,
    turn: game.turn,
    turn_limit: game.levelSpec.turn_limit,
    score: game.score,
    rules: {
      width: game.map.width,
      height: game.map.height,
      hub_radius: game.map.hub_radius,
      vision_radius: game.rules.vision_radius,
      float_capacity: game.rules.float_capacity,
      max_speed: game.rules.max_speed
    },
    hub: { ...game.map.hub },
    workers: game.workers.map(publicWorker),
    floats: game.floats.map(publicFloat),
    known_cells: knownCells(game),
    mined_cells: minedCells(game),
    depleted_cells: depletedCells(game),
    mine_outputs: mineOutputs(game),
    loose_blocks: looseBlocks(game),
    ledger: { ...game.ledger },
    last_action: game.last_action
  };
}
