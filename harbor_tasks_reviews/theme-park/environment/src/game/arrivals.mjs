import { clamp } from "../util/math.mjs";
import { RNG, mixSeed } from "../util/rng.mjs";

function bump(progress, center, width) {
  const z = (progress - center) / width;
  return Math.exp(-(z * z));
}

function styleDemandCurves(rng) {
  const morningShift = rng.range(-0.04, 0.04);
  const middayShift = rng.range(-0.05, 0.05);
  const eveningShift = rng.range(-0.04, 0.04);
  return {
    thrill(progress) {
      return (
        0.86 +
        0.18 * bump(progress, 0.36 + middayShift * 0.4, 0.16) +
        0.44 * bump(progress, 0.66 + eveningShift, 0.13)
      );
    },
    family(progress) {
      return (
        0.84 +
        0.42 * bump(progress, 0.19 + morningShift, 0.13) +
        0.22 * bump(progress, 0.43 + middayShift * 0.6, 0.15)
      );
    },
    water(progress) {
      return (
        0.78 +
        0.56 * bump(progress, 0.52 + middayShift, 0.14) +
        0.12 * bump(progress, 0.7 + eveningShift * 0.5, 0.12)
      );
    },
    scenic(progress) {
      return (
        0.84 +
        0.26 * bump(progress, 0.26 + morningShift * 0.8, 0.16) +
        0.32 * bump(progress, 0.74 + eveningShift, 0.12)
      );
    },
  };
}

function ridePeakCenters(ride, rng) {
  if (ride.theme === "family") {
    return [0.18 + rng.range(-0.05, 0.05), 0.42 + rng.range(-0.06, 0.06)];
  }
  if (ride.theme === "water") {
    return [0.46 + rng.range(-0.06, 0.06), 0.62 + rng.range(-0.05, 0.05)];
  }
  if (ride.theme === "thrill") {
    return [0.4 + rng.range(-0.06, 0.06), 0.7 + rng.range(-0.05, 0.05)];
  }
  return [0.24 + rng.range(-0.05, 0.05), 0.76 + rng.range(-0.05, 0.05)];
}

export function buildDayPlans(config, seed, rides) {
  return Array.from({ length: config.days }, (_, day) => {
    const rng = new RNG(mixSeed(seed, `day:${config.level}:${day}`));
    const entryScale = 0.94 + rng.range(0, 0.18);
    const morningShift = rng.range(-0.04, 0.04);
    const middayShift = rng.range(-0.05, 0.05);
    const eveningShift = rng.range(-0.04, 0.04);
    const rideDemand = Object.fromEntries(
      rides.map((ride) => {
        const marquee = ride.popularityRank <= Math.ceil(rides.length * 0.25) ? 1.06 : 1;
        return [
          ride.ride_id,
          clamp(
            marquee + rng.range(-0.1, 0.1) + (ride.theme === "water" ? 0.04 : 0),
            0.82,
            1.22,
          ),
        ];
      }),
    );
    const arrivals = [];
    for (let turn = 0; turn < config.turnsPerDay; turn += 1) {
      const progress = turn / Math.max(1, config.turnsPerDay - 1);
      const envelope = Math.sin(Math.PI * progress) ** 0.88;
      const morning = 0.52 * bump(progress, 0.24 + morningShift, 0.12);
      const midday = 0.76 * bump(progress, 0.48 + middayShift, 0.1);
      const evening = 0.58 * bump(progress, 0.69 + eveningShift, 0.11);
      const noise = rng.range(-0.12, 0.12);
      const intensity = Math.max(0.12, envelope * 0.85 + morning + midday + evening + noise);
      const expected = (config.guestsPerDay / config.turnsPerDay) * entryScale * intensity;
      const sampled = Math.max(0, Math.round(expected + rng.range(-1.3, 1.3) * Math.sqrt(expected + 1)));
      arrivals.push(sampled);
    }
    const demandRng = new RNG(mixSeed(seed, `style-demand:${config.level}:${day}`));
    const curves = styleDemandCurves(demandRng);
    const styleDemand = {
      thrill: [],
      family: [],
      water: [],
      scenic: [],
    };
    for (let turn = 0; turn < config.turnsPerDay; turn += 1) {
      const progress = turn / Math.max(1, config.turnsPerDay - 1);
      for (const style of Object.keys(styleDemand)) {
        const value = curves[style](progress) + demandRng.range(-0.04, 0.04);
        styleDemand[style].push(clamp(value, 0.68, 1.38));
      }
    }
    const rideTurnDemand = {};
    for (const ride of rides) {
      const phaseRng = new RNG(mixSeed(seed, `ride-demand:${config.level}:${day}:${ride.ride_id}`));
      const [peakA, peakB] = ridePeakCenters(ride, phaseRng);
      const widthA = 0.1 + phaseRng.range(0, 0.05);
      const widthB = 0.09 + phaseRng.range(0, 0.05);
      const ampA = 0.18 + phaseRng.range(0, 0.16);
      const ampB = 0.08 + phaseRng.range(0, 0.12);
      const bias = ride.popularityRank <= Math.ceil(rides.length * 0.25) ? 1.02 : 0.98;
      const series = [];
      for (let turn = 0; turn < config.turnsPerDay; turn += 1) {
        const progress = turn / Math.max(1, config.turnsPerDay - 1);
        const pulse =
          0.86 +
          ampA * bump(progress, peakA, widthA) +
          ampB * bump(progress, peakB, widthB) +
          phaseRng.range(-0.03, 0.03);
        series.push(clamp(pulse * bias, 0.72, 1.44));
      }
      rideTurnDemand[ride.ride_id] = series;
    }
    return {
      day,
      entryScale,
      rideDemand,
      styleDemand,
      rideTurnDemand,
      arrivals,
    };
  });
}

export function arrivalsForTurn(game, day, turnInDay) {
  return game.dayPlans[day]?.arrivals[turnInDay] ?? 0;
}

export function styleDemandForTurn(game, day, turnInDay, style) {
  return game.dayPlans[day]?.styleDemand?.[style]?.[turnInDay] ?? 1;
}

export function rideDemandForTurn(game, day, turnInDay, rideId) {
  return game.dayPlans[day]?.rideTurnDemand?.[rideId]?.[turnInDay] ?? 1;
}
