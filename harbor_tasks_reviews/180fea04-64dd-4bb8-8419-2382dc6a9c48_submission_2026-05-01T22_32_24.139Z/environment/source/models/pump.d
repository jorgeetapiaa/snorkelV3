module models.pump;

import models.types;

struct PumpCurvePoint {
    double flow;
    double head;
}

struct Pump {
    PipeId id;
    NodeId fromNode;
    NodeId toNode;
    PumpCurvePoint[] curve;
}
