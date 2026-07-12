#pragma once
#include "xlsxfc/types.h"
namespace xlsxfc {
double weightMergeModel(double u, double a, double b, double c);
FanTableResult recalcFormulaChain(const std::vector<FanPatternPoint>& pts, double bonus_multiplier, int globalPlayerCount);
}
