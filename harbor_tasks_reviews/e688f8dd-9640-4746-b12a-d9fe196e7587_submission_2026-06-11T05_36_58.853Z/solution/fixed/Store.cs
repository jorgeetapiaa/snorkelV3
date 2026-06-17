using Microsoft.Data.Sqlite;

namespace JwsAudit.Core;

public sealed class Store : IDisposable
{
    private readonly SqliteConnection _conn;

    public Store(string dbPath)
    {
        var builder = new SqliteConnectionStringBuilder { DataSource = dbPath };
        _conn = new SqliteConnection(builder.ConnectionString);
        _conn.Open();
    }

    public void ApplyMigrations(string migrationsDir)
    {
        foreach (var file in Directory.GetFiles(migrationsDir, "*.sql").OrderBy(f => f))
        {
            using var cmd = _conn.CreateCommand();
            cmd.CommandText = File.ReadAllText(file);
            cmd.ExecuteNonQuery();
        }
    }

    public SqliteTransaction BeginTransaction() => _conn.BeginTransaction();

    public bool HasFileHash(string fileHash)
    {
        using var cmd = _conn.CreateCommand();
        cmd.CommandText = "SELECT 1 FROM ingest_files WHERE file_hash = $h LIMIT 1";
        cmd.Parameters.AddWithValue("$h", fileHash);
        return cmd.ExecuteScalar() is not null;
    }

    public HashSet<string> ExistingNonces(string tenantId)
    {
        var set = new HashSet<string>(StringComparer.Ordinal);
        using var cmd = _conn.CreateCommand();
        cmd.CommandText = "SELECT nonce FROM sign_rows WHERE tenant_id = $t";
        cmd.Parameters.AddWithValue("$t", tenantId);
        using var reader = cmd.ExecuteReader();
        while (reader.Read())
        {
            set.Add(reader.GetString(0));
        }

        return set;
    }

    public List<KeyPublishEvent> LoadKeys(string tenantId)
    {
        var rows = new List<KeyPublishEvent>();
        using var cmd = _conn.CreateCommand();
        cmd.CommandText = """
            SELECT kid, alg, effective_at_sec, not_after_sec, batch_id, event_seq
            FROM key_rows WHERE tenant_id = $t
            ORDER BY effective_at_sec ASC, kid ASC
            """;
        cmd.Parameters.AddWithValue("$t", tenantId);
        using var reader = cmd.ExecuteReader();
        while (reader.Read())
        {
            rows.Add(new KeyPublishEvent(
                tenantId,
                reader.GetString(4),
                reader.GetInt32(5),
                reader.GetString(0),
                reader.GetString(1),
                reader.GetInt64(2),
                reader.GetInt64(3)));
        }

        return rows;
    }

    public void InsertKey(KeyPublishEvent key, SqliteTransaction? tx = null)
    {
        UpsertKey(key, tx);
    }

    public void UpsertKey(KeyPublishEvent key, SqliteTransaction? tx = null)
    {
        using var cmd = _conn.CreateCommand();
        if (tx is not null)
        {
            cmd.Transaction = tx;
        }

        cmd.CommandText = """
            INSERT INTO key_rows (tenant_id, batch_id, event_seq, kid, alg, effective_at_sec, not_after_sec)
            VALUES ($t, $b, $s, $k, $a, $e, $n)
            ON CONFLICT(tenant_id, kid) DO UPDATE SET
              batch_id = excluded.batch_id,
              event_seq = excluded.event_seq,
              alg = excluded.alg,
              effective_at_sec = excluded.effective_at_sec,
              not_after_sec = excluded.not_after_sec
            """;
        cmd.Parameters.AddWithValue("$t", key.TenantId);
        cmd.Parameters.AddWithValue("$b", key.BatchId);
        cmd.Parameters.AddWithValue("$s", key.EventSeq);
        cmd.Parameters.AddWithValue("$k", key.Kid);
        cmd.Parameters.AddWithValue("$a", key.Alg);
        cmd.Parameters.AddWithValue("$e", key.EffectiveAtSec);
        cmd.Parameters.AddWithValue("$n", key.NotAfterSec);
        cmd.ExecuteNonQuery();
    }

