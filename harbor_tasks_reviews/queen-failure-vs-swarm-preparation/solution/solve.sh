#!/bin/bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

if [ -n "${APP_DIR:-}" ]; then
  APP_DIR="$APP_DIR"
elif [ -f "$ROOT_DIR/environment/app/package.json" ]; then
  APP_DIR="$ROOT_DIR/environment/app"
elif [ -f "/app/package.json" ]; then
  APP_DIR="/app"
elif [ -f "/app/environment/app/package.json" ]; then
  APP_DIR="/app/environment/app"
else
  APP_DIR="$ROOT_DIR/environment/app"
fi

TARGET="$APP_DIR/src/services/recommendationService.js"

if [ ! -f "$TARGET" ]; then
  echo "Could not find recommendationService.js at $TARGET" >&2
  exit 1
fi

cat > "$TARGET" <<'EOF'
const Hive = require('../models/Hive');
const Inspection = require('../models/Inspection');
const ForageEvent = require('../models/ForageEvent');
const InterventionLog = require('../models/InterventionLog');
const { daysAgo } = require('../utils/dateUtils');
const { clampScore, priorityFromScore } = require('../utils/scoreUtils');
const { inferSeason } = require('./seasonService');

function severityWeight(severity) {
  if (severity === 'high') return 16;
  if (severity === 'medium') return 9;
  return 4;
}

function hasRecentEvent(events, eventType) {
  return events.some((event) => event.eventType === eventType);
}

function importantDiseaseSigns(inspection) {
  return (inspection?.diseaseSigns || []).filter((sign) =>
    ['american-foulbrood-suspect', 'european-foulbrood-suspect', 'deformed-wing-virus'].includes(sign)
  );
}

function addReason(reasons, message) {
  if (!reasons.includes(message)) reasons.push(message);
}

function buildSuggestedInterventions(action, findings) {
  const suggestions = [];

  if (action === 'hold-from-pollination') {
    suggestions.push('Move hive out of pollination queue until field exposure risk clears.');
    suggestions.push('Inspect entrance activity and adult bee mortality within 24 hours.');
  }

  if (action === 'urgent-inspection') {
    suggestions.push('Inspect hive with priority and document brood, adult bee, and entrance conditions.');
    if (findings.diseaseConcern) suggestions.push('Isolate tools and avoid frame transfer until disease concern is resolved.');
  }

  if (action === 'mite-treatment-needed') {
    suggestions.push('Plan mite intervention using local compliance guidance and temperature-safe product timing.');
    suggestions.push('Retest mite count after treatment interval.');
  }

  if (action === 'queen-check-needed') {
    suggestions.push('Verify eggs or young larvae and decide whether to requeen, combine, or monitor.');
  }

  if (action === 'requeen-needed') {
    suggestions.push('Confirm absence of eggs or young larvae, then introduce a suitable queen or combine if colony strength is too low.');
    suggestions.push('Recheck brood continuity after the requeening interval.');
  }

  if (action === 'swarm-management-needed') {
    suggestions.push('Open brood nest space, add supers, or split according to the apiary swarm plan.');
    suggestions.push('Recheck swarm cells and congestion on the next inspection cycle.');
  }

  if (action === 'feed-and-monitor') {
    suggestions.push('Provide feed support and recheck stores in the next inspection cycle.');
  }

  if (action === 'routine-monitor') {
    suggestions.push('Keep hive on normal inspection cadence.');
  }

  return suggestions;
}

function chooseAction(findings, score) {
  if (findings.pesticidePollinationHold) return 'hold-from-pollination';
  if (findings.diseaseConcern || findings.collapsing) return 'urgent-inspection';
  if (findings.swarmPreparation) return 'swarm-management-needed';
  if (findings.requeenConcern) return 'requeen-needed';
  if (findings.queenConcern) return 'queen-check-needed';
  if (score >= 78) return 'urgent-inspection';
  if (findings.mitePressure) return 'mite-treatment-needed';
  if (findings.lowStores) return 'feed-and-monitor';
  return 'routine-monitor';
}

function inspectHistory(inspectionsForHive, latestInspection, broodThreshold) {
  const olderInspections = (inspectionsForHive || [])
    .filter((inspection) => String(inspection._id) !== String(latestInspection._id))
    .sort((a, b) => new Date(b.inspectedAt) - new Date(a.inspectedAt));
  const previousInspection = olderInspections[0];
  const congestion = latestInspection.colonyStrength === 'strong' && latestInspection.broodFrames >= Math.max(7, broodThreshold * 2);
  const recentGrowth = Boolean(
    previousInspection &&
      latestInspection.broodFrames - previousInspection.broodFrames >= 2 &&
      ['medium', 'strong'].includes(latestInspection.colonyStrength)
  );

  return { previousInspection, congestion, recentGrowth };
}

