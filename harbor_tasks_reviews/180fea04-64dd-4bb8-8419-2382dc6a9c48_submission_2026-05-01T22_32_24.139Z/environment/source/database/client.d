module database.client;

import std.process;
import std.json;

struct LiteDbClient {
    string projectPath;
    string dbPath;

    JSONValue exportCollection(string collection) {
        auto result = executeShell(
            "dotnet run --project " ~ projectPath ~ " -- export " ~ collection
        );
        if (result.status != 0)
            throw new Exception("export failed: " ~ result.output);
        return parseJSON(result.output);
    }

    JSONValue queryById(string collection, string id) {
        auto result = executeShell(
            "dotnet run --project " ~ projectPath ~ " -- query " ~ collection ~ " " ~ id
        );
        if (result.status != 0)
            throw new Exception("query failed: " ~ result.output);
        return parseJSON(result.output);
    }
}
