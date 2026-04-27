"""Tests for the LSM storage engine HTTP API."""

import pytest
import requests

BASE = "http://localhost:3000"


def reset_db():
    """Reset the database to a clean state."""
    r = requests.post(f"{BASE}/admin/reset")
    assert r.status_code == 200


@pytest.fixture(autouse=True)
def clean_state():
    """Ensure clean state before each test."""
    reset_db()
    yield


# ─── Basic CRUD ──────────────────────────────────────────────────────────────

def test_put_returns_ok_and_sequence():
    """PUT /keys/:key returns ok:true and a sequence number."""
    r = requests.put(f"{BASE}/keys/hello", json={"value": "world"})
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert isinstance(body["sequence"], int)
    assert body["sequence"] > 0


def test_get_returns_key_value_sequence():
    """GET /keys/:key returns key, value, and sequence."""
    requests.put(f"{BASE}/keys/foo", json={"value": "bar"})
    r = requests.get(f"{BASE}/keys/foo")
    assert r.status_code == 200
    body = r.json()
    assert body["key"] == "foo"
    assert body["value"] == "bar"
    assert isinstance(body["sequence"], int)


def test_get_nonexistent_returns_404():
    """GET /keys/:key for missing key returns 404 key_not_found."""
    r = requests.get(f"{BASE}/keys/doesnotexist")
    assert r.status_code == 404
    assert r.json()["error"] == "key_not_found"


def test_delete_returns_ok_and_sequence():
    """DELETE /keys/:key returns ok:true and sequence number."""
    requests.put(f"{BASE}/keys/mykey", json={"value": "myval"})
    r = requests.delete(f"{BASE}/keys/mykey")
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert isinstance(body["sequence"], int)


def test_delete_nonexistent_returns_404():
    """DELETE /keys/:key for missing key returns 404 key_not_found."""
    r = requests.delete(f"{BASE}/keys/nope")
    assert r.status_code == 404
    assert r.json()["error"] == "key_not_found"


def test_get_deleted_key_returns_404():
    """GET after DELETE returns 404 key_not_found."""
    requests.put(f"{BASE}/keys/gone", json={"value": "present"})
    requests.delete(f"{BASE}/keys/gone")
    r = requests.get(f"{BASE}/keys/gone")
    assert r.status_code == 404
    assert r.json()["error"] == "key_not_found"


def test_put_overwrites_previous_value():
    """Second PUT to same key updates the value."""
    requests.put(f"{BASE}/keys/over", json={"value": "v1"})
    requests.put(f"{BASE}/keys/over", json={"value": "v2"})
    r = requests.get(f"{BASE}/keys/over")
    assert r.status_code == 200
    assert r.json()["value"] == "v2"


def test_sequence_numbers_strictly_increasing():
    """Each write produces a higher sequence number than the previous."""
    r1 = requests.put(f"{BASE}/keys/seq1", json={"value": "a"})
    r2 = requests.put(f"{BASE}/keys/seq2", json={"value": "b"})
    r3 = requests.put(f"{BASE}/keys/seq3", json={"value": "c"})
    s1 = r1.json()["sequence"]
    s2 = r2.json()["sequence"]
    s3 = r3.json()["sequence"]
    assert s1 < s2 < s3


def test_get_sequence_matches_latest_put():
    """GET returns the sequence from the latest PUT."""
    r_put = requests.put(f"{BASE}/keys/seqcheck", json={"value": "x"})
    seq_put = r_put.json()["sequence"]
    r_get = requests.get(f"{BASE}/keys/seqcheck")
    assert r_get.json()["sequence"] == seq_put


def test_key_with_spaces_and_unicode():
    """Keys and values with unicode content round-trip correctly."""
    key = "café"
    val = "日本語テスト"
    requests.put(f"{BASE}/keys/{key}", json={"value": val})
    r = requests.get(f"{BASE}/keys/{key}")
    assert r.status_code == 200
    assert r.json()["value"] == val


def test_put_missing_value_field_returns_400():
    """PUT with no value field in body returns 400 invalid_value."""
    r = requests.put(f"{BASE}/keys/k", json={"notvalue": "x"})
    assert r.status_code == 400
    assert r.json()["error"] == "invalid_value"


def test_put_value_not_string_returns_400():
    """PUT with numeric value returns 400 invalid_value."""
    r = requests.put(f"{BASE}/keys/k", json={"value": 42})
    assert r.status_code == 400
    assert r.json()["error"] == "invalid_value"


def test_put_value_null_returns_400():
    """PUT with null value returns 400 invalid_value."""
    r = requests.put(f"{BASE}/keys/k", json={"value": None})
    assert r.status_code == 400
    assert r.json()["error"] == "invalid_value"


def test_put_key_too_large_returns_400():
    """PUT with key > 1024 bytes returns 400 key_too_large."""
    big_key = "x" * 1025
    r = requests.put(f"{BASE}/keys/{big_key}", json={"value": "ok"})
    assert r.status_code == 400
    assert r.json()["error"] == "key_too_large"


def test_put_value_too_large_returns_400():
    """PUT with value > 65536 bytes returns 400 value_too_large."""
    big_val = "x" * 65537
    r = requests.put(f"{BASE}/keys/k", json={"value": big_val})
    assert r.status_code == 400
    assert r.json()["error"] == "value_too_large"


def test_put_value_at_max_boundary_succeeds():
    """PUT with value exactly 65536 bytes succeeds."""
    exact_val = "a" * 65536
    r = requests.put(f"{BASE}/keys/maxval", json={"value": exact_val})
    assert r.status_code == 200


def test_put_key_at_max_boundary_succeeds():
    """PUT with key exactly 1024 bytes succeeds."""
    exact_key = "k" * 1024
    r = requests.put(f"{BASE}/keys/{exact_key}", json={"value": "v"})
    assert r.status_code == 200


