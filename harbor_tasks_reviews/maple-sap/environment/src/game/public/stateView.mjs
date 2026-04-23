import { actionSchema } from "./actionSchema.mjs";
import { publicTree } from "./publicTree.mjs";
import { publicWorker } from "./publicWorker.mjs";

export function publicState(state) {
  return {
    game: "maple-sap",
    level: state.config.level,
    status: state.status,
    end_reason: state.endReason,
    turn: state.turn,
    turn_limit: state.config.turnLimit,
    width: state.config.width,
    height: state.config.height,
    score: state.score,
    camp: { ...state.camp },
    map_rows: [...state.rows],
    workers: state.workers.map(publicWorker),
    trees: state.trees.map(publicTree),
    rules: {
      tree_cells_block_walking: true,
      workers_may_share_cells: true,
      bucket_fill_per_turn: 1,
      worker_capacity: state.config.capacity,
      bucket_capacity: state.config.bucketCapacity,
      sap_value_by_grade: { LOW: 1, MEDIUM: 2, HIGH: 3 },
      samples_are_noisy: true,
      collection_reveals_true_grade: true,
      carried_sap_sells_automatically_at_camp: true,
    },
    action_schema: actionSchema(),
    score_summary: { ...state.summary },
    last_turn: state.lastTurn,
  };
}
