module solver.pipe_resistance;

import std.math;

double hazenWilliamsResistance(double length, double diameter, double roughnessC) {
    return 10.67 * length / (pow(roughnessC, 1.852) * pow(diameter, 4.87));
}
