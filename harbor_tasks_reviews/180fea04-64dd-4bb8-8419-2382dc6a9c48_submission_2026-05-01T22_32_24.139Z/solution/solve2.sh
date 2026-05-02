#!/bin/bash
set -euo pipefail

cat > /app/hydronet/source/solver.d << 'DEOF'
import std.stdio;
import std.json;
import std.file;
import std.math;
import std.conv;
import std.format;

double jsonDouble(JSONValue v) {
    if (v.type == JSONType.float_) return v.floating;
    if (v.type == JSONType.integer) return cast(double) v.integer;
    if (v.type == JSONType.uinteger) return cast(double) v.uinteger;
    return 0.0;
}

double[] solveLinear(double[][] A, double[] b) {
    int n = cast(int) b.length;
    auto aug = new double[][](n, n + 1);
    for (int i = 0; i < n; i++) {
        for (int j = 0; j < n; j++) aug[i][j] = A[i][j];
        aug[i][n] = b[i];
    }
    for (int col = 0; col < n; col++) {
        int maxRow = col;
        double maxVal = fabs(aug[col][col]);
        for (int row = col + 1; row < n; row++) {
            if (fabs(aug[row][col]) > maxVal) {
                maxVal = fabs(aug[row][col]);
                maxRow = row;
            }
        }
        auto tmp = aug[col]; aug[col] = aug[maxRow]; aug[maxRow] = tmp;
        for (int row = col + 1; row < n; row++) {
            double factor = aug[row][col] / aug[col][col];
            for (int j = col; j <= n; j++) aug[row][j] -= factor * aug[col][j];
        }
    }
    auto x = new double[](n);
    for (int i = n - 1; i >= 0; i--) {
        x[i] = aug[i][n];
        for (int j = i + 1; j < n; j++) x[i] -= aug[i][j] * x[j];
        x[i] /= aug[i][i];
    }
    return x;
}

double pumpHeadGain(double[][] curve, double q) {
    if (q <= 0) return curve[0][1];
    int nc = cast(int) curve.length;
    if (q >= curve[nc - 1][0]) return 0.0;
    for (int i = 0; i < nc - 1; i++) {
        if (q >= curve[i][0] && q <= curve[i + 1][0]) {
            double frac = (q - curve[i][0]) / (curve[i + 1][0] - curve[i][0]);
            return curve[i][1] + frac * (curve[i + 1][1] - curve[i][1]);
        }
    }
    return 0.0;
}

double pumpCurveSlope(double[][] curve, double q) {
    if (q < 1e-12) q = 1e-12;
    int nc = cast(int) curve.length;
    if (q >= curve[nc - 1][0]) {
        return (curve[nc - 1][1] - curve[nc - 2][1]) / (curve[nc - 1][0] - curve[nc - 2][0]);
    }
    for (int i = 0; i < nc - 1; i++) {
        if (q >= curve[i][0] && q <= curve[i + 1][0]) {
            return (curve[i + 1][1] - curve[i][1]) / (curve[i + 1][0] - curve[i][0]);
        }
    }
    return 0.0;
}