function evaluateHive({ hive, apiary, latestInspection, inspectionsForHive = [], recentEvents, interventionLogs, now = new Date() }) {
  const reasons = [];
  const findings = {
    mitePressure: false,
    queenConcern: false,
    requeenConcern: false,
    swarmPreparation: false,
    lowStores: false,
    diseaseConcern: false,
    pesticidePollinationHold: false,
    collapsing: false
  };

  let score = 8;
  const season = inferSeason(now, apiary.floralZone);

  if (!latestInspection) {
    score += 35;
    addReason(reasons, 'No inspection exists for this hive, so intervention risk cannot be confidently cleared.');
    const action = 'urgent-inspection';
    return {
      hive,
      apiary,
      latestInspection: null,
      recentEvents,
      recentInterventions: interventionLogs,
      season,
      riskScore: clampScore(score),
      priority: priorityFromScore(score),
      recommendedAction: action,
      reasons,
      suggestedInterventions: buildSuggestedInterventions(action, findings)
    };
  }

  const thresholds = apiary.treatmentThresholds || {};
  const miteThreshold = thresholds.varroaMitesPer100Bees ?? 3;
  const foodThreshold = thresholds.minimumFoodStoresKg ?? 5;
  const broodThreshold = thresholds.minimumBroodFrames ?? 3;
  const beetleWatchCount = thresholds.beetleWatchCount ?? 20;
  const history = inspectHistory(inspectionsForHive, latestInspection, broodThreshold);

  if (latestInspection.colonyStrength === 'collapsing') {
    findings.collapsing = true;
    score += 40;
    addReason(reasons, 'Colony strength is marked as collapsing.');
  } else if (latestInspection.colonyStrength === 'weak') {
    score += 20;
    addReason(reasons, 'Colony strength is weak.');
  } else if (latestInspection.colonyStrength === 'medium') {
    score += 6;
  }

  if (latestInspection.varroaMitesPer100Bees >= miteThreshold) {
    findings.mitePressure = true;
    score += latestInspection.varroaMitesPer100Bees >= miteThreshold * 1.5 ? 32 : 24;
    addReason(reasons, `Varroa count ${latestInspection.varroaMitesPer100Bees} per 100 bees meets or exceeds apiary threshold ${miteThreshold}.`);
  }

  if (latestInspection.foodStoresKg < foodThreshold) {
    findings.lowStores = true;
    score += 18;
    addReason(reasons, `Food stores ${latestInspection.foodStoresKg}kg are below minimum target ${foodThreshold}kg.`);
  }

  if (latestInspection.broodFrames < broodThreshold) {
    score += 10;
    addReason(reasons, `Brood frame count ${latestInspection.broodFrames} is below minimum target ${broodThreshold}.`);
  }

  if (['spotty', 'none'].includes(latestInspection.broodPattern)) {
    score += latestInspection.broodPattern === 'none' ? 24 : 14;
    addReason(reasons, `Brood pattern is ${latestInspection.broodPattern}, indicating colony continuity risk.`);
  }

  const poorBroodContinuity = ['spotty', 'none'].includes(latestInspection.broodPattern) || latestInspection.broodFrames < broodThreshold;
  const queenAbsentWithPoorBrood = !latestInspection.queenSeen && poorBroodContinuity;
  const queenCellFailurePattern =
    ['supersedure', 'emergency'].includes(latestInspection.queenCells) && (!latestInspection.queenSeen || poorBroodContinuity);

  if (latestInspection.queenSeen && latestInspection.queenCells === 'swarm' && latestInspection.broodPattern === 'solid') {
    if (history.congestion || latestInspection.broodFrames >= Math.max(8, broodThreshold * 2)) {
      findings.swarmPreparation = true;
      score += history.recentGrowth ? 34 : 24;
      if (history.recentGrowth) {
        addReason(
          reasons,
          'Likely swarm preparation: queen is present with swarm cells, strong solid brood, congestion, and recent brood growth.'
        );
      } else {
        addReason(
          reasons,
          'Likely swarm preparation: queen is present with swarm cells, strong solid brood, and congestion.'
        );
      }
    }
  }

  if (queenAbsentWithPoorBrood || queenCellFailurePattern) {
    findings.queenConcern = true;
    score += queenCellFailurePattern ? 24 : 18;
    addReason(
      reasons,
      `Likely queen failure: queen was not seen with ${latestInspection.broodPattern} brood pattern, ${latestInspection.broodFrames} brood frames, and ${latestInspection.queenCells} queen cells.`
    );

    if (latestInspection.broodPattern === 'none' || latestInspection.broodFrames <= 1) {
      findings.requeenConcern = true;
      addReason(reasons, 'Brood continuity is failing enough that requeening should be considered.');
    }
  } else if (!latestInspection.queenSeen) {
    findings.queenConcern = true;
    score += 16;
    addReason(reasons, 'Queen was not seen, but solid brood continuity supports a queen check before requeening.');
  }

  if (history.congestion && !findings.swarmPreparation) {
    score += 6;
    addReason(reasons, 'Strong brood count suggests congestion that should be watched.');
  }

  if (history.recentGrowth && !findings.swarmPreparation) {
    score += 4;
    addReason(reasons, 'Recent inspection history shows brood growth.');
  }

  const diseaseSigns = importantDiseaseSigns(latestInspection);
  if (diseaseSigns.length > 0) {
    findings.diseaseConcern = true;
    score += 35;
    addReason(reasons, `Disease concern recorded: ${diseaseSigns.join(', ')}.`);
  } else if ((latestInspection.diseaseSigns || []).length > 0) {
    score += 12;
    addReason(reasons, `Non-critical disease signs recorded: ${latestInspection.diseaseSigns.join(', ')}.`);
  }

  if (latestInspection.smallHiveBeetleCount >= beetleWatchCount) {
    score += 10;
    addReason(reasons, `Small hive beetle count ${latestInspection.smallHiveBeetleCount} meets watch count ${beetleWatchCount}.`);
  }

  for (const event of recentEvents) {
    if (event.eventType === 'pesticide-spray-nearby') {
      const withinRadius = typeof event.distanceKm === 'number' && event.distanceKm <= apiary.pesticideAlertRadiusKm;
      if (withinRadius) {
        score += severityWeight(event.severity) + 10;
        addReason(reasons, `Recent ${event.severity}-severity pesticide event within apiary alert radius.`);
        if (hive.useForPollination) {
          findings.pesticidePollinationHold = true;
          addReason(reasons, 'Hive is eligible for pollination work, so pesticide pressure requires a pollination hold.');
        }
      }
    }

    if (event.eventType === 'dearth') {
      score += event.severity === 'high' ? 12 : 7;
      addReason(reasons, `Recent ${event.severity}-severity forage dearth increases feeding risk.`);
    }

    if (event.eventType === 'rain-lock-in' && findings.lowStores) {
      score += 8;
      addReason(reasons, 'Recent rain lock-in combined with low stores raises starvation risk.');
    }

    if (event.eventType === 'nectar-flow' && findings.lowStores) {
      score -= 4;
      addReason(reasons, 'Recent nectar flow slightly offsets low-store pressure but does not clear it.');
    }
  }

  const unresolvedQueenLog = interventionLogs.find((log) => log.interventionType === 'queen-check' && log.outcome === 'unresolved');
  if (unresolvedQueenLog && findings.queenConcern) {
    score += 10;
    addReason(reasons, 'Previous queen intervention remains unresolved and current inspection still shows queen risk.');
  }

  if (season === 'monsoon-dearth-risk' && findings.lowStores) {
    score += 6;
    addReason(reasons, 'Current season is monsoon dearth risk, so low stores carry extra weight.');
  }

  if (hasRecentEvent(recentEvents, 'nectar-flow') && !findings.lowStores && !findings.diseaseConcern && !findings.swarmPreparation) {
    score -= 5;
  }

  const riskScore = clampScore(score);
  const recommendedAction = chooseAction(findings, riskScore);

  return {
    hive,
    apiary,
    latestInspection,
    recentEvents,
    recentInterventions: interventionLogs,
    season,
    riskScore,
    priority: priorityFromScore(riskScore),
    recommendedAction,
    reasons: reasons.length ? reasons : ['Inspection and recent event data do not show intervention pressure.'],
    suggestedInterventions: buildSuggestedInterventions(recommendedAction, findings)
  };
}

