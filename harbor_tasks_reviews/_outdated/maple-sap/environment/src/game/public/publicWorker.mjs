import { round1 } from "../../util/math.mjs";

export function publicWorker(worker) {
  return {
    id: worker.id,
    x: worker.x,
    y: worker.y,
    load_units: worker.loadUnits,
    load_avg_value: worker.loadUnits > 0 ? round1(worker.loadValue / worker.loadUnits) : 0,
    sold_units: worker.soldUnits,
  };
}
