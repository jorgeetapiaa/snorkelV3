using System.Text.Json;

namespace JwsAudit.Core;

public static class Parser
{
    public static List<ParsedEvent> ParseEvents(string path)
    {
        var events = new List<ParsedEvent>();
        foreach (var line in File.ReadLines(path))
        {
            if (string.IsNullOrWhiteSpace(line))
            {
                continue;
            }

            using var doc = JsonDocument.Parse(line);
            var root = doc.RootElement;
            if (!root.TryGetProperty("line_crc", out var crcProp))
            {
                throw new InvalidDataException("missing line_crc");
            }

            var expected = Crc16.FormatHex(Crc16.CcittFalse(CanonicalJson.CanonicalBytes(root)));
            var actual = crcProp.GetString() ?? string.Empty;
            if (!string.Equals(expected, actual, StringComparison.OrdinalIgnoreCase))
            {
                throw new InvalidDataException($"line_crc mismatch expected {expected} got {actual}");
            }

            var eventType = root.GetProperty("event_type").GetString()
                ?? throw new InvalidDataException("missing event_type");
            var tenantId = root.GetProperty("tenant_id").GetString()
                ?? throw new InvalidDataException("missing tenant_id");
            var batchId = root.GetProperty("batch_id").GetString()
                ?? throw new InvalidDataException("missing batch_id");
            var eventSeq = root.GetProperty("event_seq").GetInt32();

            if (eventType == "KEY_PUBLISH")
            {
                events.Add(new ParsedEvent(
                    tenantId,
                    batchId,
                    eventSeq,
                    new KeyPublishEvent(
                        tenantId,
                        batchId,
                        eventSeq,
                        root.GetProperty("kid").GetString()!,
                        root.GetProperty("alg").GetString()!,
                        root.GetProperty("effective_at_sec").GetInt64(),
                        root.GetProperty("not_after_sec").GetInt64())));
            }
            else if (eventType == "SIGN_RECORD")
            {
                events.Add(new ParsedEvent(
                    tenantId,
                    batchId,
                    eventSeq,
                    new SignRecordEvent(
                        tenantId,
                        batchId,
                        eventSeq,
                        root.GetProperty("kid_used").GetString()!,
                        root.GetProperty("protected_b64").GetString()!,
                        root.GetProperty("payload_b64").GetString()!,
                        root.GetProperty("signature_b64").GetString()!,
                        root.GetProperty("nonce").GetString()!,
                        root.GetProperty("issued_at_sec").GetInt64())));
            }
            else
            {
                throw new InvalidDataException($"unknown event_type {eventType}");
            }
        }

        if (events.Count == 0)
        {
            throw new InvalidDataException("empty event file");
        }

        return events;
    }
}

public sealed record ParsedEvent(string TenantId, string BatchId, int EventSeq, object Body);