def test_write_delete_write_sees_second_write():
    """Write then delete then write again; GET shows second write."""
    requests.put(f"{BASE}/keys/cycle", json={"value": "first"})
    requests.delete(f"{BASE}/keys/cycle")
    requests.put(f"{BASE}/keys/cycle", json={"value": "second"})
    r = requests.get(f"{BASE}/keys/cycle")
    assert r.status_code == 200
    assert r.json()["value"] == "second"


def test_delete_sequence_higher_than_put():
    """DELETE sequence is higher than the preceding PUT sequence."""
    r_put = requests.put(f"{BASE}/keys/dseq", json={"value": "v"})
    r_del = requests.delete(f"{BASE}/keys/dseq")
    assert r_del.json()["sequence"] > r_put.json()["sequence"]


def test_put_empty_value_string_is_invalid():
    """PUT with empty string value returns 400 invalid_value."""
    r = requests.put(f"{BASE}/keys/ev", json={"value": ""})
    assert r.status_code == 400
    assert r.json()["error"] == "invalid_value"


# ─── Range Scans ─────────────────────────────────────────────────────────────

def test_scan_returns_all_entries_sorted():
    """GET /keys with no params returns all entries in lexicographic order."""
    for k, v in [("b", "2"), ("a", "1"), ("c", "3")]:
        requests.put(f"{BASE}/keys/{k}", json={"value": v})
    r = requests.get(f"{BASE}/keys")
    assert r.status_code == 200
    entries = r.json()["entries"]
    keys = [e["key"] for e in entries]
    assert keys == sorted(keys)
    assert set(keys) == {"a", "b", "c"}


def test_scan_start_inclusive():
    """GET /keys?start=b returns keys >= b."""
    for k in ["a", "b", "c", "d"]:
        requests.put(f"{BASE}/keys/{k}", json={"value": k})
    r = requests.get(f"{BASE}/keys", params={"start": "b"})
    keys = [e["key"] for e in r.json()["entries"]]
    assert "a" not in keys
    assert "b" in keys
    assert "c" in keys


def test_scan_end_exclusive():
    """GET /keys?end=c returns keys < c."""
    for k in ["a", "b", "c", "d"]:
        requests.put(f"{BASE}/keys/{k}", json={"value": k})
    r = requests.get(f"{BASE}/keys", params={"end": "c"})
    keys = [e["key"] for e in r.json()["entries"]]
    assert "c" not in keys
    assert "d" not in keys
    assert "a" in keys
    assert "b" in keys


def test_scan_limit_caps_results():
    """GET /keys?limit=2 returns at most 2 entries."""
    for i in range(10):
        requests.put(f"{BASE}/keys/lk{i:02d}", json={"value": str(i)})
    r = requests.get(f"{BASE}/keys", params={"limit": "2"})
    assert len(r.json()["entries"]) == 2


def test_scan_reverse_returns_descending_order():
    """GET /keys?reverse=true returns entries in reverse lexicographic order."""
    for k in ["a", "b", "c"]:
        requests.put(f"{BASE}/keys/{k}", json={"value": k})
    r = requests.get(f"{BASE}/keys", params={"reverse": "true"})
    keys = [e["key"] for e in r.json()["entries"]]
    assert keys == sorted(keys, reverse=True)


def test_scan_limit_too_large_returns_400():
    """GET /keys?limit=1001 returns 400 limit_too_large."""
    r = requests.get(f"{BASE}/keys", params={"limit": "1001"})
    assert r.status_code == 400
    assert r.json()["error"] == "limit_too_large"


def test_scan_limit_1000_ok():
    """GET /keys?limit=1000 is allowed."""
    r = requests.get(f"{BASE}/keys", params={"limit": "1000"})
    assert r.status_code == 200


def test_scan_excludes_deleted_keys():
    """Deleted keys do not appear in range scans."""
    requests.put(f"{BASE}/keys/del1", json={"value": "x"})
    requests.put(f"{BASE}/keys/del2", json={"value": "y"})
    requests.delete(f"{BASE}/keys/del1")
    r = requests.get(f"{BASE}/keys")
    keys = [e["key"] for e in r.json()["entries"]]
    assert "del1" not in keys
    assert "del2" in keys


def test_scan_start_equals_end_returns_empty():
    """GET /keys?start=x&end=x returns empty list."""
    requests.put(f"{BASE}/keys/x", json={"value": "v"})
    r = requests.get(f"{BASE}/keys", params={"start": "x", "end": "x"})
    assert r.json()["entries"] == []


def test_scan_only_start_returns_keys_gte():
    """GET /keys?start=m returns keys >= m."""
    for k in ["a", "m", "z"]:
        requests.put(f"{BASE}/keys/{k}", json={"value": k})
    r = requests.get(f"{BASE}/keys", params={"start": "m"})
    keys = [e["key"] for e in r.json()["entries"]]
    assert "a" not in keys
    assert "m" in keys
    assert "z" in keys


def test_scan_only_end_returns_keys_lt():
    """GET /keys?end=m returns keys < m."""
    for k in ["a", "m", "z"]:
        requests.put(f"{BASE}/keys/{k}", json={"value": k})
    r = requests.get(f"{BASE}/keys", params={"end": "m"})
    keys = [e["key"] for e in r.json()["entries"]]
    assert "a" in keys
    assert "m" not in keys
    assert "z" not in keys


def test_scan_default_limit_is_100():
    """GET /keys without limit param defaults to max 100 entries."""
    for i in range(110):
        requests.put(f"{BASE}/keys/many{i:03d}", json={"value": str(i)})
    r = requests.get(f"{BASE}/keys")
    assert len(r.json()["entries"]) == 100


def test_scan_entries_have_sequence():
    """Scan results include sequence field."""
    requests.put(f"{BASE}/keys/sq", json={"value": "v"})
    r = requests.get(f"{BASE}/keys")
    entries = r.json()["entries"]
    for e in entries:
        assert "sequence" in e
        assert isinstance(e["sequence"], int)


