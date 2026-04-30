const SPECS = {
  1: {
    width: 26,
    height: 26,
    hub_radius: 1,
    turn_limit: 260,
    worker_count: 3,
    glacier_count: 4,
    glacier_radius_min: 7,
    glacier_radius_max: 10,
    glacier_blob_radius: 4,
    rock_count: 10,
    interior_reserve_bonus: 10
  },
  2: {
    width: 46,
    height: 46,
    hub_radius: 2,
    turn_limit: 1050,
    worker_count: 10,
    glacier_count: 12,
    glacier_radius_min: 10,
    glacier_radius_max: 15,
    glacier_blob_radius: 5,
    rock_count: 34,
    interior_reserve_bonus: 12
  },
  3: {
    width: 72,
    height: 72,
    hub_radius: 3,
    turn_limit: 3600,
    worker_count: 32,
    glacier_count: 28,
    glacier_radius_min: 15,
    glacier_radius_max: 24,
    glacier_blob_radius: 6,
    rock_count: 70,
    interior_reserve_bonus: 18
  }
};

export function levelSpec(level) {
  const spec = SPECS[level];
  if (!spec) throw new Error(`Unsupported level: ${level}`);
  return { level, ...spec };
}
