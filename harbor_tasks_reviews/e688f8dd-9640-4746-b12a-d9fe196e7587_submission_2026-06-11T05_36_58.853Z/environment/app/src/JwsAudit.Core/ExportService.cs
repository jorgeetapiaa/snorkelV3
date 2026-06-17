using System.Text.Json;
using System.Text.Json.Serialization;

namespace JwsAudit.Core;

public sealed class ExportService
{
    private static readonly JsonSerializerOptions WriteOptions = new()
    {
        WriteIndented = true,
        DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull,
    };

    public void Export(string dbPath, string tenantId, string outPath, string profilePath, string migrationsDir)
    {
        _ = ProfileLoader.Load(profilePath);
        using var store = new Store(dbPath);
        store.ApplyMigrations(migrationsDir);

        if (store.CountKeys(tenantId) == 0)
        {
            throw new InvalidOperationException($"no data for tenant {tenantId}");
        }

        var dbKeys = store.LoadKeys(tenantId);
        var keys = dbKeys
            .Select(k => new ExportKeyRow
            {
                Kid = k.Kid,
                Alg = k.Alg,
                EffectiveAtSec = k.EffectiveAtSec,
                NotAfterSec = k.NotAfterSec,
            })
            .OrderBy(k => k.EffectiveAtSec)
            .ThenBy(k => k.Kid, StringComparer.Ordinal)
            .ToList();

        var signs = store.LoadSigns(tenantId)
            .OrderBy(s => s.IssuedAtSec)
            .ToList();
        var stats = new ExportStats
        {
            KeyCount = keys.Count,
            SignatureCount = signs.Count,
            NonceReuseCount = signs.Count(s => s.NonceReused),
            DuplicateEventsSkipped = 0,
        };

        var auditHash = AuditHash.Compute(tenantId, keys, signs, stats);
        var doc = new ExportDocument
        {
            TenantId = tenantId,
            Keys = keys,
            Signatures = signs,
            Stats = stats,
            AuditHash = auditHash,
        };

        var json = JsonSerializer.Serialize(doc, WriteOptions) + "\n";
        Directory.CreateDirectory(Path.GetDirectoryName(outPath) ?? ".");
        File.WriteAllText(outPath, json);
    }
}

public sealed class ExportDocument
{
    [JsonPropertyName("tenant_id")]
    [JsonPropertyOrder(1)]
    public required string TenantId { get; init; }

    [JsonPropertyName("keys")]
    [JsonPropertyOrder(2)]
    public required List<ExportKeyRow> Keys { get; init; }

    [JsonPropertyName("signatures")]
    [JsonPropertyOrder(3)]
    public required List<ExportSignRow> Signatures { get; init; }

    [JsonPropertyName("stats")]
    [JsonPropertyOrder(4)]
    public required ExportStats Stats { get; init; }

    [JsonPropertyName("audit_hash")]
    [JsonPropertyOrder(5)]
    public required string AuditHash { get; init; }
}
