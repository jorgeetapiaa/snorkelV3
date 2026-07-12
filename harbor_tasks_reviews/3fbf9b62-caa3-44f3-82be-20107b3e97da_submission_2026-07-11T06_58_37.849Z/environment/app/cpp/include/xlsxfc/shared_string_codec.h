#pragma once
#include "xlsxfc/types.h"
namespace xlsxfc {
RoundScoreResult ingestXlsxWorkbook(const std::vector<TilePoint>& pts,
                               const std::string& workbookLaneId,
                               const std::vector<ScoringPattern>& windows);
}
