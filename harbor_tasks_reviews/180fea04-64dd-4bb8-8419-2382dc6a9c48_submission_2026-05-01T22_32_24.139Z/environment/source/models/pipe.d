module models.pipe;

import models.types;

struct Pipe {
    PipeId id;
    NodeId fromNode;
    NodeId toNode;
    double diameter;
    double length;
    MaterialName material;
}
