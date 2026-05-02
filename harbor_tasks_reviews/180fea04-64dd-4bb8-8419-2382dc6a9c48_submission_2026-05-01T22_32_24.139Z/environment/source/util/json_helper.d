module util.json_helper;

import std.json;

double jsonDouble(JSONValue v) {
    if (v.type == JSONType.float_) return v.floating;
    if (v.type == JSONType.integer) return cast(double) v.integer;
    if (v.type == JSONType.uinteger) return cast(double) v.uinteger;
    return 0.0;
}

string jsonString(JSONValue v) {
    return v.str;
}