def test_scan_lexicographic_ordering():
    """String comparison: 10 < 9 lexicographically."""
    requests.put(f"{BASE}/keys/10", json={"value": "ten"})
    requests.put(f"{BASE}/keys/9", json={"value": "nine"})
    r = requests.get(f"{BASE}/keys")
    keys = [e["key"] for e in r.json()["entries"]]
    assert keys.index("10") < keys.index("9")


# ─── Prefix Scans ────────────────────────────────────────────────────────────

def test_prefix_scan_returns_matching_keys():
    """GET /keys/prefix/foo returns all keys starting with foo."""
    for k, v in [("foo1", "a"), ("foo2", "b"), ("bar1", "c"), ("foobar", "d")]:
        requests.put(f"{BASE}/keys/{k}", json={"value": v})
    r = requests.get(f"{BASE}/keys/prefix/foo")
    assert r.status_code == 200
    keys = [e["key"] for e in r.json()["entries"]]
    assert "bar1" not in keys
    assert "foo1" in keys
    assert "foo2" in keys
    assert "foobar" in keys


def test_prefix_scan_returns_sorted_order():
    """Prefix scan results are in lexicographic order."""
    for k in ["pfx_c", "pfx_a", "pfx_b"]:
        requests.put(f"{BASE}/keys/{k}", json={"value": k})
    r = requests.get(f"{BASE}/keys/prefix/pfx_")
    keys = [e["key"] for e in r.json()["entries"]]
    assert keys == sorted(keys)


def test_prefix_scan_reverse():
    """Prefix scan with reverse=true returns descending order."""
    for k in ["rev_a", "rev_b", "rev_c"]:
        requests.put(f"{BASE}/keys/{k}", json={"value": k})
    r = requests.get(f"{BASE}/keys/prefix/rev_", params={"reverse": "true"})
    keys = [e["key"] for e in r.json()["entries"]]
    assert keys == sorted(keys, reverse=True)


def test_prefix_scan_with_limit():
    """Prefix scan with limit caps results."""
    for i in range(5):
        requests.put(f"{BASE}/keys/lim_{i}", json={"value": str(i)})
    r = requests.get(f"{BASE}/keys/prefix/lim_", params={"limit": "2"})
    assert len(r.json()["entries"]) == 2


def test_prefix_scan_limit_too_large_returns_400():
    """Prefix scan limit > 1000 returns 400 limit_too_large."""
    r = requests.get(f"{BASE}/keys/prefix/x", params={"limit": "1001"})
    assert r.status_code == 400
    assert r.json().get("error") == "limit_too_large"


def test_prefix_scan_nonexistent_prefix_returns_empty():
    """Prefix scan for non-matching prefix returns empty entries."""
    requests.put(f"{BASE}/keys/abc", json={"value": "v"})
    r = requests.get(f"{BASE}/keys/prefix/xyz")
    assert r.json()["entries"] == []


def test_prefix_scan_does_not_include_prefix_boundary():
    """Prefix scan for 'fo' does not include key 'f' (less than prefix)."""
    requests.put(f"{BASE}/keys/f", json={"value": "v"})
    requests.put(f"{BASE}/keys/fo", json={"value": "v"})
    requests.put(f"{BASE}/keys/foo", json={"value": "v"})
    r = requests.get(f"{BASE}/keys/prefix/fo")
    keys = [e["key"] for e in r.json()["entries"]]
    assert "f" not in keys
    assert "fo" in keys
    assert "foo" in keys


# ─── Snapshots ───────────────────────────────────────────────────────────────

def test_create_snapshot_returns_id_and_sequence():
    """POST /snapshots returns id and sequence."""
    r = requests.post(f"{BASE}/snapshots")
    assert r.status_code == 200
    body = r.json()
    assert isinstance(body["id"], int)
    assert isinstance(body["sequence"], int)


def test_snapshot_isolates_read_from_later_writes():
    """GET with snapshot sees value at snapshot time, not later writes."""
    requests.put(f"{BASE}/keys/snap_key", json={"value": "before"})
    snap = requests.post(f"{BASE}/snapshots").json()
    requests.put(f"{BASE}/keys/snap_key", json={"value": "after"})

    r = requests.get(f"{BASE}/keys/snap_key", params={"snapshot": snap["id"]})
    assert r.status_code == 200
    assert r.json()["value"] == "before"


def test_snapshot_sees_key_before_delete():
    """Snapshot taken before delete still shows the key."""
    requests.put(f"{BASE}/keys/before_del", json={"value": "alive"})
    snap = requests.post(f"{BASE}/snapshots").json()
    requests.delete(f"{BASE}/keys/before_del")

    r = requests.get(f"{BASE}/keys/before_del", params={"snapshot": snap["id"]})
    assert r.status_code == 200
    assert r.json()["value"] == "alive"


def test_snapshot_does_not_see_key_written_after():
    """Snapshot created before a key is written does not see that key."""
    snap = requests.post(f"{BASE}/snapshots").json()
    requests.put(f"{BASE}/keys/new_key", json={"value": "new"})

    r = requests.get(f"{BASE}/keys/new_key", params={"snapshot": snap["id"]})
    assert r.status_code == 404
    assert r.json()["error"] == "key_not_found"


def test_multiple_snapshots_coexist():
    """Multiple snapshots created at different times see different values."""
    requests.put(f"{BASE}/keys/mv", json={"value": "v1"})
    s1 = requests.post(f"{BASE}/snapshots").json()
    requests.put(f"{BASE}/keys/mv", json={"value": "v2"})
    s2 = requests.post(f"{BASE}/snapshots").json()

    r1 = requests.get(f"{BASE}/keys/mv", params={"snapshot": s1["id"]})
    r2 = requests.get(f"{BASE}/keys/mv", params={"snapshot": s2["id"]})
    assert r1.json()["value"] == "v1"
    assert r2.json()["value"] == "v2"


