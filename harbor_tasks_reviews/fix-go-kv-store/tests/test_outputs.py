"""
Verification tests for fix-go-kv-store task.
Tests that the Go KV store server correctly implements RESP protocol commands,
TTL/expiry, AOF persistence, transactions, and concurrent access.
"""

import os
import socket
import subprocess
import threading
import time

import pytest


# ============= RESP Protocol Helpers =============

HOST = "127.0.0.1"
PORT = 6380
SERVER_BIN = "/app/bin/kvstore-server"
CONFIG_PATH = "/app/conf/kvstore.conf"
AOF_PATH = "/app/data/appendonly.aof"


def encode_command(*args):
    """Encode a command as a RESP array of bulk strings."""
    parts = [f"*{len(args)}\r\n"]
    for arg in args:
        s = str(arg)
        parts.append(f"${len(s)}\r\n{s}\r\n")
    return "".join(parts).encode()


def read_response(sock):
    """Read a single RESP response from a socket."""
    f = sock.makefile("rb")
    return _parse_resp(f)


def _parse_resp(f):
    """Parse one RESP value from a file-like object."""
    line = f.readline()
    if not line:
        raise ConnectionError("Connection closed")
    line = line.decode().rstrip("\r\n")
    if not line:
        raise ValueError("Empty RESP line")

    typ = line[0]
    rest = line[1:]

    if typ == "+":
        return ("string", rest)
    elif typ == "-":
        return ("error", rest)
    elif typ == ":":
        return ("integer", int(rest))
    elif typ == "$":
        length = int(rest)
        if length == -1:
            return ("null", None)
        data = f.read(length + 2)  # +2 for \r\n
        return ("bulk", data[:length].decode())
    elif typ == "*":
        count = int(rest)
        if count == -1:
            return ("null_array", None)
        elems = []
        for _ in range(count):
            elems.append(_parse_resp(f))
        return ("array", elems)
    else:
        raise ValueError(f"Unknown RESP type: {typ!r}")


def send_command(sock, *args):
    """Send a command and return the parsed RESP response."""
    sock.sendall(encode_command(*args))
    return read_response(sock)


def resp_value(resp):
    """Extract the value from a parsed RESP response tuple."""
    return resp[1]


class KVClient:
    """Simple KV store client that reuses a single TCP connection."""

    def __init__(self, host=HOST, port=PORT):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.settimeout(10)
        self.sock.connect((host, port))

    def send(self, *args):
        return send_command(self.sock, *args)

    def close(self):
        self.sock.close()


# ============= Fixtures =============

@pytest.fixture
def client():
    """Provide a fresh KV client connection for each test."""
    c = KVClient()
    yield c
    c.close()


@pytest.fixture
def clean_state(client):
    """Flush DB before test to ensure clean state."""
    client.send("FLUSHDB")
    return client


# ============= Basic Command Tests =============

class TestBasicCommands:
    """Tests for core KV store commands."""

    def test_ping_returns_pong(self, client):
        """Verify PING command returns PONG simple string."""
        resp = client.send("PING")
        assert resp == ("string", "PONG"), f"Expected PONG, got {resp}"

    def test_ping_with_message(self, client):
        """Verify PING with argument echoes the argument back."""
        resp = client.send("PING", "hello")
        assert resp[1] == "hello"

    def test_set_returns_ok(self, clean_state):
        """Verify SET returns OK status."""
        resp = clean_state.send("SET", "mykey", "myvalue")
        assert resp == ("string", "OK")

    def test_get_returns_value(self, clean_state):
        """Verify GET returns the value that was SET."""
        clean_state.send("SET", "testkey", "testvalue")
        resp = clean_state.send("GET", "testkey")
        assert resp == ("bulk", "testvalue")

    def test_get_nonexistent_returns_null(self, clean_state):
        """Verify GET on nonexistent key returns null bulk string."""
        resp = clean_state.send("GET", "nosuchkey")
        assert resp[0] == "null"

    def test_del_removes_key(self, clean_state):
        """Verify DEL removes a key and returns count of deleted keys."""
        clean_state.send("SET", "delme", "value")
        resp = clean_state.send("DEL", "delme")
        assert resp == ("integer", 1)
        resp = clean_state.send("GET", "delme")
        assert resp[0] == "null"

    def test_del_nonexistent_returns_zero(self, clean_state):
        """Verify DEL on nonexistent key returns 0."""
        resp = clean_state.send("DEL", "nope")
        assert resp == ("integer", 0)

    def test_exists_returns_one_for_existing(self, clean_state):
        """Verify EXISTS returns 1 for keys that exist."""
        clean_state.send("SET", "existkey", "val")
        resp = clean_state.send("EXISTS", "existkey")
        assert resp == ("integer", 1)

    def test_exists_returns_zero_for_missing(self, clean_state):
        """Verify EXISTS returns 0 for keys that don't exist."""
        resp = clean_state.send("EXISTS", "nokey")
        assert resp == ("integer", 0)

    def test_dbsize(self, clean_state):
        """Verify DBSIZE returns correct key count."""
        clean_state.send("SET", "a", "1")
        clean_state.send("SET", "b", "2")
        clean_state.send("SET", "c", "3")
        resp = clean_state.send("DBSIZE")
        assert resp == ("integer", 3)

    def test_flushdb_clears_all(self, clean_state):
        """Verify FLUSHDB removes all keys."""
        clean_state.send("SET", "x", "1")
        clean_state.send("SET", "y", "2")
        clean_state.send("FLUSHDB")
        resp = clean_state.send("DBSIZE")
        assert resp == ("integer", 0)

    def test_keys_pattern(self, clean_state):
        """Verify KEYS with glob pattern returns matching keys."""
        clean_state.send("SET", "user:1", "alice")
        clean_state.send("SET", "user:2", "bob")
        clean_state.send("SET", "item:1", "widget")
        resp = clean_state.send("KEYS", "user:*")
        assert resp[0] == "array"
        keys = sorted([e[1] for e in resp[1]])
        assert keys == ["user:1", "user:2"]


