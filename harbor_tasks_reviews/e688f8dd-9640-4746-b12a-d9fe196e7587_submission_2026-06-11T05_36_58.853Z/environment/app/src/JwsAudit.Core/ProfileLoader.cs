using System.Text.Json;

namespace JwsAudit.Core;

public static class ProfileLoader
{
    public static JwsProfile Load(string path)
    {
        var json = File.ReadAllText(path);
        using var doc = JsonDocument.Parse(json);
        var root = doc.RootElement;
        var grace = root.TryGetProperty("expiry_grace_sec", out var g) ? g.GetInt32() : 300;
        var alg = root.TryGetProperty("default_alg", out var a) ? a.GetString() ?? "RS256" : "RS256";
        return new JwsProfile(grace, alg);
    }
}