def test_get_with_invalid_snapshot_returns_404():
    """GET with non-existent snapshot id returns 404 snapshot_not_found."""
    r = requests.get(f"{BASE}/keys/k", params={"snapshot": "99999"})
    assert r.status_code == 404
    assert r.json()["error"] == "snapshot_not_found"


def test_delete_snapshot_returns_ok():
    """DELETE /snapshots/:id returns ok:true."""
    snap = requests.post(f"{BASE}/snapshots").json()
    r = requests.delete(f"{BASE}/snapshots/{snap['id']}")
    assert r.status_code == 200
    assert r.json()["ok"] is True


def test_delete_nonexistent_snapshot_returns_404():
    """DELETE /snapshots/:id for unknown id returns 404 snapshot_not_found."""
    r = requests.delete(f"{BASE}/snapshots/99999")
    assert r.status_code == 404
    assert r.json()["error"] == "snapshot_not_found"


def test_scan_at_snapshot_excludes_later_writes():
    """Scan with snapshot param does not include writes after snapshot."""
    requests.put(f"{BASE}/keys/scan_s1", json={"value": "v1"})
    snap = requests.post(f"{BASE}/snapshots").json()
    requests.put(f"{BASE}/keys/scan_s2", json={"value": "v2"})

    r = requests.get(f"{BASE}/keys", params={"snapshot": snap["id"]})
    keys = [e["key"] for e in r.json()["entries"]]
    assert "scan_s1" in keys
    assert "scan_s2" not in keys


def test_scan_at_snapshot_excludes_later_deletes():
    """Scan with snapshot does not exclude keys deleted after snapshot."""
    requests.put(f"{BASE}/keys/persist_k", json={"value": "here"})
    snap = requests.post(f"{BASE}/snapshots").json()
    requests.delete(f"{BASE}/keys/persist_k")

    r = requests.get(f"{BASE}/keys", params={"snapshot": snap["id"]})
    keys = [e["key"] for e in r.json()["entries"]]
    assert "persist_k" in keys


def test_snapshot_ids_are_increasing():
    """Each new snapshot gets a higher id than the previous."""
    s1 = requests.post(f"{BASE}/snapshots").json()
    s2 = requests.post(f"{BASE}/snapshots").json()
    s3 = requests.post(f"{BASE}/snapshots").json()
    assert s1["id"] < s2["id"] < s3["id"]


def test_snapshot_after_delete_sees_no_key():
    """Snapshot taken after delete does not see the key."""
    requests.put(f"{BASE}/keys/deleted_before_snap", json={"value": "gone"})
    requests.delete(f"{BASE}/keys/deleted_before_snap")
    snap = requests.post(f"{BASE}/snapshots").json()

    r = requests.get(f"{BASE}/keys/deleted_before_snap", params={"snapshot": snap["id"]})
    assert r.status_code == 404


def test_snapshot_sequence_reflects_current_write_count():
    """Snapshot sequence is >= number of writes made before it."""
    requests.put(f"{BASE}/keys/w1", json={"value": "a"})
    requests.put(f"{BASE}/keys/w2", json={"value": "b"})
    snap = requests.post(f"{BASE}/snapshots").json()
    assert snap["sequence"] >= 2


def test_released_snapshot_no_longer_valid():
    """After releasing snapshot, using it returns 404 snapshot_not_found."""
    snap = requests.post(f"{BASE}/snapshots").json()
    requests.delete(f"{BASE}/snapshots/{snap['id']}")
    r = requests.get(f"{BASE}/keys/any", params={"snapshot": snap["id"]})
    assert r.status_code == 404
    assert r.json()["error"] == "snapshot_not_found"


def test_scan_with_released_snapshot_returns_404():
    """Scan with released snapshot returns 404 snapshot_not_found."""
    snap = requests.post(f"{BASE}/snapshots").json()
    requests.delete(f"{BASE}/snapshots/{snap['id']}")
    r = requests.get(f"{BASE}/keys", params={"snapshot": snap["id"]})
    assert r.status_code == 404
    assert r.json()["error"] == "snapshot_not_found"


# ─── Flush and SSTable ───────────────────────────────────────────────────────

def test_flush_returns_ok():
    """POST /admin/flush returns ok:true."""
    requests.put(f"{BASE}/keys/flushme", json={"value": "data"})
    r = requests.post(f"{BASE}/admin/flush")
    assert r.status_code == 200
    assert r.json()["ok"] is True


def test_get_after_flush_returns_value():
    """Keys are still readable after memtable flush."""
    requests.put(f"{BASE}/keys/after_flush", json={"value": "yes"})
    requests.post(f"{BASE}/admin/flush")
    r = requests.get(f"{BASE}/keys/after_flush")
    assert r.status_code == 200
    assert r.json()["value"] == "yes"


def test_flush_updates_l0_file_count():
    """After flush with data, l0_files count increases."""
    requests.put(f"{BASE}/keys/k1", json={"value": "v"})
    stats_before = requests.get(f"{BASE}/stats").json()
    requests.post(f"{BASE}/admin/flush")
    stats_after = requests.get(f"{BASE}/stats").json()
    assert stats_after["l0_files"] >= stats_before["l0_files"]


def test_multiple_flushes_accumulate_l0():
    """Multiple flushes each add L0 files (when data is present)."""
    requests.put(f"{BASE}/keys/k1", json={"value": "v1"})
    requests.post(f"{BASE}/admin/flush")
    requests.put(f"{BASE}/keys/k2", json={"value": "v2"})
    requests.post(f"{BASE}/admin/flush")
    stats = requests.get(f"{BASE}/stats").json()
    assert stats["l0_files"] >= 2


