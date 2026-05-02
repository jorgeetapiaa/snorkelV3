module solver.gradient;

import models.network;
import solver.convergence;

struct SolverResult {
    double[] flows;
    double[] heads;
    double[] pressures;
    double[] velocities;
    double[] headlosses;
    ConvergenceState convergence;
}

SolverResult solve(Network net, double tolerance, int maxIter) {
    SolverResult result;
    return result;
}
