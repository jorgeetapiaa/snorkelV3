#!/bin/bash
set -euo pipefail

cd /app

# Create directories
mkdir -p repo/analytics
mkdir -p repo/output
mkdir -p repo/data

# Sample trade_logs.ndjson
cat > repo/data/trade_logs.ndjson << 'EOF'
{"trader_id":"t1","timestamp":1672500000,"gemstone_type":"Ruby","gems_traded":5,"market_notes":"Red Fire Shine"}
{"trader_id":"t1","timestamp":1672500300,"gemstone_type":"Emerald","gems_traded":3,"market_notes":"Green Magic Glow"}
{"trader_id":"t2","timestamp":1672500900,"gemstone_type":"Onyx","gems_traded":2,"market_notes":"Dark Shadow Stone"}
{"trader_id":"t1","timestamp":1672502000,"gemstone_type":"Sapphire","gems_traded":4,"market_notes":"Blue Ocean Calm"}
EOF

# Sample gem_value_updates.ndjson
cat > repo/data/gem_value_updates.ndjson << 'EOF'
{"gemstone_type":"Ruby","timestamp":1672499900,"rarity_tags":["Fire","Red"],"market_value":8}
{"gemstone_type":"Emerald","timestamp":1672500200,"rarity_tags":["Magic","Green"],"market_value":6}
{"gemstone_type":"Onyx","timestamp":1672500800,"rarity_tags":["Shadow","Dark"],"market_value":7}
EOF

# Java implementation
cat > repo/analytics/gemstone_trade_analyzer.java << 'EOF'
import java.io.*;
import java.util.*;
import java.util.regex.*;

public class gemstone_trade_analyzer {

    static final long WINDOW_STEP = 60;
    static final long MAX_DIFF = 600;

    static class GemEvent {
        long timestamp;
        List<String> tags;
        double value;

        GemEvent(long t, List<String> tg, double v) {
            timestamp = t;
            tags = tg;
            value = v;
        }
    }

    static class TradeItem {
        String trader;
        long timestamp;
        List<String> matchedTags;
        double value;
    }

    static String extractString(String json, String key) {
        try { Matcher m = Pattern.compile("\"" + key + "\"\\s*:\\s*\"([^\"]*)\"").matcher(json); if (m.find()) return m.group(1); } catch (Exception e) {}
        return "";
    }

    static long extractLong(String json, String key) {
        try { Matcher m = Pattern.compile("\"" + key + "\"\\s*:\\s*(\\d+)").matcher(json); if (m.find()) return Long.parseLong(m.group(1)); } catch (Exception e) {}
        return 0;
    }

    static double extractDouble(String json, String key) {
        try { Matcher m = Pattern.compile("\"" + key + "\"\\s*:\\s*([0-9]+(\\.[0-9]+)?)").matcher(json); if (m.find()) return Double.parseDouble(m.group(1)); } catch (Exception e) {}
        return 0;
    }

    static List<String> extractArray(String json, String key) {
        List<String> res = new ArrayList<>();
        try {
            Matcher m = Pattern.compile("\"" + key + "\"\\s*:\\s*\\[(.*?)\\]").matcher(json);
            if (m.find()) {
                for (String part : m.group(1).split(",")) {
                    part = part.trim().replaceAll("^\"|\"$", "");
                    if (!part.isEmpty()) res.add(part);
                }
            }
        } catch (Exception e) {}
        return res;
    }

    static String status(int count, double score) {
        if (count >= 50 || score >= 120) return "TRENDING";
        if (count >= 30 || score >= 80) return "HOT";
        if (count >= 15) return "WARM";
        return "COOL";
    }