def test_scan_after_flush_returns_all_keys():
    """Range scan after flush returns all keys correctly."""
    for k, v in [("fa", "1"), ("fb", "2"), ("fc", "3")]:
        requests.put(f"{BASE}/keys/{k}", json={"value": v})
    requests.post(f"{BASE}/admin/flush")
    r = requests.get(f"{BASE}/keys", params={"start": "fa", "end": "fd"})
    keys = [e["key"] for e in r.json()["entries"]]
    assert "fa" in keys
    assert "fb" in keys
    assert "fc" in keys


def test_delete_after_flush_not_visible():
    """Key deleted after flush is not visible in subsequent GET."""
    requests.put(f"{BASE}/keys/flush_del", json={"value": "x"})
    requests.post(f"{BASE}/admin/flush")
    requests.delete(f"{BASE}/keys/flush_del")
    r = requests.get(f"{BASE}/keys/flush_del")
    assert r.status_code == 404


def test_overwrite_spans_flush():
    """Overwrite of key written before flush returns new value."""
    requests.put(f"{BASE}/keys/ov", json={"value": "old"})
    requests.post(f"{BASE}/admin/flush")
    requests.put(f"{BASE}/keys/ov", json={"value": "new"})
    r = requests.get(f"{BASE}/keys/ov")
    assert r.json()["value"] == "new"


# ─── Compaction ──────────────────────────────────────────────────────────────

def test_compact_returns_ok():
    """POST /admin/compact returns ok:true and files_compacted."""
    r = requests.post(f"{BASE}/admin/compact")
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert isinstance(body["files_compacted"], int)
    assert body["files_compacted"] >= 0


def test_compact_files_compacted_positive_when_triggered():
    """When 4+ L0 files exist, compaction merges at least one file."""
    for j in range(5):
        for i in range(3):
            requests.put(f"{BASE}/keys/fc_{j}_{i}", json={"value": str(i)})
        requests.post(f"{BASE}/admin/flush")
    r = requests.post(f"{BASE}/admin/compact")
    assert r.status_code == 200
    assert r.json()["files_compacted"] > 0


def test_compact_keys_still_readable():
    """All keys are readable after compaction."""
    for i in range(10):
        requests.put(f"{BASE}/keys/ck{i}", json={"value": str(i)})
    requests.post(f"{BASE}/admin/flush")
    requests.post(f"{BASE}/admin/compact")
    for i in range(10):
        r = requests.get(f"{BASE}/keys/ck{i}")
        assert r.status_code == 200
        assert r.json()["value"] == str(i)


def test_compact_stats_compactions_run_increments():
    """compactions_run stat increments after compaction runs."""
    for i in range(5):
        requests.put(f"{BASE}/keys/cs{i}", json={"value": str(i)})
    requests.post(f"{BASE}/admin/flush")
    stats_before = requests.get(f"{BASE}/stats").json()
    # Force L0 to have 4+ files
    for j in range(4):
        for i in range(3):
            requests.put(f"{BASE}/keys/cs_f{j}_{i}", json={"value": str(i)})
        requests.post(f"{BASE}/admin/flush")
    requests.post(f"{BASE}/admin/compact")
    stats_after = requests.get(f"{BASE}/stats").json()
    assert stats_after["compactions_run"] > stats_before["compactions_run"]


def test_compact_with_snapshot_keeps_deleted_key_visible():
    """Key deleted after snapshot creation is still visible at that snapshot after compaction."""
    requests.put(f"{BASE}/keys/snap_del", json={"value": "alive"})
    snap = requests.post(f"{BASE}/snapshots").json()
    requests.delete(f"{BASE}/keys/snap_del")
    requests.post(f"{BASE}/admin/flush")
    # Force compaction
    for i in range(5):
        for j in range(3):
            requests.put(f"{BASE}/keys/pad_{i}_{j}", json={"value": "x"})
        requests.post(f"{BASE}/admin/flush")
    requests.post(f"{BASE}/admin/compact")
    r = requests.get(f"{BASE}/keys/snap_del", params={"snapshot": snap["id"]})
    assert r.status_code == 200
    assert r.json()["value"] == "alive"


def test_compact_reduces_l0_files():
    """After compaction triggered by 4+ L0 files, l0_files count decreases."""
    for i in range(4):
        for j in range(3):
            requests.put(f"{BASE}/keys/l0r_{i}_{j}", json={"value": "x"})
        requests.post(f"{BASE}/admin/flush")
    stats_before = requests.get(f"{BASE}/stats").json()
    requests.post(f"{BASE}/admin/compact")
    stats_after = requests.get(f"{BASE}/stats").json()
    # After compaction from L0, l0 should be reduced
    assert stats_after["l0_files"] <= stats_before["l0_files"]


def test_compact_merged_duplicates_are_removed():
    """After compaction, overwritten keys have only latest value."""
    for _ in range(20):
        requests.put(f"{BASE}/keys/dup_key", json={"value": "val_latest"})
    requests.post(f"{BASE}/admin/flush")
    requests.post(f"{BASE}/admin/compact")
    r = requests.get(f"{BASE}/keys/dup_key")
    assert r.status_code == 200
    assert r.json()["value"] == "val_latest"


def test_compact_deleted_key_not_visible_after():
    """Deleted key without active snapshots is cleaned up by compaction."""
    requests.put(f"{BASE}/keys/clean_del", json={"value": "bye"})
    requests.delete(f"{BASE}/keys/clean_del")
    requests.post(f"{BASE}/admin/flush")
    for i in range(4):
        for j in range(3):
            requests.put(f"{BASE}/keys/filler_{i}_{j}", json={"value": "f"})
        requests.post(f"{BASE}/admin/flush")
    requests.post(f"{BASE}/admin/compact")
    r = requests.get(f"{BASE}/keys/clean_del")
    assert r.status_code == 404


