module solver.hazen_williams;

import std.math;

double headloss(double resistance, double flow) {
    double qabs = fabs(flow) < 1e-12 ? 1e-12 : fabs(flow);
    return resistance * flow * pow(qabs, 0.852);
}

double headlossDerivative(double resistance, double flow) {
    double qabs = fabs(flow) < 1e-12 ? 1e-12 : fabs(flow);
    return 1.852 * resistance * pow(qabs, 0.852);
}