void main() {
    auto netJson = parseJSON(readText("/app/hydronet/data/network.json"));
    auto matJson = parseJSON(readText("/app/hydronet/data/materials.json"));

    double[string] matC;
    foreach (m; matJson.array) matC[m["name"].str] = jsonDouble(m["hazen_williams_c"]);

    // Parse junctions, reservoirs
    struct Junc { string id; double elev; double demand; }
    struct Res { string id; double head; }
    Junc[] juncs;
    foreach (j; netJson["junctions"].array)
        juncs ~= Junc(j["id"].str, jsonDouble(j["elevation"]), jsonDouble(j["demand"]));
    Res[] reservoirs;
    foreach (r; netJson["reservoirs"].array)
        reservoirs ~= Res(r["id"].str, jsonDouble(r["head"]));

    // Unified link list: pipes then pumps
    struct Link {
        string id; string fromN; string toN;
        bool isPump;
        double dia; double len; double resistance;
        double[][] curve;
    }
    Link[] links;
    foreach (p; netJson["pipes"].array) {
        Link lk;
        lk.id = p["id"].str; lk.fromN = p["from_node"].str; lk.toN = p["to_node"].str;
        lk.isPump = false;
        lk.dia = jsonDouble(p["diameter"]); lk.len = jsonDouble(p["length"]);
        double C = matC[p["material"].str];
        lk.resistance = 10.67 * lk.len / (pow(C, 1.852) * pow(lk.dia, 4.87));
        links ~= lk;
    }
    int nPipes = cast(int) links.length;
    if ("pumps" in netJson) {
        foreach (pu; netJson["pumps"].array) {
            Link lk;
            lk.id = pu["id"].str; lk.fromN = pu["from_node"].str; lk.toN = pu["to_node"].str;
            lk.isPump = true;
            foreach (pt; pu["curve"].array) {
                auto arr = pt.array;
                lk.curve ~= [jsonDouble(arr[0]), jsonDouble(arr[1])];
            }
            links ~= lk;
        }
    }

    int nj = cast(int) juncs.length;
    int nl = cast(int) links.length;
    int nr = cast(int) reservoirs.length;

    int[string] jIdx;
    for (int i = 0; i < nj; i++) jIdx[juncs[i].id] = i;
    int[string] rIdx;
    for (int i = 0; i < nr; i++) rIdx[reservoirs[i].id] = i;

    auto Au = new double[][](nj, nl);
    for (int i = 0; i < nj; i++) Au[i][] = 0.0;
    auto Af = new double[][](nr, nl);
    for (int i = 0; i < nr; i++) Af[i][] = 0.0;

    for (int k = 0; k < nl; k++) {
        if (links[k].fromN in jIdx) Au[jIdx[links[k].fromN]][k] = -1.0;
        if (links[k].fromN in rIdx) Af[rIdx[links[k].fromN]][k] = -1.0;
        if (links[k].toN in jIdx)   Au[jIdx[links[k].toN]][k] = 1.0;
        if (links[k].toN in rIdx)   Af[rIdx[links[k].toN]][k] = 1.0;
    }

    auto demands = new double[](nj);
    for (int i = 0; i < nj; i++) demands[i] = juncs[i].demand / 1000.0;
    auto Hf = new double[](nr);
    for (int i = 0; i < nr; i++) Hf[i] = reservoirs[i].head;

    enum double nExp = 1.852;
    auto Q = new double[](nl);
    Q[] = 0.03;
    auto Hu = new double[](nj);

    for (int iter = 0; iter < 300; iter++) {
        auto hf = new double[](nl);
        auto p = new double[](nl);

        for (int k = 0; k < nl; k++) {
            if (links[k].isPump) {
                double hg = pumpHeadGain(links[k].curve, Q[k]);
                hf[k] = -hg;
                double slope = pumpCurveSlope(links[k].curve, Q[k]);
                p[k] = -slope;
                if (p[k] < 1.0) p[k] = 1.0;
            } else {
                double qabs = fabs(Q[k]) < 1e-12 ? 1e-12 : fabs(Q[k]);
                hf[k] = links[k].resistance * Q[k] * pow(qabs, nExp - 1);
                p[k] = nExp * links[k].resistance * pow(qabs, nExp - 1);
            }
        }

        auto Y = new double[](nl);
        for (int k = 0; k < nl; k++) Y[k] = hf[k] - p[k] * Q[k];

        auto Pinv = new double[](nl);
        for (int k = 0; k < nl; k++) Pinv[k] = 1.0 / p[k];

        auto afHf = new double[](nl);
        for (int k = 0; k < nl; k++) {
            afHf[k] = 0;
            for (int i = 0; i < nr; i++) afHf[k] += Af[i][k] * Hf[i];
        }

        auto S = new double[][](nj, nj);
        for (int i = 0; i < nj; i++) {
            S[i][] = 0.0;
            for (int j = 0; j < nj; j++) {
                double s = 0;
                for (int k = 0; k < nl; k++) s += Au[i][k] * Pinv[k] * Au[j][k];
                S[i][j] = s;
            }
        }

        auto rhs = new double[](nj);
        for (int i = 0; i < nj; i++) {
            double s = 0;
            for (int k = 0; k < nl; k++) s += Au[i][k] * Pinv[k] * (Y[k] + afHf[k]);
            rhs[i] = -demands[i] - s;
        }

        Hu = solveLinear(S, rhs);

        for (int k = 0; k < nl; k++) {
            double auHu = 0;
            for (int i = 0; i < nj; i++) auHu += Au[i][k] * Hu[i];
            Q[k] = -Pinv[k] * (auHu + afHf[k] + Y[k]);
        }

        double maxRes = 0;
        for (int k = 0; k < nl; k++) {
            double hfk;
            if (links[k].isPump) {
                hfk = -pumpHeadGain(links[k].curve, Q[k]);
            } else {
                double qabs = fabs(Q[k]) < 1e-12 ? 1e-12 : fabs(Q[k]);
                hfk = links[k].resistance * Q[k] * pow(qabs, nExp - 1);
            }
            double auHu = 0;
            for (int i = 0; i < nj; i++) auHu += Au[i][k] * Hu[i];
            double residual = fabs(auHu + afHf[k] + hfk);
            if (residual > maxRes) maxRes = residual;
        }

        if (maxRes < 1e-6) break;
    }

    // Output results
    auto f = File("/app/hydronet/output/results.json", "w");
    f.write("{\n  \"pipes\": [\n");
    bool firstPipe = true;
    for (int k = 0; k < nl; k++) {
        if (links[k].isPump) continue;
        if (!firstPipe) f.write(",\n");
        firstPipe = false;
        double area = PI * links[k].dia * links[k].dia / 4.0;
        double vel = Q[k] / area;
        double qabs = fabs(Q[k]) < 1e-12 ? 1e-12 : fabs(Q[k]);
        double hl = links[k].resistance * Q[k] * pow(qabs, nExp - 1);
        f.writef("    {\"id\": \"%s\", \"flow_m3s\": %.8f, \"velocity_ms\": %.6f, \"headloss_m\": %.6f}",
                 links[k].id, Q[k], vel, hl);
    }
    f.write("\n  ],\n  \"pumps\": [\n");
    bool firstPump = true;
    for (int k = 0; k < nl; k++) {
        if (!links[k].isPump) continue;
        if (!firstPump) f.write(",\n");
        firstPump = false;
        double hg = pumpHeadGain(links[k].curve, Q[k]);
        f.writef("    {\"id\": \"%s\", \"flow_m3s\": %.8f, \"head_gain_m\": %.6f}",
                 links[k].id, Q[k], hg);
    }
    f.write("\n  ],\n  \"junctions\": [\n");
    for (int i = 0; i < nj; i++) {
        double pres = Hu[i] - juncs[i].elev;
        f.writef("    {\"id\": \"%s\", \"head_m\": %.6f, \"pressure_m\": %.6f}",
                 juncs[i].id, Hu[i], pres);
        if (i < nj - 1) f.write(",");
        f.write("\n");
    }
    f.write("  ]\n}\n");
    f.close();

    writeln("Results written to /app/hydronet/output/results.json");
}
DEOF

mkdir -p /app/hydronet/bin
ldc2 -of=/app/hydronet/bin/solver /app/hydronet/source/solver.d
/app/hydronet/bin/solver
