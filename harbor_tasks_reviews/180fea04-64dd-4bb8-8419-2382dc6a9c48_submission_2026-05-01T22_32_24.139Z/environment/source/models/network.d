module models.network;

import models.junction;
import models.pipe;
import models.reservoir;
import models.pump;
import models.tank;
import models.material;

struct PipeResult {
    string id;
    double flowM3s;
    double velocityMs;
    double headlossM;
}

struct PumpResult {
    string id;
    double flowM3s;
    double headGainM;
}

struct JunctionResult {
    string id;
    double headM;
    double pressureM;
}

struct Network {
    Junction[] junctions;
    Pipe[] pipes;
    Reservoir[] reservoirs;
    Pump[] pumps;
    Tank[] tanks;
    Material[string] materials;
}
