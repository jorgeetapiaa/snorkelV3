import { mulberry32, shuffle } from "../util/rng.mjs";

export const DEPARTMENTS = ["resus", "majors", "minors", "peds"];
export const CLINICIAN_PROFILES = ["physician", "specialist", "nurse"];
export const ASSIGNMENT_MODES = [
  "treat_first",
  "diagnose_first",
  "critical_first",
  "stabilize_first",
  "balanced",
  "rotation_first",
];

// treatment_load: clinician-time the case consumes at a treatment room.
// imaging_load: how heavily the case leans on the imaging and lab backlog.
// monitoring_load: ongoing monitoring intensity; a case needs a trauma bay when
//   this exceeds 1, which also drives how fast the patient deteriorates.
// severity: clinical weight used when ordering the queue.
const CONDITION_TEMPLATES = [
  { name: "cardiac_arrest", department: "resus", treatment_load: 2, imaging_load: 2, monitoring_load: 1, severity: 3 },
  { name: "stroke", department: "resus", treatment_load: 1, imaging_load: 2, monitoring_load: 1, severity: 2 },
  { name: "sepsis", department: "resus", treatment_load: 2, imaging_load: 1, monitoring_load: 1, severity: 2 },
  { name: "trauma_alert", department: "majors", treatment_load: 2, imaging_load: 2, monitoring_load: 2, severity: 3 },
  { name: "chest_pain", department: "majors", treatment_load: 1, imaging_load: 1, monitoring_load: 1, severity: 2 },
  { name: "gi_bleed", department: "majors", treatment_load: 1, imaging_load: 2, monitoring_load: 2, severity: 1 },
  { name: "laceration", department: "minors", treatment_load: 2, imaging_load: 2, monitoring_load: 1, severity: 2 },
  { name: "sprain", department: "minors", treatment_load: 1, imaging_load: 1, monitoring_load: 1, severity: 2 },
  { name: "migraine", department: "minors", treatment_load: 2, imaging_load: 3, monitoring_load: 1, severity: 1 },
  { name: "febrile_seizure", department: "peds", treatment_load: 2, imaging_load: 2, monitoring_load: 2, severity: 3 },
  { name: "child_fracture", department: "peds", treatment_load: 2, imaging_load: 2, monitoring_load: 1, severity: 2 },
  { name: "neonatal_distress", department: "peds", treatment_load: 3, imaging_load: 2, monitoring_load: 2, severity: 3 },
];

function departmentColumn(department) {
  return department === "resus" ? 1 : department === "majors" ? 4 : department === "minors" ? 7 : 10;
}

export function buildHospital(base, seed) {
  const conditions = shuffle(CONDITION_TEMPLATES, seed + 41)
    .slice(0, base.condition_count)
    .map((item, index) => ({
      id: `C${String(index + 1).padStart(3, "0")}`,
      tag: item.name.toUpperCase(),
      department: item.department,
      treatment_load: item.treatment_load,
      imaging_load: item.imaging_load,
      monitoring_load: item.monitoring_load,
      severity: item.severity,
      needs_trauma: item.monitoring_load > 1,
    }));
  const treatmentRooms = DEPARTMENTS.flatMap((department) =>
    Array.from({ length: base.treatment_rooms_per_department }, (_, index) => ({
      id: `R-${department}-${index + 1}`,
      department,
      throughput: base.treatment_throughput,
      x: departmentColumn(department),
      y: index + 1,
    })),
  );
  const imagingBays = DEPARTMENTS.flatMap((department) =>
    Array.from({ length: base.imaging_bays_per_department }, (_, index) => ({
      id: `I-${department}-${index + 1}`,
      department,
      throughput: base.imaging_throughput,
      x: departmentColumn(department) + 1,
      y: index + 2,
    })),
  );
  const traumaBays = Array.from({ length: base.trauma_bay_count }, (_, index) => ({
    id: `T${index + 1}`,
    department: DEPARTMENTS[index % DEPARTMENTS.length],
    capacity: base.trauma_capacity,
    care_rate: base.trauma_care_rate,
    x: 13 + index,
    y: 2,
  }));
  const clinicians = Array.from({ length: base.clinician_count }, (_, index) => {
    const profile = CLINICIAN_PROFILES[index % CLINICIAN_PROFILES.length];
    const room = treatmentRooms[index % treatmentRooms.length];
    return {
      id: `D${index + 1}`,
      profile,
      department: room.department,
      x: room.x,
      y: room.y,
      pace: profile === "physician" ? 2 : profile === "specialist" ? 1 : 1,
      skill: profile === "nurse" ? 3 : profile === "specialist" ? 2 : 1,
    };
  });
  const triageDesk = { id: "TRIAGE", x: 15, y: 0, triage_lanes: base.triage_lanes };
  return {
    conditions,
    treatment_rooms: treatmentRooms,
    imaging_bays: imagingBays,
    trauma_bays: traumaBays,
    clinicians,
    triage_desk: triageDesk,
  };
}

function weightedCondition(rng, conditions, surgeIndex) {
  const roll = rng();
  const departmentBias = surgeIndex % DEPARTMENTS.length;
  const department = DEPARTMENTS[departmentBias];
  const pool = roll < 0.55 ? conditions.filter((item) => item.department === department) : conditions;
  return pool[Math.floor(rng() * pool.length) % pool.length];
}

export function buildPatientSurges(base, conditions, seed) {
  const rng = mulberry32(seed + 2203);
  return Array.from({ length: base.patient_surges }, (_, surgeIndex) => {
    const count = base.patients_per_surge + (rng() < 0.4 ? 1 : 0) + (surgeIndex % 5 === 0 ? 1 : 0);
    const patients = Array.from({ length: count }, (_, patientIndex) => {
      const condition = weightedCondition(rng, conditions, surgeIndex);
      const caseLoad = 1 + (rng() < 0.2 ? 1 : 0) + (condition.severity > 2 && rng() < 0.15 ? 1 : 0);
      const critical = rng() < base.critical_rate;
      return {
        id: `S${surgeIndex + 1}-P${patientIndex + 1}`,
        condition_id: condition.id,
        tag: condition.tag,
        department: condition.department,
        case_load: caseLoad,
        critical,
        stability_deadline: critical ? 1 : 2 + Math.floor(rng() * 2),
        arrival: critical && rng() < 0.5 ? "ambulance" : "walk_in",
      };
    });
    return { surge: surgeIndex + 1, patients };
  });
}

export function bayDistance(a, b) {
  return Math.abs(Number(a.x) - Number(b.x)) + Math.abs(Number(a.y) - Number(b.y));
}

export function publicConditionSummary(conditions) {
  const byDepartment = Object.fromEntries(DEPARTMENTS.map((department) => [department, 0]));
  for (const item of conditions) byDepartment[item.department] += 1;
  return byDepartment;
}
