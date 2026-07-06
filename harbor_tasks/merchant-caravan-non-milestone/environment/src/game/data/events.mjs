// Journey hazards. Between any two towns the caravan draws exactly one hazard for
// that journey, keyed deterministically to the run seed and the journey index.
// A clear journey passes without incident. A raid means bandits steal a fraction
// of the cargo on board; hired guards reduce that fraction. A toll means a levy
// proportional to the cargo weight carried is paid in gold. Each hazard also
// carries a magnitude that scales its severity. The per-level chances and the
// base severities live in the level configuration.
export const EVENTS = {
  clear: { name: "clear" },
  raid: { name: "raid" },
  toll: { name: "toll" },
};

export const EVENT_IDS = ["clear", "raid", "toll"];

// Each hired guard cancels this fraction of a raid's stolen cargo, up to the cap.
export const GUARD_MITIGATION_PER = 0.2;
export const GUARD_MITIGATION_CAP = 0.8;

export function guardMitigation(guards) {
  return Math.min(GUARD_MITIGATION_CAP, Number(guards) * GUARD_MITIGATION_PER);
}
