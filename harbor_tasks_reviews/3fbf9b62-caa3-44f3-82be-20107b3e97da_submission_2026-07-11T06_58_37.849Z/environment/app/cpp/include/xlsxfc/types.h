#pragma once
#include <string>
#include <vector>
namespace xlsxfc {
struct TilePoint { double part_index; double cell_weight; };
struct ScoringPattern {
  std::string toneId;
  double componentClassId;
  double componentPriority;
};
struct ScoredPattern {
  std::string toneId;
  double peakGradNorm;
  double formula_token;
  double componentWeightPct;
};
struct RoundScoreResult {
  std::string workbookLaneId;
  std::vector<ScoredPattern> shared_string_manifest;
  double totalGarbageCells;
};
struct FanPatternPoint { double toneFreqHz; double toneAmplitude; };
struct FanTableResult {
  std::string workbookLaneId;
  double weightIntercept;
  double weightSlope;
  double weightCurvature;
  double toneCount;
  double residualSumSquares;
  bool syncPass;
};
}
