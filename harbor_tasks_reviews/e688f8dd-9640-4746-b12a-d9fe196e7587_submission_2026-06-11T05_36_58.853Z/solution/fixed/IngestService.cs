using System.Security.Cryptography;

namespace JwsAudit.Core;

public sealed class IngestService
{
    public void Ingest(string dbPath, string eventsPath, string profilePath, string migrationsDir)
    {
        var profile = ProfileLoader.Load(profilePath);
        var parsed = Parser.ParseEvents(eventsPath).OrderBy(p => p.EventSeq).ToList();
        var tenantId = parsed[0].TenantId;
        var batchId = parsed[0].BatchId;

        foreach (var item in parsed)
        {
            if (item.TenantId != tenantId)
            {
                throw new InvalidDataException("mixed tenant_id in file");
            }

            if (item.BatchId != batchId)
            {
                throw new InvalidDataException("mixed batch_id in file");
            }
        }

        var seqs = parsed.Select(p => p.EventSeq).ToList();
        if (seqs.Count != seqs.Distinct().Count())
        {
            throw new InvalidDataException("duplicate event_seq");
        }

        var bytes = File.ReadAllBytes(eventsPath);
        var fileHash = Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();

        using var store = new Store(dbPath);
        store.ApplyMigrations(migrationsDir);

        if (store.HasFileHash(fileHash))
        {
            return;
        }

        using var tx = store.BeginTransaction();
        try
        {
            var keys = store.LoadKeys(tenantId);
            var seenNonces = store.ExistingNonces(tenantId);

            foreach (var item in parsed)
            {
                if (item.Body is KeyPublishEvent key)
                {
                    keys.RemoveAll(k => k.Kid == key.Kid);
                    keys.Add(key);
                    store.UpsertKey(key, tx);
                }
                else if (item.Body is SignRecordEvent sign)
                {
                    var evaluated = SignEvaluator.Evaluate(sign, keys, profile, seenNonces);
                    store.InsertSign(sign, evaluated, tx);
                }
            }

            store.RecordIngestFile(fileHash, batchId, tenantId, tx);
            tx.Commit();
        }
        catch
        {
            tx.Rollback();
            throw;
        }
    }
}
