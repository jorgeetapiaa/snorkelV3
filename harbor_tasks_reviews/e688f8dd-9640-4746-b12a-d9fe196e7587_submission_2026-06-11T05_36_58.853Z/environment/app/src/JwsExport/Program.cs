using JwsAudit.Core;

var db = GetArg("--db") ?? "/app/data/jws.db";
var tenantId = GetArg("--tenant-id") ?? throw new ArgumentException("--tenant-id required");
var outPath = GetArg("--out") ?? "/app/output/jws-rotation-audit.json";
var profile = GetArg("--profile") ?? "/app/config/jws-profile.json";
var migrations = GetArg("--migrations") ?? "/app/migrations";

try
{
    new ExportService().Export(db, tenantId, outPath, profile, migrations);
    return 0;
}
catch (Exception ex)
{
    Console.Error.WriteLine(ex.Message);
    return 1;
}

static string? GetArg(string name)
{
    var args = Environment.GetCommandLineArgs();
    for (var i = 0; i < args.Length - 1; i++)
    {
        if (args[i] == name)
        {
            return args[i + 1];
        }
    }

    return null;
}
