using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace JwsAudit.Core;

public static class AuditHash
{
    private static readonly JsonSerializerOptions Options = new()
    {
        WriteIndented = true,
        DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull,
    };

    public static string Compute(string tenantId, List<ExportKeyRow> keys, List<ExportSignRow> signs, ExportStats stats)
    {
        var payload = new HashPayload
        {
            TenantId = tenantId,
            Keys = keys,
            Signatures = signs,
            Stats = stats,
        };
        var json = JsonSerializer.Serialize(payload, Options) + "\n";
        var digest = SHA256.HashData(Encoding.UTF8.GetBytes(json));
        return Convert.ToHexString(digest).ToLowerInvariant();
    }

    private sealed class HashPayload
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
    }
}
