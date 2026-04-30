export function normalizeActionPayload(payload) {
  const list = Array.isArray(payload?.actions) ? payload.actions : [];
  const actions = new Map();
  for (const entry of list) {
    if (typeof entry?.boat_id !== "string") continue;
    const type = typeof entry.type === "string" ? entry.type : "wait";
    actions.set(entry.boat_id, {
      boat_id: entry.boat_id,
      type,
      to: typeof entry.to === "string" ? entry.to : null,
      cargo_id: typeof entry.cargo_id === "string" ? entry.cargo_id : null,
    });
  }
  return actions;
}
