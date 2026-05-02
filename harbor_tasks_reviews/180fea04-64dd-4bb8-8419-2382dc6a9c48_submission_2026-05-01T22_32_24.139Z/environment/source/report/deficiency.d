module report.deficiency;

struct DeficientJunction {
    string id;
    double pressureM;
    double deficit;
}

struct Recommendation {
    string junction;
    string type;
    string pipe;
}

DeficientJunction[] findDeficientJunctions(double[] pressures, string[] ids, double threshold) {
    DeficientJunction[] result;
    for (int i = 0; i < cast(int) pressures.length; i++) {
        if (pressures[i] < threshold) {
            result ~= DeficientJunction(ids[i], pressures[i], threshold - pressures[i]);
        }
    }
    return result;
}
