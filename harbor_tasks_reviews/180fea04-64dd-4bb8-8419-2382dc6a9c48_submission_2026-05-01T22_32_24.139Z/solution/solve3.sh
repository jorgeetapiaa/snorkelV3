#!/bin/bash
set -euo pipefail

cat > /app/hydronet/source/reporter.d << 'DEOF'
import std.stdio;
import std.json;
import std.file;
import std.math;
import std.conv;
import std.format;
import std.algorithm;

double jsonDouble(JSONValue v) {
    if (v.type == JSONType.float_) return v.floating;
    if (v.type == JSONType.integer) return cast(double) v.integer;
    if (v.type == JSONType.uinteger) return cast(double) v.uinteger;
    return 0.0;
}

void main() {
    auto results = parseJSON(readText("/app/hydronet/output/results.json"));
    auto network = parseJSON(readText("/app/hydronet/data/network.json"));

    struct PipeInfo { string toNode; double diameter; }
    PipeInfo[string] pipeInfo;
    foreach (p; network["pipes"].array)
        pipeInfo[p["id"].str] = PipeInfo(p["to_node"].str, jsonDouble(p["diameter"]));

    auto f = File("/app/hydronet/output/report.json", "w");
    f.write("{\n");

    f.write("  \"deficient_junctions\": [");
    string[] defJuncs;
    double[string] deficits;
    bool firstDef = true;
    foreach (j; results["junctions"].array) {
        double pressure = jsonDouble(j["pressure_m"]);
        if (pressure < 20.0) {
            if (!firstDef) f.write(",");
            firstDef = false;
            string jid = j["id"].str;
            defJuncs ~= jid;
            deficits[jid] = 20.0 - pressure;
            f.writef("\n    {\"id\": \"%s\", \"pressure_m\": %.6f}", jid, pressure);
        }
    }
    if (defJuncs.length > 0) f.write("\n  ");
    f.write("],\n");

    f.write("  \"high_velocity_pipes\": [");
    bool firstHv = true;
    foreach (p; results["pipes"].array) {
        double vel = jsonDouble(p["velocity_ms"]);
        if (vel > 3.0) {
            if (!firstHv) f.write(",");
            firstHv = false;
            f.writef("\n    {\"id\": \"%s\", \"velocity_ms\": %.6f}", p["id"].str, vel);
        }
    }
    if (!firstHv) f.write("\n  ");
    f.write("],\n");

    f.write("  \"recommendations\": [");
    bool firstRec = true;
    foreach (jid; defJuncs) {
        string bestPipe;
        double bestDia = double.max;
        foreach (kv; pipeInfo.byKeyValue()) {
            if (kv.value.toNode == jid) {
                if (kv.value.diameter < bestDia ||
                    (kv.value.diameter == bestDia && kv.key < bestPipe)) {
                    bestDia = kv.value.diameter;
                    bestPipe = kv.key;
                }
            }
        }
        if (bestPipe.length > 0) {
            if (!firstRec) f.write(",");
            firstRec = false;
            f.writef("\n    {\"junction\": \"%s\", \"type\": \"diameter_upgrade\", \"pipe\": \"%s\"}", jid, bestPipe);

            if (deficits[jid] > 15.0) {
                f.writef(",\n    {\"junction\": \"%s\", \"type\": \"booster_pump\", \"pipe\": \"%s\"}", jid, bestPipe);
            }
        }
    }
    if (!firstRec) f.write("\n  ");
    f.write("]\n}\n");
    f.close();

    writeln("Report written to /app/hydronet/output/report.json");
}
DEOF

ldc2 -of=/app/hydronet/bin/reporter /app/hydronet/source/reporter.d
/app/hydronet/bin/reporter