def test_compact_scan_after_compaction_correct():
    """Scan after compaction returns correct set of keys."""
    keys_to_keep = {f"keep_{i}" for i in range(5)}
    keys_to_delete = {f"del_{i}" for i in range(3)}
    for k in keys_to_keep | keys_to_delete:
        requests.put(f"{BASE}/keys/{k}", json={"value": k})
    for k in keys_to_delete:
        requests.delete(f"{BASE}/keys/{k}")
    requests.post(f"{BASE}/admin/flush")
    requests.post(f"{BASE}/admin/compact")
    r = requests.get(f"{BASE}/keys")
    result_keys = {e["key"] for e in r.json()["entries"]}
    for k in keys_to_keep:
        assert k in result_keys
    for k in keys_to_delete:
        assert k not in result_keys


# ─── Stats ───────────────────────────────────────────────────────────────────

def test_stats_returns_all_required_fields():
    """GET /stats returns all expected fields."""
    r = requests.get(f"{BASE}/stats")
    assert r.status_code == 200
    body = r.json()
    required = [
        "memtable_entries", "memtable_size_bytes",
        "l0_files", "l1_files", "l2_files",
        "bloom_queries", "bloom_hits",
        "total_writes", "total_reads",
        "compactions_run"
    ]
    for field in required:
        assert field in body, f"Missing field: {field}"
        assert isinstance(body[field], int), f"Field {field} should be int"


def test_stats_total_writes_increments():
    """total_writes increments with each PUT."""
    s1 = requests.get(f"{BASE}/stats").json()
    requests.put(f"{BASE}/keys/w", json={"value": "v"})
    requests.put(f"{BASE}/keys/x", json={"value": "v"})
    s2 = requests.get(f"{BASE}/stats").json()
    assert s2["total_writes"] == s1["total_writes"] + 2


def test_stats_total_reads_increments():
    """total_reads increments with each GET."""
    requests.put(f"{BASE}/keys/r", json={"value": "v"})
    s1 = requests.get(f"{BASE}/stats").json()
    requests.get(f"{BASE}/keys/r")
    requests.get(f"{BASE}/keys/r")
    s2 = requests.get(f"{BASE}/stats").json()
    assert s2["total_reads"] >= s1["total_reads"] + 2


def test_stats_memtable_entries_increases():
    """memtable_entries increases as keys are written."""
    s1 = requests.get(f"{BASE}/stats").json()
    requests.put(f"{BASE}/keys/me1", json={"value": "v"})
    requests.put(f"{BASE}/keys/me2", json={"value": "v"})
    s2 = requests.get(f"{BASE}/stats").json()
    assert s2["memtable_entries"] >= s1["memtable_entries"] + 2


def test_stats_memtable_size_bytes_nonzero_after_write():
    """memtable_size_bytes is > 0 after a write."""
    requests.put(f"{BASE}/keys/sz", json={"value": "some_value"})
    s = requests.get(f"{BASE}/stats").json()
    assert s["memtable_size_bytes"] > 0


def test_stats_bloom_hits_lte_bloom_queries():
    """bloom_hits is always <= bloom_queries."""
    for i in range(5):
        requests.put(f"{BASE}/keys/bk{i}", json={"value": str(i)})
    requests.post(f"{BASE}/admin/flush")
    for i in range(5):
        requests.get(f"{BASE}/keys/bk{i}")
    s = requests.get(f"{BASE}/stats").json()
    assert s["bloom_hits"] <= s["bloom_queries"]


def test_stats_l0_files_is_nonnegative():
    """l0_files stat is a non-negative integer."""
    s = requests.get(f"{BASE}/stats").json()
    assert s["l0_files"] >= 0


def test_stats_after_reset_all_zero():
    """After reset, all stats are zeroed out."""
    requests.put(f"{BASE}/keys/z", json={"value": "v"})
    requests.post(f"{BASE}/admin/reset")
    s = requests.get(f"{BASE}/stats").json()
    assert s["memtable_entries"] == 0
    assert s["total_writes"] == 0
    assert s["total_reads"] == 0
    assert s["l0_files"] == 0
    assert s["compactions_run"] == 0


# ─── Admin Reset ─────────────────────────────────────────────────────────────

def test_reset_returns_ok():
    """POST /admin/reset returns ok:true."""
    r = requests.post(f"{BASE}/admin/reset")
    assert r.status_code == 200
    assert r.json()["ok"] is True


def test_reset_clears_all_keys():
    """After reset, previously existing keys return 404."""
    requests.put(f"{BASE}/keys/gone1", json={"value": "bye"})
    requests.put(f"{BASE}/keys/gone2", json={"value": "bye"})
    requests.post(f"{BASE}/admin/reset")
    r1 = requests.get(f"{BASE}/keys/gone1")
    r2 = requests.get(f"{BASE}/keys/gone2")
    assert r1.status_code == 404
    assert r2.status_code == 404


def test_reset_scan_returns_empty():
    """After reset, scan returns empty list."""
    for i in range(5):
        requests.put(f"{BASE}/keys/r{i}", json={"value": str(i)})
    requests.post(f"{BASE}/admin/reset")
    r = requests.get(f"{BASE}/keys")
    assert r.json()["entries"] == []


def test_reset_new_writes_work():
    """After reset, new writes and reads work normally."""
    requests.post(f"{BASE}/admin/reset")
    requests.put(f"{BASE}/keys/fresh", json={"value": "new"})
    r = requests.get(f"{BASE}/keys/fresh")
    assert r.status_code == 200
    assert r.json()["value"] == "new"


def test_reset_clears_snapshots():
    """After reset, old snapshot ids are no longer valid."""
    snap = requests.post(f"{BASE}/snapshots").json()
    requests.post(f"{BASE}/admin/reset")
    r = requests.get(f"{BASE}/keys/any", params={"snapshot": snap["id"]})
    assert r.status_code == 404