    public static void main(String[] args) throws Exception {
        if (args.length < 3) return;

        String tradesPath = args[0];
        String valuesPath = args[1];
        String outPath = args[2];

        Map<String, List<GemEvent>> gemMap = new HashMap<>();

        // Load gem value updates
        try (BufferedReader br = new BufferedReader(new FileReader(valuesPath))) {
            String line;
            while ((line = br.readLine()) != null) {
                try {
                    String gem = extractString(line, "gemstone_type");
                    long ts = extractLong(line, "timestamp");
                    double val = extractDouble(line, "market_value");
                    List<String> tags = extractArray(line, "rarity_tags");

                    if (gem.isEmpty()) continue;
                    gemMap.computeIfAbsent(gem, k -> new ArrayList<>()).add(new GemEvent(ts, tags, val));
                } catch (Exception e) {}
            }
        }

        Map<String, Map<Long, List<TradeItem>>> grouped = new HashMap<>();

        // Process trade logs
        try (BufferedReader br = new BufferedReader(new FileReader(tradesPath))) {
            String line;
            while ((line = br.readLine()) != null) {
                try {
                    String trader = extractString(line, "trader_id");
                    long ts = extractLong(line, "timestamp");
                    String gem = extractString(line, "gemstone_type");
                    String notes = extractString(line, "market_notes");

                    List<GemEvent> events = gemMap.get(gem);
                    if (events == null) continue;

                    GemEvent best = null;
                    long bestDiff = Long.MAX_VALUE;
                    for (GemEvent e : events) {
                        long diff = Math.abs(e.timestamp - ts);
                        if (diff < bestDiff) { bestDiff = diff; best = e; }
                    }
                    if (best == null || bestDiff > MAX_DIFF) continue;

                    List<String> matchedTags = new ArrayList<>();
                    for (String tag : best.tags) if (notes.contains(tag)) matchedTags.add(tag);
                    if (matchedTags.isEmpty()) continue;

                    TradeItem item = new TradeItem();
                    item.trader = trader;
                    item.timestamp = ts;
                    item.matchedTags = matchedTags;
                    item.value = best.value;

                    long base = (ts / WINDOW_STEP) * WINDOW_STEP;
                    long[] windows = new long[]{base-300, base-240, base-180, base-120, base-60, base};
                    for (long w : windows) { if (w < 0) continue; grouped.computeIfAbsent(trader, k->new HashMap<>()).computeIfAbsent(w, k->new ArrayList<>()).add(item); }

                } catch (Exception e) {}
            }
        }

        List<String> output = new ArrayList<>();
        for (String trader : grouped.keySet()) {
            for (Long window : grouped.get(trader).keySet()) {
                List<TradeItem> items = grouped.get(trader).get(window);
                int count = items.size();
                Map<String,Integer> freq = new LinkedHashMap<>();
                Set<String> unique = new HashSet<>();
                double sum = 0;
                for (TradeItem it : items) { sum += it.value; for (String t : it.matchedTags) { unique.add(t); freq.put(t,freq.getOrDefault(t,0)+1); } }

                String most = "";
                int max = -1;
                for (Map.Entry<String,Integer> e : freq.entrySet()) if (e.getValue()>max) { max=e.getValue(); most=e.getKey(); }

                double score = count * (sum / count);
                String json = String.format(
                    "{\"trader_id\":\"%s\",\"window_start\":%d,\"trade_count\":%d,\"unique_tags\":%d,\"most_common_tag\":\"%s\",\"market_score\":%.2f,\"trend_status\":\"%s\"}",
                    trader, window, count, unique.size(), most, score, status(count, score)
                );
                output.add(json);
            }
        }

        Collections.sort(output, (a,b) -> {
            String ta = extractString(a,"trader_id");
            String tb = extractString(b,"trader_id");
            if (!ta.equals(tb)) return ta.compareTo(tb);
            return Long.compare(extractLong(a,"window_start"), extractLong(b,"window_start"));
        });

        try (BufferedWriter bw = new BufferedWriter(new FileWriter(outPath))) {
            for (String l : output) { bw.write(l); bw.newLine(); }
        }
    }
}
EOF

echo "Compiling Java program..."
javac repo/analytics/gemstone_trade_analyzer.java

echo "Running program..."
java -cp repo/analytics gemstone_trade_analyzer \
    repo/data/trade_logs.ndjson \
    repo/data/gem_value_updates.ndjson \
    repo/output/output.ndjson

echo "Output written to repo/output/output.ndjson"
echo "solve.sh completed successfully"