module solver.convergence;

import std.math;

struct ConvergenceState {
    int iteration;
    double maxEnergyResidual;
    double maxContinuityResidual;
    bool converged;
}

bool checkConvergence(double maxResidual, double tolerance) {
    return maxResidual < tolerance;
}