def test_reset_sequence_restarts():
    """After reset, sequence numbers restart from 1."""
    requests.put(f"{BASE}/keys/k", json={"value": "v"})
    requests.post(f"{BASE}/admin/reset")
    r = requests.put(f"{BASE}/keys/k", json={"value": "v"})
    assert r.json()["sequence"] == 1


# ─── Edge Cases and Large Operations ─────────────────────────────────────────

def test_large_value_stored_and_retrieved():
    """Large value (50000 bytes) stores and retrieves correctly."""
    big_val = "x" * 50000
    requests.put(f"{BASE}/keys/big", json={"value": big_val})
    r = requests.get(f"{BASE}/keys/big")
    assert r.status_code == 200
    assert r.json()["value"] == big_val


def test_many_keys_bulk_write_then_scan():
    """Write 50 keys and scan all of them back."""
    keys = [f"bulk_{i:03d}" for i in range(50)]
    for k in keys:
        requests.put(f"{BASE}/keys/{k}", json={"value": k})
    r = requests.get(f"{BASE}/keys", params={"limit": "1000", "start": "bulk_", "end": "bulk_z"})
    result_keys = [e["key"] for e in r.json()["entries"]]
    for k in keys:
        assert k in result_keys


def test_overwrite_same_key_many_times():
    """Writing to same key 50 times returns only latest value."""
    for i in range(50):
        requests.put(f"{BASE}/keys/repeated", json={"value": f"v{i}"})
    r = requests.get(f"{BASE}/keys/repeated")
    assert r.json()["value"] == "v49"


def test_similar_prefix_keys_distinguished():
    """Keys with similar prefixes are correctly distinguished."""
    requests.put(f"{BASE}/keys/prefix", json={"value": "root"})
    requests.put(f"{BASE}/keys/prefix_a", json={"value": "a"})
    requests.put(f"{BASE}/keys/prefix_ab", json={"value": "ab"})
    requests.put(f"{BASE}/keys/prefix_abc", json={"value": "abc"})
    for k, v in [("prefix", "root"), ("prefix_a", "a"), ("prefix_ab", "ab"), ("prefix_abc", "abc")]:
        r = requests.get(f"{BASE}/keys/{k}")
        assert r.json()["value"] == v


def test_numeric_string_keys_sorted_lexicographically():
    """Numeric string keys sort lexicographically, not numerically."""
    for k in ["1", "2", "10", "20", "100"]:
        requests.put(f"{BASE}/keys/{k}", json={"value": k})
    r = requests.get(f"{BASE}/keys")
    keys = [e["key"] for e in r.json()["entries"] if e["key"] in ["1", "2", "10", "20", "100"]]
    assert keys == sorted(keys)  # lexicographic sort
    # Verify: "10" < "2" lexicographically
    assert "10" < "2"


def test_sequential_operations_consistency():
    """Interleaved writes and reads maintain consistency."""
    for i in range(10):
        requests.put(f"{BASE}/keys/seq_{i}", json={"value": str(i)})
        r = requests.get(f"{BASE}/keys/seq_{i}")
        assert r.json()["value"] == str(i)


def test_scan_with_start_after_all_keys_returns_empty():
    """Scan with start beyond all keys returns empty."""
    for k in ["a", "b", "c"]:
        requests.put(f"{BASE}/keys/{k}", json={"value": k})
    r = requests.get(f"{BASE}/keys", params={"start": "z"})
    assert r.json()["entries"] == []


def test_scan_with_end_before_all_keys_returns_empty():
    """Scan with end before all keys returns empty."""
    for k in ["m", "n", "o"]:
        requests.put(f"{BASE}/keys/{k}", json={"value": k})
    r = requests.get(f"{BASE}/keys", params={"end": "a"})
    assert r.json()["entries"] == []


def test_stats_bloom_queries_increase_after_sstable_read():
    """bloom_queries strictly increase when reading from SSTables."""
    requests.put(f"{BASE}/keys/bq_key", json={"value": "data"})
    requests.post(f"{BASE}/admin/flush")
    s1 = requests.get(f"{BASE}/stats").json()
    requests.get(f"{BASE}/keys/bq_key")
    s2 = requests.get(f"{BASE}/stats").json()
    assert s2["bloom_queries"] > s1["bloom_queries"]
    assert s2["bloom_queries"] > 0


def test_put_no_body_returns_400():
    """PUT with no JSON body returns 400."""
    r = requests.put(
        f"{BASE}/keys/nobody",
        data="",
        headers={"Content-Type": "application/json"}
    )
    assert r.status_code == 400


def test_scan_entries_sorted_after_multiple_flushes():
    """Scan returns sorted entries even after multiple flush operations."""
    for i in range(5):
        requests.put(f"{BASE}/keys/mf_{9 - i}", json={"value": str(9 - i)})
        requests.post(f"{BASE}/admin/flush")
    r = requests.get(f"{BASE}/keys", params={"start": "mf_", "end": "mf_z", "limit": "1000"})
    keys = [e["key"] for e in r.json()["entries"]]
    assert keys == sorted(keys)


def test_snapshot_sequence_is_monotonic_between_snapshots():
    """Second snapshot has sequence >= first snapshot sequence."""
    requests.put(f"{BASE}/keys/mono1", json={"value": "v"})
    s1 = requests.post(f"{BASE}/snapshots").json()
    requests.put(f"{BASE}/keys/mono2", json={"value": "v"})
    s2 = requests.post(f"{BASE}/snapshots").json()
    assert s2["sequence"] >= s1["sequence"]


def test_delete_returns_correct_sequence():
    """DELETE sequence is strictly greater than prior GET sequence."""
    r_put = requests.put(f"{BASE}/keys/dtest", json={"value": "v"})
    seq_put = r_put.json()["sequence"]
    r_del = requests.delete(f"{BASE}/keys/dtest")
    seq_del = r_del.json()["sequence"]
    assert seq_del > seq_put


