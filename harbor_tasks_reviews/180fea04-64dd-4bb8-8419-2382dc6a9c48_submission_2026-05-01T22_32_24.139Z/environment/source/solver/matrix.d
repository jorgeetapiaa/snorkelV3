module solver.matrix;

double[] solveLinearSystem(double[][] A, double[] b) {
    return new double[](b.length);
}

double[][] zeros(int rows, int cols) {
    auto m = new double[][](rows, cols);
    foreach (ref row; m)
        row[] = 0.0;
    return m;
}
