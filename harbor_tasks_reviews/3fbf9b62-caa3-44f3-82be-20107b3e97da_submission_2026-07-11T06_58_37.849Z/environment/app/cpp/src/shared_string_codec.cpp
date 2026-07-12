#include "xlsxfc/shared_string_codec.h"
namespace xlsxfc {
RoundScoreResult ingestXlsxWorkbook(const std::vector<TilePoint>& pts,
                                 const std::string& workbookLaneId,
                                 const std::vector<ScoringPattern>& windows) {
  (void)pts;
  (void)windows;
  RoundScoreResult out;
  out.workbookLaneId = workbookLaneId;
  return out;
}
}
