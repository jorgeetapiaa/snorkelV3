"""
Tests for the archive integrity verifier.

Validates that the tool at /app/crc-verifier correctly identifies
intact and corrupted entries in an ARCV archive file.
"""

import json
import os
import subprocess


VERIFIER = "/app/crc-verifier"
ARCHIVE = "/app/data/test.archive"
RESULTS_PATH = "/app/data/results.json"


def run_verifier():
    """Run the verifier and return the parsed JSON results."""
    # Remove stale results if present
    if os.path.exists(RESULTS_PATH):
        os.remove(RESULTS_PATH)

    result = subprocess.run(
        [VERIFIER, "--archive", ARCHIVE, "--output", RESULTS_PATH],
        capture_output=True,
        text=True,
        timeout=30,
    )

    assert os.path.exists(RESULTS_PATH), (
        f"Verifier did not produce output at {RESULTS_PATH}. "
        f"stderr: {result.stderr}"
    )

    with open(RESULTS_PATH) as f:
        return json.load(f)


def get_results():
    """Cache results across tests within a session."""
    if not hasattr(get_results, "_cache"):
        get_results._cache = run_verifier()
    return get_results._cache


def find_entry(results, name):
    """Find an entry by name in the results list."""
    for r in results:
        if r["entry_name"] == name:
            return r
    return None


# -- Basic tests: tool runs and produces valid output -----------------------


class TestVerifierRuns:
    """Verify that the tool executes and produces well-formed output."""

    def test_binary_exists(self):
        """The verifier binary must exist at /app/crc-verifier."""
        assert os.path.isfile(VERIFIER), f"Binary not found at {VERIFIER}"

    def test_binary_is_executable(self):
        """The verifier binary must be executable."""
        assert os.access(VERIFIER, os.X_OK), f"{VERIFIER} is not executable"

    def test_produces_output_file(self):
        """Running the verifier must create the results JSON file."""
        results = get_results()
        assert isinstance(results, list), "Output must be a JSON array"

    def test_correct_entry_count(self):
        """The results must contain one record for every entry in the archive."""
        results = get_results()
        assert len(results) == 6, f"Expected 6 entries, got {len(results)}"

    def test_entry_has_required_fields(self):
        """Each result entry must include entry_name, status, and data_length."""
        results = get_results()
        for entry in results:
            assert "entry_name" in entry, "Missing entry_name field"
            assert "status" in entry, "Missing status field"
            assert "data_length" in entry, "Missing data_length field"

    def test_status_values_are_valid(self):
        """Status must be either PASS or FAIL for every entry."""
        results = get_results()
        for entry in results:
            assert entry["status"] in ("PASS", "FAIL"), (
                f"Invalid status '{entry['status']}' for {entry['entry_name']}"
            )


# -- Corrupt entry detection -----------------------------------------------


class TestCorruptEntries:
    """Entries with tampered data must be reported as FAIL."""

    def test_corrupted_log_entry_fails(self):
        """The logs/access_2024.log entry has corrupted data and must fail verification."""
        results = get_results()
        entry = find_entry(results, "logs/access_2024.log")
        assert entry is not None, "Entry logs/access_2024.log not found"
        assert entry["status"] == "FAIL", (
            "Corrupted entry logs/access_2024.log should be FAIL"
        )

    def test_corrupted_metadata_entry_fails(self):
        """The metadata.xml entry has corrupted data and must fail verification."""
        results = get_results()
        entry = find_entry(results, "metadata.xml")
        assert entry is not None, "Entry metadata.xml not found"
        assert entry["status"] == "FAIL", (
            "Corrupted entry metadata.xml should be FAIL"
        )


# -- Intact entry verification ---------------------------------------------


class TestIntactEntries:
    """Entries with valid data and matching checksums must report PASS."""

    def test_config_entry_passes(self):
        """The config.json entry is intact and must pass verification."""
        results = get_results()
        entry = find_entry(results, "config.json")
        assert entry is not None, "Entry config.json not found"
        assert entry["status"] == "PASS", (
            f"Intact entry config.json should be PASS, "
            f"stored={entry.get('stored_checksum')}, "
            f"computed={entry.get('computed_checksum')}"
        )

    def test_aligned_entry_passes(self):
        """The block_aligned.dat entry (exactly 512 bytes, no padding) must pass."""
        results = get_results()
        entry = find_entry(results, "block_aligned.dat")
        assert entry is not None, "Entry block_aligned.dat not found"
        assert entry["status"] == "PASS", (
            f"Intact entry block_aligned.dat should be PASS, "
            f"stored={entry.get('stored_checksum')}, "
            f"computed={entry.get('computed_checksum')}"
        )

    def test_sensor_entry_passes(self):
        """The readings/sensor_001.bin entry (requires padding) must pass verification."""
        results = get_results()
        entry = find_entry(results, "readings/sensor_001.bin")
        assert entry is not None, "Entry readings/sensor_001.bin not found"
        assert entry["status"] == "PASS", (
            f"Intact entry readings/sensor_001.bin should be PASS, "
            f"stored={entry.get('stored_checksum')}, "
            f"computed={entry.get('computed_checksum')}"
        )

    def test_marker_entry_passes(self):
        """The marker.flag entry (single byte payload) must pass verification."""
        results = get_results()
        entry = find_entry(results, "marker.flag")
        assert entry is not None, "Entry marker.flag not found"
        assert entry["status"] == "PASS", (
            f"Intact entry marker.flag should be PASS, "
            f"stored={entry.get('stored_checksum')}, "
            f"computed={entry.get('computed_checksum')}"
        )


# -- Summary validation ----------------------------------------------------


class TestSummary:
    """Overall verification outcome must match the known archive contents."""

    def test_four_entries_pass(self):
        """Exactly four entries in the archive are intact and must pass."""
        results = get_results()
        passing = [r for r in results if r["status"] == "PASS"]
        assert len(passing) == 4, (
            f"Expected 4 passing entries, got {len(passing)}: "
            f"{[r['entry_name'] for r in passing]}"
        )

    def test_two_entries_fail(self):
        """Exactly two entries in the archive are corrupted and must fail."""
        results = get_results()
        failing = [r for r in results if r["status"] == "FAIL"]
        assert len(failing) == 2, (
            f"Expected 2 failing entries, got {len(failing)}: "
            f"{[r['entry_name'] for r in failing]}"
        )
