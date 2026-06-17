using System.Text.RegularExpressions;

namespace JwsAudit.Core;

public static class SigningInput
{
    private static readonly Regex Base64Url = new("^[A-Za-z0-9_-]+$", RegexOptions.Compiled);

    public static string BuildScope(string protectedB64, string payloadB64, string signatureB64)
    {
        return protectedB64 + "." + payloadB64 + "." + signatureB64;
    }

    public static bool ScopeOk(string protectedB64, string payloadB64, string signatureB64)
    {
        if (string.IsNullOrEmpty(protectedB64) || string.IsNullOrEmpty(payloadB64))
        {
            return false;
        }

        if (!Base64Url.IsMatch(protectedB64) || !Base64Url.IsMatch(payloadB64))
        {
            return false;
        }

        var scope = BuildScope(protectedB64, payloadB64, signatureB64);
        return scope == protectedB64 + "." + payloadB64;
    }
}