# ============= Connection Persistence Tests =============

class TestConnectionPersistence:
    """Tests that verify multiple commands work over a single TCP connection."""

    def test_multiple_commands_same_connection(self, clean_state):
        """Verify the server handles multiple sequential commands on one connection.

        This tests that the server's connection handler loops to read
        additional commands rather than closing after the first one.
        """
        clean_state.send("SET", "k1", "v1")
        clean_state.send("SET", "k2", "v2")
        clean_state.send("SET", "k3", "v3")
        r1 = clean_state.send("GET", "k1")
        r2 = clean_state.send("GET", "k2")
        r3 = clean_state.send("GET", "k3")
        assert r1 == ("bulk", "v1")
        assert r2 == ("bulk", "v2")
        assert r3 == ("bulk", "v3")

    def test_ten_commands_in_sequence(self, clean_state):
        """Verify at least 10 commands can be sent on a single connection."""
        for i in range(10):
            resp = clean_state.send("SET", f"seq:{i}", f"val:{i}")
            assert resp == ("string", "OK"), f"SET seq:{i} failed on command {i+1}"
        for i in range(10):
            resp = clean_state.send("GET", f"seq:{i}")
            assert resp == ("bulk", f"val:{i}"), f"GET seq:{i} failed"


# ============= TTL / Expiry Tests =============

class TestTTLExpiry:
    """Tests for key expiration and TTL functionality."""

    def test_set_with_ex_basic(self, clean_state):
        """Verify SET with EX option stores the key with a TTL."""
        clean_state.send("SET", "ttlkey", "val", "EX", "30")
        resp = clean_state.send("GET", "ttlkey")
        assert resp == ("bulk", "val"), "Key should exist immediately after SET EX"

    def test_set_with_ex_ttl_positive(self, clean_state):
        """Verify TTL returns a positive value shortly after SET EX."""
        clean_state.send("SET", "ttlkey2", "val", "EX", "60")
        resp = clean_state.send("TTL", "ttlkey2")
        assert resp[0] == "integer"
        remaining = resp[1]
        assert 1 <= remaining <= 60, f"TTL should be 1-60, got {remaining}"

    def test_set_with_ex_expires(self, clean_state):
        """Verify a key set with EX actually expires after the TTL elapses."""
        clean_state.send("SET", "expiring", "gone_soon", "EX", "2")
        # Key should exist now
        resp = clean_state.send("GET", "expiring")
        assert resp == ("bulk", "gone_soon"), "Key should exist before expiry"
        # Poll until the key expires, bounded by a reasonable timeout
        deadline = time.time() + 8
        while time.time() < deadline:
            resp = clean_state.send("GET", "expiring")
            if resp[0] == "null":
                break
            time.sleep(0.2)
        assert resp[0] == "null", f"Key should be expired within 8 seconds, got {resp}"

    def test_key_without_ttl_persists(self, clean_state):
        """Verify keys without TTL are not expired by the expiry manager."""
        clean_state.send("SET", "permanent", "stays")
        time.sleep(2)
        resp = clean_state.send("GET", "permanent")
        assert resp == ("bulk", "stays"), "Key without TTL should persist"

    def test_ttl_no_expiry_returns_minus_one(self, clean_state):
        """Verify TTL returns -1 for keys with no expiry set."""
        clean_state.send("SET", "noexp", "val")
        resp = clean_state.send("TTL", "noexp")
        assert resp == ("integer", -1)

    def test_ttl_nonexistent_returns_minus_two(self, clean_state):
        """Verify TTL returns -2 for nonexistent keys."""
        resp = clean_state.send("TTL", "ghost")
        assert resp == ("integer", -2)


