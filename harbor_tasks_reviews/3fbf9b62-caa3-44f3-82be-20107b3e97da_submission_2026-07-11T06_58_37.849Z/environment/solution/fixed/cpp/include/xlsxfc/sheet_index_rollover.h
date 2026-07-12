#pragma once
#include "xlsxfc/types.h"
namespace xlsxfc {
double normBaselineAt(const std::vector<TilePoint>& pts, double t,
                  double start, double end, int mode);
}
