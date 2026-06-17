using System.Security.Cryptography;

namespace JwsAudit.Core;

public sealed class IngestService
{
    public void Ingest(string dbPath, string eventsPath, string profilePath, string migrationsDir)
    {
        var profile = ProfileLoader.Load(profilePath);
        var parsed = Parser.ParseEvents(eventsPath);
        var tenantId = parsed[0].TenantId;
        var batchId = parsed[0].BatchId;

        foreach (var item in parsed)
        {
            if (item.TenantId != tenantId)
            {
                throw new InvalidDataException("mixed tenant_id in file");
            }
        }

        var bytes = File.ReadAllBytes(eventsPath);
        var fileHash = Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();

        using var store = new Store(dbPath);
        store.ApplyMigrations(migrationsDir);

        var keys = new List<KeyPublishEvent>();
        var seenNonces = new HashSet<string>(StringComparer.Ordinal);

        foreach (var item in parsed)
        {
            if (item.Body is KeyPublishEvent key)
            {
                keys.Add(key);
                store.InsertKey(key);
            }
            else if (item.Body is SignRecordEvent sign)
            {
                var evaluated = SignEvaluator.Evaluate(sign, keys, profile, seenNonces);
                store.InsertSign(sign, evaluated);
            }
        }

        store.RecordIngestFile(fileHash, batchId, tenantId);
    }
}