    public void InsertSign(
        SignRecordEvent sign,
        StoredSignRow evaluated,
        SqliteTransaction? tx = null)
    {
        using var cmd = _conn.CreateCommand();
        if (tx is not null)
        {
            cmd.Transaction = tx;
        }

        cmd.CommandText = """
            INSERT INTO sign_rows (
              tenant_id, batch_id, event_seq, kid_used, protected_b64, payload_b64,
              signature_b64, nonce, issued_at_sec, signing_input_scope_ok, kid_active_correct,
              within_cert_grace, nonce_reused
            ) VALUES (
              $t, $b, $s, $ku, $pb, $pl, $sb, $n, $i, $scope, $kid, $grace, $reuse
            )
            """;
        cmd.Parameters.AddWithValue("$t", sign.TenantId);
        cmd.Parameters.AddWithValue("$b", sign.BatchId);
        cmd.Parameters.AddWithValue("$s", sign.EventSeq);
        cmd.Parameters.AddWithValue("$ku", sign.KidUsed);
        cmd.Parameters.AddWithValue("$pb", sign.ProtectedB64);
        cmd.Parameters.AddWithValue("$pl", sign.PayloadB64);
        cmd.Parameters.AddWithValue("$sb", sign.SignatureB64);
        cmd.Parameters.AddWithValue("$n", sign.Nonce);
        cmd.Parameters.AddWithValue("$i", sign.IssuedAtSec);
        cmd.Parameters.AddWithValue("$scope", evaluated.SigningInputScopeOk ? 1 : 0);
        cmd.Parameters.AddWithValue("$kid", evaluated.KidActiveCorrect ? 1 : 0);
        cmd.Parameters.AddWithValue("$grace", evaluated.WithinCertGrace ? 1 : 0);
        cmd.Parameters.AddWithValue("$reuse", evaluated.NonceReused ? 1 : 0);
        cmd.ExecuteNonQuery();
    }

    public void RecordIngestFile(string fileHash, string batchId, string tenantId, SqliteTransaction? tx = null)
    {
        using var cmd = _conn.CreateCommand();
        if (tx is not null)
        {
            cmd.Transaction = tx;
        }

        cmd.CommandText = """
            INSERT INTO ingest_files (file_hash, batch_id, tenant_id, ingested_at, duplicate_events_skipped)
            VALUES ($h, $b, $t, $now, 0)
            """;
        cmd.Parameters.AddWithValue("$h", fileHash);
        cmd.Parameters.AddWithValue("$b", batchId);
        cmd.Parameters.AddWithValue("$t", tenantId);
        cmd.Parameters.AddWithValue("$now", DateTimeOffset.UtcNow.ToUnixTimeSeconds());
        cmd.ExecuteNonQuery();
    }

    public List<ExportSignRow> LoadSigns(string tenantId)
    {
        var rows = new List<ExportSignRow>();
        using var cmd = _conn.CreateCommand();
        cmd.CommandText = """
            SELECT event_seq, kid_used, nonce, issued_at_sec, signing_input_scope_ok,
                   kid_active_correct, within_cert_grace, nonce_reused
            FROM sign_rows WHERE tenant_id = $t ORDER BY event_seq ASC
            """;
        cmd.Parameters.AddWithValue("$t", tenantId);
        using var reader = cmd.ExecuteReader();
        while (reader.Read())
        {
            rows.Add(new ExportSignRow
            {
                EventSeq = reader.GetInt32(0),
                KidUsed = reader.GetString(1),
                Nonce = reader.GetString(2),
                IssuedAtSec = reader.GetInt64(3),
                SigningInputScopeOk = reader.GetInt32(4) == 1,
                KidActiveCorrect = reader.GetInt32(5) == 1,
                WithinCertGrace = reader.GetInt32(6) == 1,
                NonceReused = reader.GetInt32(7) == 1,
            });
        }

        return rows;
    }

    public int CountKeys(string tenantId)
    {
        using var cmd = _conn.CreateCommand();
        cmd.CommandText = "SELECT COUNT(*) FROM key_rows WHERE tenant_id = $t";
        cmd.Parameters.AddWithValue("$t", tenantId);
        return Convert.ToInt32(cmd.ExecuteScalar());
    }

    public void Dispose() => _conn.Dispose();
}