def test_scan_limit_zero_returns_empty():
    """GET /keys?limit=0 returns empty list."""
    requests.put(f"{BASE}/keys/lz", json={"value": "v"})
    r = requests.get(f"{BASE}/keys", params={"limit": "0"})
    assert r.json()["entries"] == []


def test_prefix_scan_with_snapshot_excludes_later_writes():
    """Prefix scan with snapshot does not include keys written after snapshot."""
    requests.put(f"{BASE}/keys/psnap_1", json={"value": "v1"})
    snap = requests.post(f"{BASE}/snapshots").json()
    requests.put(f"{BASE}/keys/psnap_2", json={"value": "v2"})
    r = requests.get(f"{BASE}/keys/prefix/psnap_", params={"snapshot": snap["id"]})
    keys = [e["key"] for e in r.json()["entries"]]
    assert "psnap_1" in keys
    assert "psnap_2" not in keys


def test_stats_fields_are_nonnegative():
    """All stats fields are non-negative integers."""
    s = requests.get(f"{BASE}/stats").json()
    for field, val in s.items():
        assert val >= 0, f"Field {field} is negative: {val}"


def test_get_returns_correct_key_field():
    """GET response contains key field matching requested key."""
    requests.put(f"{BASE}/keys/mykey", json={"value": "myval"})
    r = requests.get(f"{BASE}/keys/mykey")
    assert r.json()["key"] == "mykey"


def test_scan_entries_include_correct_values():
    """Scan entries contain correct values, not stale ones."""
    requests.put(f"{BASE}/keys/sv1", json={"value": "original"})
    requests.put(f"{BASE}/keys/sv1", json={"value": "updated"})
    r = requests.get(f"{BASE}/keys", params={"start": "sv1", "end": "sv2"})
    entries = r.json()["entries"]
    assert len(entries) == 1
    assert entries[0]["value"] == "updated"


def test_flush_empty_memtable_is_noop():
    """Flushing with empty memtable succeeds without error."""
    r = requests.post(f"{BASE}/admin/flush")
    assert r.status_code == 200
    s = requests.get(f"{BASE}/stats").json()
    assert s["l0_files"] == 0  # No files added for empty flush


# ─── On-disk durability ──────────────────────────────────────────────────────

def test_flush_writes_sstable_file_to_disk():
    """Flush produces a real SSTable file under /tmp/lsmdb/L0/ on the filesystem."""
    import os

    requests.put(f"{BASE}/keys/disk_check", json={"value": "v"})
    r = requests.post(f"{BASE}/admin/flush")
    assert r.status_code == 200

    l0_dir = "/tmp/lsmdb/L0"
    assert os.path.isdir(l0_dir), f"{l0_dir} does not exist"
    files = [f for f in os.listdir(l0_dir) if not f.startswith(".")]
    assert len(files) >= 1, f"expected SSTable file in {l0_dir}, found {files}"


def _find_server_pid_on_port(port: int) -> int:
    """Return the PID of the process listening on TCP `port`, or fail the test.

    Does not depend on any agent-written pidfile: parses /proc/net/tcp directly.
    """
    import os
    import re

    port_hex = f"{port:04X}"
    listening = []
    for path in ("/proc/net/tcp", "/proc/net/tcp6"):
        try:
            f = open(path)
        except FileNotFoundError:
            continue
        with f:
            next(f)
            for line in f:
                cols = line.split()
                if len(cols) < 10:
                    continue
                local = cols[1]
                state = cols[3]
                inode = cols[9]
                if not local.endswith(":" + port_hex):
                    continue
                if state != "0A":
                    continue
                listening.append(inode)

    assert listening, f"no process listening on port {port}"
    target_inodes = set(listening)

    for pid_str in os.listdir("/proc"):
        if not pid_str.isdigit():
            continue
        fd_dir = f"/proc/{pid_str}/fd"
        try:
            for fd in os.listdir(fd_dir):
                try:
                    target = os.readlink(f"{fd_dir}/{fd}")
                except OSError:
                    continue
                m = re.match(r"socket:\[(\d+)\]", target)
                if m and m.group(1) in target_inodes:
                    return int(pid_str)
        except (FileNotFoundError, PermissionError):
            continue

    raise AssertionError(f"could not resolve PID for listener on port {port}")


def test_zz_wal_recovers_writes_after_server_crash():
    """WAL replay: a write committed before SIGKILL is recovered after restart.

    Runs last (zz_ prefix) because it kills and restarts the server process.
    Locates the server by the listener on port 3000, not by any pidfile, so
    the test cannot be bypassed by omitting an agent-side PID file.
    """
    import os
    import signal
    import subprocess
    import time

    r = requests.put(f"{BASE}/keys/wal_recover", json={"value": "survives"})
    assert r.status_code == 200

    pid = _find_server_pid_on_port(3000)

    try:
        os.kill(pid, signal.SIGKILL)
    except ProcessLookupError:
        pass

    deadline = time.time() + 10
    while time.time() < deadline:
        try:
            os.kill(pid, 0)
            time.sleep(0.2)
        except ProcessLookupError:
            break

    entrypoint = "/app/dist/index.js"
    assert os.path.exists(entrypoint), (
        f"server entry point {entrypoint} not found; build must produce it"
    )

    subprocess.Popen(
        ["node", entrypoint],
        cwd="/app",
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )

    ready = False
    deadline = time.time() + 30
    while time.time() < deadline:
        try:
            r = requests.get(f"{BASE}/stats", timeout=0.5)
            if r.status_code == 200:
                ready = True
                break
        except requests.exceptions.RequestException:
            time.sleep(0.5)
    assert ready, "server did not come back up after restart"

    r = requests.get(f"{BASE}/keys/wal_recover")
    assert r.status_code == 200, f"key lost after crash; got {r.status_code}"
    assert r.json()["value"] == "survives"
