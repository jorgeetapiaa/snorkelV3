import { badRequest } from "../http/errors.mjs";

export function validateSeedPayload(payload) {
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
    throw badRequest("seed payload must be an object");
  }
  const seed = payload.seed;
  if (!Number.isInteger(seed) || seed < 0 || seed > 2147483647) {
    throw badRequest("seed must be an integer between 0 and 2147483647");
  }
  return seed;
}

// Validate a dispatch schedule against the level. The schedule must map every
// generator id to an integer hourly output array of horizon length. Each output
// must be within [0, capacity], must not exceed the previous hour's output by
// more than the generator's ramp_up (the hour before hour 0 is init_output), and
// for renewables must not exceed that hour's availability. Ramping down is
// unrestricted.
export function validatePlanPayload(payload, cfg) {
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
    throw badRequest("plan payload must be an object");
  }
  if (!payload.schedule || typeof payload.schedule !== "object" || Array.isArray(payload.schedule)) {
    throw badRequest("plan.schedule must be an object keyed by generator id");
  }

  const expected = new Map(cfg.generators.map((generator) => [generator.id, generator]));
  const provided = new Set(Object.keys(payload.schedule));
  const missing = [...expected.keys()].filter((id) => !provided.has(id));
  const extra = [...provided].filter((id) => !expected.has(id));
  if (missing.length || extra.length) {
    throw badRequest("plan.schedule must contain exactly the generator ids", { missing, extra });
  }

  const hours = cfg.horizon_hours;
  const schedule = {};
  for (const [id, generator] of expected.entries()) {
    const series = payload.schedule[id];
    if (!Array.isArray(series) || series.length !== hours) {
      throw badRequest(`plan.schedule.${id} must be an array of ${hours} hourly outputs`);
    }
    let previous = generator.init_output;
    const normalized = [];
    for (let h = 0; h < hours; h += 1) {
      const output = series[h];
      if (!Number.isInteger(output)) {
        throw badRequest(`plan.schedule.${id}[${h}] must be an integer megawatt output`);
      }
      if (output < 0 || output > generator.capacity) {
        throw badRequest(`plan.schedule.${id}[${h}] must be between 0 and ${generator.capacity}`);
      }
      if (output - previous > generator.ramp_up) {
        throw badRequest(
          `plan.schedule.${id}[${h}] ramps up more than ${generator.ramp_up} from the previous hour`,
        );
      }
      if (generator.kind === "renewable" && output > generator.availability[h]) {
        throw badRequest(
          `plan.schedule.${id}[${h}] exceeds available renewable output ${generator.availability[h]}`,
        );
      }
      normalized.push(output);
      previous = output;
    }
    schedule[id] = normalized;
  }
  return { schedule };
}
