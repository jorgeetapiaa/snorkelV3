using System.Text;
using System.Text.Json;

namespace JwsAudit.Core;

public static class CanonicalJson
{
    public static byte[] CanonicalBytes(JsonElement root, bool excludeLineCrc = true)
    {
        using var stream = new MemoryStream();
        using var writer = new Utf8JsonWriter(stream);
        WriteElement(writer, root, excludeLineCrc);
        writer.Flush();
        return stream.ToArray();
    }

    private static void WriteElement(Utf8JsonWriter writer, JsonElement element, bool excludeLineCrc)
    {
        switch (element.ValueKind)
        {
            case JsonValueKind.Object:
                writer.WriteStartObject();
                foreach (var prop in element.EnumerateObject().OrderBy(p => p.Name, StringComparer.Ordinal))
                {
                    if (excludeLineCrc && prop.Name == "line_crc")
                    {
                        continue;
                    }

                    writer.WritePropertyName(prop.Name);
                    WriteElement(writer, prop.Value, excludeLineCrc);
                }

                writer.WriteEndObject();
                break;
            case JsonValueKind.Array:
                writer.WriteStartArray();
                foreach (var item in element.EnumerateArray())
                {
                    WriteElement(writer, item, excludeLineCrc);
                }

                writer.WriteEndArray();
                break;
            default:
                element.WriteTo(writer);
                break;
        }
    }
}
