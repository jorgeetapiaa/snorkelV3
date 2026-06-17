namespace JwsAudit.Core;

public static class SignEvaluator
{
    public static StoredSignRow Evaluate(
        SignRecordEvent sign,
        List<KeyPublishEvent> keys,
        JwsProfile profile,
        HashSet<string> seenNoncesInRun)
    {
        var scopeOk = SigningInput.ScopeOk(sign.ProtectedB64, sign.PayloadB64, sign.SignatureB64);
        var activeKid = KeySelector.ActiveKidAt(keys, sign.IssuedAtSec, profile.ExpiryGraceSec);
        var kidCorrect = activeKid is not null && sign.KidUsed == activeKid;
        var keyRow = keys.FirstOrDefault(k => k.Kid == sign.KidUsed);
        var withinGrace = KeySelector.WithinGrace(keyRow, sign.IssuedAtSec, profile.ExpiryGraceSec);
        var nonceReused = !seenNoncesInRun.Add(sign.Nonce);

        return new StoredSignRow(
            sign.EventSeq,
            sign.KidUsed,
            sign.Nonce,
            sign.IssuedAtSec,
            scopeOk,
            kidCorrect,
            withinGrace,
            nonceReused);
    }
}
