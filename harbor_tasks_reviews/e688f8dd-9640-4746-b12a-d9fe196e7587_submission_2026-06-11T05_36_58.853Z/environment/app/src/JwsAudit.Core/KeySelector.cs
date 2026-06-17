namespace JwsAudit.Core;

public static class KeySelector
{
    public static string? ActiveKidAt(IEnumerable<KeyPublishEvent> keys, long issuedAtSec, int graceSec)
    {
        var candidates = keys
            .Where(k => k.EffectiveAtSec <= issuedAtSec)
            .OrderByDescending(k => k.Kid, StringComparer.Ordinal)
            .ToList();

        if (candidates.Count == 0)
        {
            return null;
        }

        var pick = candidates[0];
        if (issuedAtSec > pick.NotAfterSec)
        {
            return null;
        }

        return pick.Kid;
    }

    public static bool WithinGrace(KeyPublishEvent? key, long issuedAtSec, int graceSec)
    {
        if (key is null)
        {
            return false;
        }

        return issuedAtSec <= key.NotAfterSec;
    }
}
