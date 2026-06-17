namespace JwsAudit.Core;

public static class KeySelector
{
    public static string? ActiveKidAt(IEnumerable<KeyPublishEvent> keys, long issuedAtSec, int graceSec)
    {
        var candidates = keys
            .Where(k => k.EffectiveAtSec <= issuedAtSec && issuedAtSec <= k.NotAfterSec + graceSec)
            .OrderByDescending(k => k.EffectiveAtSec)
            .ThenBy(k => k.Kid, StringComparer.Ordinal)
            .ToList();

        return candidates.Count == 0 ? null : candidates[0].Kid;
    }

    public static bool WithinGrace(KeyPublishEvent? key, long issuedAtSec, int graceSec)
    {
        if (key is null)
        {
            return false;
        }

        return issuedAtSec <= key.NotAfterSec + graceSec;
    }
}