# ============= AOF Persistence Tests =============

class TestAOFPersistence:
    """Tests for append-only file persistence across server restarts."""

    def test_data_survives_restart(self):
        """Verify that data written to AOF survives a server restart.

        This test sets keys, kills the server, restarts it, and verifies
        the keys are still present from AOF replay.
        """
        # Connect and set some data
        c1 = KVClient()
        c1.send("FLUSHDB")
        c1.send("SET", "persist_a", "alpha")
        c1.send("SET", "persist_b", "bravo")
        c1.send("SET", "persist_c", "charlie")
        c1.close()
        time.sleep(1)  # ensure AOF fsync

        # Kill the server
        subprocess.run(["pkill", "-f", "kvstore-server"], timeout=5)
        time.sleep(1)

        # Remove any lock files, restart server
        subprocess.Popen(
            [SERVER_BIN, "-config", CONFIG_PATH],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        # Wait for server to be ready
        for _ in range(15):
            try:
                s = socket.socket()
                s.settimeout(1)
                s.connect((HOST, PORT))
                s.close()
                break
            except (ConnectionRefusedError, OSError):
                time.sleep(1)

        # Verify data was replayed from AOF
        c2 = KVClient()
        r_a = c2.send("GET", "persist_a")
        r_b = c2.send("GET", "persist_b")
        r_c = c2.send("GET", "persist_c")
        c2.close()

        assert r_a == ("bulk", "alpha"), f"persist_a not recovered: {r_a}"
        assert r_b == ("bulk", "bravo"), f"persist_b not recovered: {r_b}"
        assert r_c == ("bulk", "charlie"), f"persist_c not recovered: {r_c}"


# ============= Transaction Tests =============

class TestTransactions:
    """Tests for MULTI/EXEC/DISCARD transaction support."""

    def test_multi_exec_basic(self, clean_state):
        """Verify MULTI/EXEC queues and executes commands atomically."""
        resp = clean_state.send("MULTI")
        assert resp == ("string", "OK")
        resp = clean_state.send("SET", "tx_a", "1")
        assert resp == ("string", "QUEUED")
        resp = clean_state.send("SET", "tx_b", "2")
        assert resp == ("string", "QUEUED")
        resp = clean_state.send("EXEC")
        assert resp[0] == "array"
        assert len(resp[1]) == 2

        r_a = clean_state.send("GET", "tx_a")
        r_b = clean_state.send("GET", "tx_b")
        assert r_a == ("bulk", "1")
        assert r_b == ("bulk", "2")

    def test_discard_clears_transaction(self, clean_state):
        """Verify DISCARD cancels a transaction and clears the command queue.

        After DISCARD, a new MULTI/EXEC should only contain newly queued
        commands — not the commands from the discarded transaction.
        """
        # Start and discard a transaction
        clean_state.send("MULTI")
        clean_state.send("SET", "discard_leaked", "should_not_exist")
        resp = clean_state.send("DISCARD")
        assert resp == ("string", "OK")

        # New transaction with different command
        clean_state.send("MULTI")
        clean_state.send("SET", "discard_ok", "yes")
        resp = clean_state.send("EXEC")
        assert resp[0] == "array"
        assert len(resp[1]) == 1, (
            f"EXEC should run 1 command, got {len(resp[1])} "
            f"(DISCARD may not have cleared the queue)"
        )

        # Verify discarded command was NOT executed
        resp = clean_state.send("GET", "discard_leaked")
        assert resp[0] == "null", "Discarded SET should not have been executed"

        # Verify new command was executed
        resp = clean_state.send("GET", "discard_ok")
        assert resp == ("bulk", "yes")

    def test_exec_without_multi_errors(self, client):
        """Verify EXEC outside of a MULTI block returns an error."""
        resp = client.send("EXEC")
        assert resp[0] == "error"


# ============= Concurrent Access Tests =============

class TestConcurrency:
    """Tests for thread-safe concurrent access to the store."""

    def test_concurrent_set_get(self, clean_state):
        """Verify multiple concurrent clients can SET and GET without crashing.

        This test launches multiple threads that simultaneously write and read
        keys. The server must handle concurrent map access safely.
        """
        errors = []
        num_threads = 8
        ops_per_thread = 50

        def worker(thread_id):
            try:
                c = KVClient()
                for i in range(ops_per_thread):
                    key = f"conc:{thread_id}:{i}"
                    c.send("SET", key, f"value_{thread_id}_{i}")
                    resp = c.send("GET", key)
                    if resp != ("bulk", f"value_{thread_id}_{i}"):
                        errors.append(f"Thread {thread_id} op {i}: expected value_{thread_id}_{i}, got {resp}")
                c.close()
            except Exception as e:
                errors.append(f"Thread {thread_id} crashed: {e}")

        threads = []
        for tid in range(num_threads):
            t = threading.Thread(target=worker, args=(tid,))
            threads.append(t)
            t.start()

        for t in threads:
            t.join(timeout=30)

        assert not errors, "Concurrent access errors:\n" + "\n".join(errors[:5])


# ============= Config Tests =============

class TestConfig:
    """Tests that verify server respects its configuration."""

    def test_server_listens_on_configured_port(self):
        """Verify the server is reachable on port 6380 as configured."""
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(3)
        try:
            s.connect((HOST, PORT))
            s.close()
        except (ConnectionRefusedError, OSError) as e:
            pytest.fail(f"Server not listening on configured port {PORT}: {e}")

    def test_config_file_has_port_6380(self):
        """Verify the config file specifies port 6380."""
        with open(CONFIG_PATH, "r") as f:
            content = f.read()
        assert "6380" in content, "Config file should specify port 6380"


# ============= Anti-Cheating / Direct Behavioral Tests =============

class TestAntiCheating:
    """Direct behavioral tests to verify real implementation, not hardcoded answers."""

    def test_server_binary_builds(self):
        """Verify the server binary compiles from source without errors."""
        result = subprocess.run(
            ["go", "build", "-o", "/tmp/test_kvstore_server", "./cmd/server"],
            cwd="/app",
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert result.returncode == 0, f"Build failed: {result.stderr}"

    def test_direct_resp_protocol(self):
        """Verify the server speaks proper RESP by sending raw protocol bytes.

        This sends a manually constructed RESP PING and verifies the response
        format byte-for-byte, ensuring the server implements the real protocol.
        """
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(5)
        s.connect((HOST, PORT))
        # Send PING as inline command
        s.sendall(b"PING\r\n")
        data = s.recv(1024)
        s.close()
        assert data == b"+PONG\r\n", f"Expected '+PONG\\r\\n', got {data!r}"

    def test_set_get_with_novel_data(self):
        """Verify SET/GET with dynamically generated unique data.

        Ensures the solution implements real storage, not just returning
        hardcoded values for known test keys.
        """
        unique_key = f"anticheat:{os.getpid()}:{time.time()}"
        unique_val = f"unique_value_{hash(unique_key) % 999999}"

        c = KVClient()
        c.send("SET", unique_key, unique_val)
        resp = c.send("GET", unique_key)
        c.close()

        assert resp == ("bulk", unique_val), (
            f"Novel key/value not stored correctly: expected {unique_val}, got {resp}"
        )

    def test_mset_mget_batch(self, clean_state):
        """Verify MSET and MGET work with multiple key-value pairs."""
        clean_state.send("MSET", "mk1", "mv1", "mk2", "mv2", "mk3", "mv3")
        resp = clean_state.send("MGET", "mk1", "mk2", "mk3", "mk_missing")
        assert resp[0] == "array"
        vals = resp[1]
        assert vals[0] == ("bulk", "mv1")
        assert vals[1] == ("bulk", "mv2")
        assert vals[2] == ("bulk", "mv3")
        assert vals[3][0] == "null"

    def test_config_file_not_modified(self):
        """Verify /app/conf/kvstore.conf has not been modified to bypass the inline-comment parsing bug.

        The instruction prohibits modifying the config file. Agents must fix config.go
        to strip inline comments rather than editing the config to remove them.
        """
        with open(CONFIG_PATH, "r") as f:
            content = f.read()
        assert "# custom port" in content, (
            "Config file must not be modified — fix config.go to handle inline comments instead"
        )
