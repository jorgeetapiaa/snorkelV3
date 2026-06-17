namespace JwsAudit.Core;

public sealed record JwsProfile(int ExpiryGraceSec, string DefaultAlg);

public sealed record KeyPublishEvent(
    string TenantId,
    string BatchId,
    int EventSeq,
    string Kid,
    string Alg,
    long EffectiveAtSec,
    long NotAfterSec);

public sealed record SignRecordEvent(
    string TenantId,
    string BatchId,
    int EventSeq,
    string KidUsed,
    string ProtectedB64,
    string PayloadB64,
    string SignatureB64,
    string Nonce,
    long IssuedAtSec);

public sealed record StoredSignRow(
    int EventSeq,
    string KidUsed,
    string Nonce,
    long IssuedAtSec,
    bool SigningInputScopeOk,
    bool KidActiveCorrect,
    bool WithinCertGrace,
    bool NonceReused);

public sealed class ExportKeyRow
{
    [System.Text.Json.Serialization.JsonPropertyName("kid")]
    [System.Text.Json.Serialization.JsonPropertyOrder(1)]
    public required string Kid { get; init; }

    [System.Text.Json.Serialization.JsonPropertyName("alg")]
    [System.Text.Json.Serialization.JsonPropertyOrder(2)]
    public required string Alg { get; init; }

    [System.Text.Json.Serialization.JsonPropertyName("effective_at_sec")]
    [System.Text.Json.Serialization.JsonPropertyOrder(3)]
    public long EffectiveAtSec { get; init; }

    [System.Text.Json.Serialization.JsonPropertyName("not_after_sec")]
    [System.Text.Json.Serialization.JsonPropertyOrder(4)]
    public long NotAfterSec { get; init; }
}

public sealed class ExportSignRow
{
    [System.Text.Json.Serialization.JsonPropertyName("event_seq")]
    [System.Text.Json.Serialization.JsonPropertyOrder(1)]
    public int EventSeq { get; init; }

    [System.Text.Json.Serialization.JsonPropertyName("kid_used")]
    [System.Text.Json.Serialization.JsonPropertyOrder(2)]
    public required string KidUsed { get; init; }

    [System.Text.Json.Serialization.JsonPropertyName("nonce")]
    [System.Text.Json.Serialization.JsonPropertyOrder(3)]
    public required string Nonce { get; init; }

    [System.Text.Json.Serialization.JsonPropertyName("issued_at_sec")]
    [System.Text.Json.Serialization.JsonPropertyOrder(4)]
    public long IssuedAtSec { get; init; }

    [System.Text.Json.Serialization.JsonPropertyName("signing_input_scope_ok")]
    [System.Text.Json.Serialization.JsonPropertyOrder(5)]
    public bool SigningInputScopeOk { get; init; }

    [System.Text.Json.Serialization.JsonPropertyName("kid_active_correct")]
    [System.Text.Json.Serialization.JsonPropertyOrder(6)]
    public bool KidActiveCorrect { get; init; }

    [System.Text.Json.Serialization.JsonPropertyName("within_cert_grace")]
    [System.Text.Json.Serialization.JsonPropertyOrder(7)]
    public bool WithinCertGrace { get; init; }

    [System.Text.Json.Serialization.JsonPropertyName("nonce_reused")]
    [System.Text.Json.Serialization.JsonPropertyOrder(8)]
    public bool NonceReused { get; init; }
}

public sealed class ExportStats
{
    [System.Text.Json.Serialization.JsonPropertyName("key_count")]
    [System.Text.Json.Serialization.JsonPropertyOrder(1)]
    public int KeyCount { get; init; }

    [System.Text.Json.Serialization.JsonPropertyName("signature_count")]
    [System.Text.Json.Serialization.JsonPropertyOrder(2)]
    public int SignatureCount { get; init; }

    [System.Text.Json.Serialization.JsonPropertyName("nonce_reuse_count")]
    [System.Text.Json.Serialization.JsonPropertyOrder(3)]
    public int NonceReuseCount { get; init; }

    [System.Text.Json.Serialization.JsonPropertyName("duplicate_events_skipped")]
    [System.Text.Json.Serialization.JsonPropertyOrder(4)]
    public int DuplicateEventsSkipped { get; init; }
}