async function previewRecommendations(options = {}) {
  const { apiaryId, includeInactive = false, recentDays = 10 } = options;
  const hiveQuery = {};

  if (apiaryId) hiveQuery.apiary = apiaryId;
  if (!includeInactive) hiveQuery.status = 'active';

  const hives = await Hive.find(hiveQuery).populate('apiary').sort({ tag: 1 });
  const hiveIds = hives.map((hive) => hive._id);
  const apiaryIds = [...new Set(hives.map((hive) => String(hive.apiary._id)))];

  const inspections = await Inspection.find({ hive: { $in: hiveIds } }).sort({ inspectedAt: -1 });
  const events = await ForageEvent.find({
    apiary: { $in: apiaryIds },
    eventDate: { $gte: daysAgo(recentDays) }
  }).sort({ eventDate: -1 });
  const interventionLogs = await InterventionLog.find({
    hive: { $in: hiveIds },
    performedAt: { $gte: daysAgo(30) }
  }).sort({ performedAt: -1 });

  const inspectionByHive = new Map();
  const inspectionsByHive = new Map();
  for (const inspection of inspections) {
    const key = String(inspection.hive);
    if (!inspectionByHive.has(key)) inspectionByHive.set(key, inspection);
    if (!inspectionsByHive.has(key)) inspectionsByHive.set(key, []);
    inspectionsByHive.get(key).push(inspection);
  }

  return hives.map((hive) => {
    const apiary = hive.apiary;
    const hiveEvents = events.filter((event) => String(event.apiary) === String(apiary._id));
    const hiveLogs = interventionLogs.filter((log) => String(log.hive) === String(hive._id));

    return evaluateHive({
      hive,
      apiary,
      latestInspection: inspectionByHive.get(String(hive._id)),
      inspectionsForHive: inspectionsByHive.get(String(hive._id)) || [],
      recentEvents: hiveEvents,
      interventionLogs: hiveLogs
    });
  });
}

module.exports = { evaluateHive, previewRecommendations };
EOF

echo "Updated $TARGET"
