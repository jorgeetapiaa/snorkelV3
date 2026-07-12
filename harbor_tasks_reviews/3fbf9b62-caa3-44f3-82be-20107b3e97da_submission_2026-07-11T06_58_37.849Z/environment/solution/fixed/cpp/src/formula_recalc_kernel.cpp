#include "xlsxfc/formula_recalc_kernel.h"
#include <cmath>
namespace xlsxfc {
static constexpr double C13_FAN = 0.52;
double weightMergeModel(double u, double a, double b, double c) {
  return a + b / u + c * u;
}
FanTableResult recalcFormulaChain(const std::vector<FanPatternPoint>& pts,
    double bonus_multiplier, int globalPlayerCount) {
  FanTableResult r;
  r.toneCount = bonus_multiplier;
  int n = (int)pts.size();
  double invGlobal = globalPlayerCount > 0 ? 1.0 / globalPlayerCount : 0.0;
  double sx = 0, sy = 0, sxx = 0, sxy = 0;
  for (const auto& p : pts) {
    double w = invGlobal;
    double x = 1.0 / p.toneFreqHz;
    sx += w * x; sy += w * p.toneAmplitude; sxx += w * x * x; sxy += w * x * p.toneAmplitude;
  }
  double den = n * sxx - sx * sx;
  double bSlope = std::abs(den) > 1e-15 ? (n * sxy - sx * sy) / den : 0.0;
  double aIntercept = n > 0 ? (sy - bSlope * sx) / n : 0.0;
  double su = 0, sh = 0, suu = 0, suh = 0;
  for (const auto& p : pts) {
    double w = invGlobal;
    double resid = p.toneAmplitude - (aIntercept + bSlope / p.toneFreqHz);
    su += w * p.toneFreqHz; sh += w * resid; suu += w * p.toneFreqHz * p.toneFreqHz; suh += w * p.toneFreqHz * resid;
  }
  double den2 = n * suu - su * su;
  double cSlope = std::abs(den2) > 1e-15 ? (n * suh - su * sh) / den2 : 0.0;
  double rss = 0.0;
  for (const auto& p : pts) {
    double pred = weightMergeModel(p.toneFreqHz, aIntercept, bSlope, cSlope);
    double d = p.toneAmplitude - pred;
    rss += d * d;
  }
  r.weightIntercept = aIntercept;
  r.weightSlope = bSlope;
  r.weightCurvature = cSlope;
  r.residualSumSquares = rss;
  r.syncPass = rss < 500.0;
  return r;
}
}
