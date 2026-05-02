module models.tank;

import models.types;

struct Tank {
    NodeId id;
    double elevation;
    double minLevel;
    double maxLevel;
    double initLevel;
    double diameter;
}
