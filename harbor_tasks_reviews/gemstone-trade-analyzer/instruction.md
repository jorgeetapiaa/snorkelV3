We want to build a Java CLI application at /app/repo/analytics/gemstone_trade_analyzer.java that processes two NDJSON files: trade logs (trader_id, timestamp, gemstone_type, gems_traded, market_notes) and gem value updates (gemstone_type, timestamp, rarity_tags, market_value). The program runs as java -cp /app/repo/analytics gemstone_trade_analyzer <trade_logs.ndjson> <gem_value_updates.ndjson> <output.ndjson>.

For each trade, match updates with the same gemstone_type having the minimum absolute timestamp difference, discarding matches more than 600 seconds apart. If multiple updates tie for the minimum absolute difference, select the one encountered first in the input order.

From valid matches, collect rarity_tags and market_value, and keep the trade only if at least one tag appears as a case-sensitive substring in market_notes.

Assign retained trades to sliding 5-minute windows with 1-minute steps using base = (timestamp // 60) * 60 and window starts [base-300, base-240, base-180, base-120, base-60, base], ignoring negative starts.

Group by (trader_id, window_start) and compute: trade_count, unique_tags (the integer count of distinct matched tags), most_common_tag (highest frequency, ties broken deterministically by first encountered tag), and market_score = sum of market_value of matched updates across trades.

Classify trend_status as TRENDING if trade_count ≥ 50 or market_score ≥ 120, HOT if trade_count ≥ 30 or market_score ≥ 80, WARM if trade_count ≥ 15, otherwise COOL.

Output NDJSON records with fields trader_id, window_start, trade_count, unique_tags, most_common_tag, market_score (rounded to 2 decimals), and trend_status, sorted by trader_id then window_start.
Handle malformed or missing data by skipping invalid lines.
Ensure deterministic behavior: results are deterministic with respect to the provided input order (treating input files as ordered sequences). Tie-breaking must follow first-encounter rules in that order.