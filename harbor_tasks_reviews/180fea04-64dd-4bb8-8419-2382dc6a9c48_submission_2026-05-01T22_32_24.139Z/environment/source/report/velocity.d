module report.velocity;

struct HighVelocityPipe {
    string id;
    double velocityMs;
}

HighVelocityPipe[] findHighVelocityPipes(double[] velocities, string[] ids, double threshold) {
    HighVelocityPipe[] result;
    for (int i = 0; i < cast(int) velocities.length; i++) {
        if (velocities[i] > threshold) {
            result ~= HighVelocityPipe(ids[i], velocities[i]);
        }
    }
    return result;
}
