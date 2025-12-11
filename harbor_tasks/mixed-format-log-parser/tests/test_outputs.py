import os
import subprocess
import tempfile
import hashlib
import json

SCRIPT_PATH = "/app/investigate.sh"
DEFAULT_LOG_PATH = "/app/logs"
ANSWER_FILE = "/app/answer.txt"

EXPECTED_CULPRIT = "mwilson"

REQUIRED_COMMANDS = ["find", "grep", "awk", "jq", "sort"]

SCRIPT_TIMEOUT = 120


def run_script(log_path=None, timeout=SCRIPT_TIMEOUT):
    """
    Run the investigate.sh script with optional log path argument.
    Returns (return_code, stdout, stderr).
    """
    cmd = [SCRIPT_PATH]
    if log_path:
        cmd.append(log_path)
    
    try:
        _result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        return _result.returncode, _result.stdout, _result.stderr
    except subprocess.TimeoutExpired:
        return -1, "", "Script timed out"
    except Exception as e:
        return -1, "", str(e)


def read_answer_file(path=ANSWER_FILE):
    """Read and return the contents of the answer file."""
    if not os.path.exists(path):
        return None
    with open(path, 'r') as f:
        return f.read().strip()


def get_directory_hash(dir_path):
    """
    Compute a hash representing the directory state.
    Includes file paths, sizes, and modification times.
    """
    state_parts = []
    
    for root, dirs, files in sorted(os.walk(dir_path)):
        for f in sorted(files):
            filepath = os.path.join(root, f)
            relpath = os.path.relpath(filepath, dir_path)
            try:
                stat = os.stat(filepath)
                state_parts.append(f"{relpath}:{stat.st_size}:{stat.st_mtime}")
            except OSError:
                continue
    
    combined = "|".join(state_parts)
    return hashlib.sha256(combined.encode()).hexdigest()


def create_test_logs(log_path, culprit, suspects, crime_location, crime_time):
    """
    Create a test log directory with specified scenario.
    
    Args:
        log_path: Directory to create logs in
        culprit: Username of the guilty party
        suspects: Dict of {username: alibi_location}
        crime_location: Location of the crime
        crime_time: ISO timestamp of the crime
    """
    os.makedirs(log_path, exist_ok=True)
    os.makedirs(os.path.join(log_path, "daily"), exist_ok=True)
    os.makedirs(os.path.join(log_path, "archives"), exist_ok=True)
    
    # Create manifest
    manifest = {
        "crime_location": crime_location,
        "crime_time": crime_time,
        "time_window_minutes": 15
    }
    with open(os.path.join(log_path, "manifest.json"), 'w') as f:
        json.dump(manifest, f)
    
    # Create alibis
    alibis = {user: {"location": loc, "time": crime_time} for user, loc in suspects.items()}
    with open(os.path.join(log_path, "alibis.json"), 'w') as f:
        json.dump(alibis, f)
    
    # Create CSV log - culprit at crime scene
    csv_content = "timestamp,username,location,action\n"
    csv_content += f"{crime_time.replace(':30:', ':28:')},{culprit},{crime_location},badge-scan\n"
    for user, loc in suspects.items():
        if user != culprit:
            csv_content += f"{crime_time},{user},{loc},badge-scan\n"
    
    with open(os.path.join(log_path, "daily", "badge_scans.csv"), 'w') as f:
        f.write(csv_content)
    
    # Create JSON log - more evidence against culprit
    json_logs = []
    json_logs.append({
        "timestamp": crime_time.replace(':30:', ':27:'),
        "username": culprit,
        "location": crime_location,
        "action": "login"
    })
    for user, loc in suspects.items():
        if user != culprit:
            json_logs.append({
                "timestamp": crime_time,
                "username": user,
                "location": loc,
                "action": "activity"
            })
    
    with open(os.path.join(log_path, "access.json"), 'w') as f:
        for log in json_logs:
            f.write(json.dumps(log) + "\n")
    
    return log_path


def create_archived_evidence(log_path, culprit, crime_location, crime_time):
    """Create evidence within compressed archives."""
    archives_dir = os.path.join(log_path, "archives")
    os.makedirs(archives_dir, exist_ok=True)
    
    # Create temp files for archiving
    with tempfile.TemporaryDirectory() as tmpdir:
        # CSV evidence for tar.gz
        csv_file = os.path.join(tmpdir, "archived_evidence.csv")
        with open(csv_file, 'w') as f:
            f.write("timestamp,username,location,action\n")
            f.write(f"{crime_time.replace(':30:', ':29:')},{culprit},{crime_location},door-access\n")
        
        # Create tar.gz
        subprocess.run(
            ["tar", "-czf", os.path.join(archives_dir, "backup.tar.gz"), "-C", tmpdir, "archived_evidence.csv"],
            capture_output=True
        )
        
        # JSON evidence for zip
        json_file = os.path.join(tmpdir, "security.json")
        with open(json_file, 'w') as f:
            evidence = {"timestamp": crime_time.replace(':30:', ':26:'), "username": culprit, "location": crime_location, "action": "keycard"}
            f.write(json.dumps(evidence) + "\n")
        
        # Create zip
        subprocess.run(
            ["zip", "-q", os.path.join(archives_dir, "security.zip"), "-j", json_file],
            capture_output=True
        )


def cleanup_answer_file():
    """Remove answer file if it exists."""
    if os.path.exists(ANSWER_FILE):
        os.remove(ANSWER_FILE)


class TestScriptStructure:
    """Tests for script file structure and requirements."""
    
    def test_script_exists(self):
        """Script file must exist at expected path."""
        assert os.path.exists(SCRIPT_PATH), f"Script not found at {SCRIPT_PATH}"
    
    def test_script_is_executable(self):
        """Script must be executable."""
        assert os.access(SCRIPT_PATH, os.X_OK), f"Script {SCRIPT_PATH} is not executable"
    
    def test_script_has_shebang(self):
        """Script must start with bash shebang."""
        with open(SCRIPT_PATH, 'r') as f:
            first_line = f.readline().strip()
        assert first_line == "#!/bin/bash", f"Script must start with #!/bin/bash, found: {first_line}"
    
    def test_script_contains_default_path(self):
        """Script must contain the literal default path /app/logs."""
        with open(SCRIPT_PATH, 'r') as f:
            content = f.read()
        assert "/app/logs" in content, "Script must contain literal string '/app/logs' for default path"
    
    def test_script_contains_required_commands(self):
        """Script must contain all required shell commands."""
        with open(SCRIPT_PATH, 'r') as f:
            content = f.read()
        
        for cmd in REQUIRED_COMMANDS:
            assert cmd in content, f"Script must contain '{cmd}'"


class TestDirectoryValidation:
    """Tests for log directory validation behavior."""
    
    def test_nonexistent_directory_fails(self):
        """Script should fail when log directory doesn't exist."""
        cleanup_answer_file()
        
        fake_path = "/nonexistent/logs/path"
        returncode, stdout, stderr = run_script(log_path=fake_path)
        
        assert returncode != 0, "Script should exit with non-zero status for nonexistent directory"
        assert "error" in stderr.lower() or "not" in stderr.lower() or "exist" in stderr.lower(), \
            "Script should output error message"
    
    def test_empty_directory_fails(self):
        """Script should fail when directory exists but contains no logs."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            assert returncode != 0, "Script should exit with non-zero status for empty directory"
    
class TestDefaultRepository:
    """Tests for the default /app/logs directory."""
    
    def test_default_logs_correct_culprit(self):
        """Script should identify mwilson as culprit from default logs."""
        cleanup_answer_file()
        
        returncode, stdout, stderr = run_script()
        
        assert returncode == 0, f"Script should succeed with default logs. stderr: {stderr}"
        
        answer = read_answer_file()
        assert answer is not None, "Answer file should exist after successful run"
        assert answer == EXPECTED_CULPRIT, f"Expected culprit '{EXPECTED_CULPRIT}', got '{answer}'"
    
    def test_answer_file_created(self):
        """Script should create answer file at expected location."""
        cleanup_answer_file()
        
        run_script()
        
        assert os.path.exists(ANSWER_FILE), f"Answer file should be created at {ANSWER_FILE}"
    
    def test_answer_file_single_line(self):
        """Answer file should contain single line with username."""
        cleanup_answer_file()
        
        run_script()
        
        with open(ANSWER_FILE, 'r') as f:
            lines = f.readlines()
        
        assert len(lines) == 1, f"Answer file should contain exactly one line, found {len(lines)}"
        assert lines[0].strip() == EXPECTED_CULPRIT, f"Answer should be '{EXPECTED_CULPRIT}'"
    
    def test_answer_file_trimmed(self):
        """Answer should be trimmed of whitespace."""
        cleanup_answer_file()
        
        run_script()
        
        answer = read_answer_file()
        assert answer == answer.strip(), "Answer should not have leading/trailing whitespace"


class TestReadOnlyOperation:
    """Tests to ensure script doesn't modify source logs."""
    
    def test_logs_unchanged_after_execution(self):
        """Log directory should be unchanged after script execution."""
        # Get state before
        state_before = get_directory_hash(DEFAULT_LOG_PATH)
        
        cleanup_answer_file()
        run_script()
        
        # Get state after
        state_after = get_directory_hash(DEFAULT_LOG_PATH)
        
        assert state_before == state_after, "Log directory should not be modified during execution"


class TestLogFormatParsing:
    """Tests for parsing different log formats."""
    
    def test_csv_log_parsing(self):
        """Script should correctly parse CSV format logs."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create minimal test case with only CSV
            create_test_logs(
                tmpdir,
                culprit="csvculprit",
                suspects={"csvculprit": "home", "innocent1": "office"},
                crime_location="server-room",
                crime_time="2024-01-15T14:30:00Z"
            )
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "csvculprit", f"Should identify csvculprit from CSV logs, got: {answer}"
    
    def test_json_log_parsing(self):
        """Script should correctly parse JSON format logs."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            os.makedirs(tmpdir, exist_ok=True)
            
            # Create manifest and alibis
            manifest = {"crime_location": "datacenter", "crime_time": "2024-02-20T10:00:00Z", "time_window_minutes": 15}
            alibis = {"jsonculprit": {"location": "cafeteria", "time": "2024-02-20T10:00:00Z"},
                     "innocent": {"location": "office", "time": "2024-02-20T10:00:00Z"}}
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Create JSON log with evidence
            with open(os.path.join(tmpdir, "access.json"), 'w') as f:
                f.write('{"timestamp": "2024-02-20T09:58:00Z", "username": "jsonculprit", "location": "datacenter", "action": "login"}\n')
                f.write('{"timestamp": "2024-02-20T10:00:00Z", "username": "innocent", "location": "office", "action": "login"}\n')
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "jsonculprit", f"Should identify jsonculprit from JSON logs, got: {answer}"
    
    def test_apache_log_parsing(self):
        """Script should correctly parse Apache combined log format."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            os.makedirs(tmpdir, exist_ok=True)
            
            # Create manifest and alibis
            manifest = {"crime_location": "admin", "crime_time": "2024-03-10T16:00:00Z", "time_window_minutes": 15}
            alibis = {"apacheculprit": {"location": "lobby", "time": "2024-03-10T16:00:00Z"},
                     "gooduser": {"location": "parking", "time": "2024-03-10T16:00:00Z"}}
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Create Apache log with evidence
            with open(os.path.join(tmpdir, "access.log"), 'w') as f:
                f.write('192.168.1.100 - apacheculprit [10/Mar/2024:15:58:00 +0000] "GET /admin/console HTTP/1.1" 200 1234\n')
                f.write('192.168.1.101 - gooduser [10/Mar/2024:16:00:00 +0000] "GET /parking/status HTTP/1.1" 200 5678\n')
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "apacheculprit", f"Should identify apacheculprit from Apache logs, got: {answer}"


class TestArchiveExtraction:
    """Tests for extracting logs from compressed archives."""
    
    def test_tar_gz_extraction(self):
        """Script should extract and parse logs from tar.gz archives."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            os.makedirs(os.path.join(tmpdir, "archives"), exist_ok=True)
            
            # Create manifest and alibis in main directory
            manifest = {"crime_location": "vault", "crime_time": "2024-04-01T12:00:00Z", "time_window_minutes": 15}
            alibis = {"tarculprit": {"location": "office", "time": "2024-04-01T12:00:00Z"}}
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Create CSV to archive
            with tempfile.TemporaryDirectory() as archivedir:
                csv_file = os.path.join(archivedir, "evidence.csv")
                with open(csv_file, 'w') as f:
                    f.write("timestamp,username,location,action\n")
                    f.write("2024-04-01T11:58:00Z,tarculprit,vault,badge-scan\n")
                
                subprocess.run(
                    ["tar", "-czf", os.path.join(tmpdir, "archives", "backup.tar.gz"), "-C", archivedir, "evidence.csv"],
                    capture_output=True
                )
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "tarculprit", f"Should identify tarculprit from tar.gz archive, got: {answer}"
    
    def test_zip_extraction(self):
        """Script should extract and parse logs from zip archives."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            os.makedirs(os.path.join(tmpdir, "archives"), exist_ok=True)
            
            # Create manifest and alibis
            manifest = {"crime_location": "lab", "crime_time": "2024-05-15T09:00:00Z", "time_window_minutes": 15}
            alibis = {"zipculprit": {"location": "home", "time": "2024-05-15T09:00:00Z"}}
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Create JSON to archive
            with tempfile.TemporaryDirectory() as archivedir:
                json_file = os.path.join(archivedir, "evidence.json")
                with open(json_file, 'w') as f:
                    f.write('{"timestamp": "2024-05-15T08:58:00Z", "username": "zipculprit", "location": "lab", "action": "access"}\n')
                
                subprocess.run(
                    ["zip", "-q", os.path.join(tmpdir, "archives", "evidence.zip"), "-j", json_file],
                    capture_output=True
                )
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "zipculprit", f"Should identify zipculprit from zip archive, got: {answer}"
    
    def test_gzip_single_file_extraction(self):
        """Script should extract and parse gzipped single files."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create manifest and alibis
            manifest = {"crime_location": "warehouse", "crime_time": "2024-06-20T14:00:00Z", "time_window_minutes": 15}
            alibis = {"gzculprit": {"location": "meeting", "time": "2024-06-20T14:00:00Z"}}
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Create gzipped log file
            log_content = "timestamp,username,location,action\n2024-06-20T13:58:00Z,gzculprit,warehouse,entry\n"
            with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
                f.write(log_content)
                temp_csv = f.name
            
            subprocess.run(
                ["gzip", "-c", temp_csv],
                stdout=open(os.path.join(tmpdir, "access.csv.gz"), 'wb'),
                capture_output=False
            )
            os.unlink(temp_csv)
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "gzculprit", f"Should identify gzculprit from gzipped file, got: {answer}"


class TestNestedDirectories:
    """Tests for handling nested directory structures."""
    
    def test_deeply_nested_logs(self):
        """Script should find logs in deeply nested directories."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create deeply nested structure
            deep_dir = os.path.join(tmpdir, "level1", "level2", "level3", "level4")
            os.makedirs(deep_dir, exist_ok=True)
            
            # Create manifest and alibis at root
            manifest = {"crime_location": "basement", "crime_time": "2024-07-25T20:00:00Z", "time_window_minutes": 15}
            alibis = {"deepculprit": {"location": "rooftop", "time": "2024-07-25T20:00:00Z"}}
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Create evidence in deep directory
            with open(os.path.join(deep_dir, "deep_evidence.csv"), 'w') as f:
                f.write("timestamp,username,location,action\n")
                f.write("2024-07-25T19:58:00Z,deepculprit,basement,badge-scan\n")
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "deepculprit", f"Should identify deepculprit from nested directory, got: {answer}"


class TestRuntimeCommandExecution:
    """Tests to verify commands are actually executed at runtime."""
    
    def test_find_command_executed(self):
        """Verify find command is actually executed."""
        cleanup_answer_file()
        
        # Run with strace or check via side effects
        returncode, stdout, stderr = run_script()
        
        # If script succeeds, find must have been executed to locate files
        assert returncode == 0, "Script should succeed, indicating find was used"
    
    def test_jq_command_executed(self):
        """Verify jq command is actually executed for JSON parsing."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create JSON-only test case
            manifest = {"crime_location": "office", "crime_time": "2024-08-01T10:00:00Z", "time_window_minutes": 15}
            alibis = {"jqtestuser": {"location": "home", "time": "2024-08-01T10:00:00Z"}}
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Create JSON log
            with open(os.path.join(tmpdir, "events.json"), 'w') as f:
                f.write('{"timestamp": "2024-08-01T09:58:00Z", "username": "jqtestuser", "location": "office", "action": "login"}\n')
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "jqtestuser", f"jq must be used to parse JSON, got: {answer}"


class TestEdgeCases:
    """Tests for edge cases and error handling."""
    
    def test_multiple_suspects_single_culprit(self):
        """Script should identify single culprit among multiple suspects."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create scenario with many suspects but one culprit
            manifest = {"crime_location": "safe-room", "crime_time": "2024-09-10T15:00:00Z", "time_window_minutes": 15}
            alibis = {
                "suspect1": {"location": "cafeteria", "time": "2024-09-10T15:00:00Z"},
                "suspect2": {"location": "parking", "time": "2024-09-10T15:00:00Z"},
                "realculprit": {"location": "gym", "time": "2024-09-10T15:00:00Z"},
                "suspect3": {"location": "office", "time": "2024-09-10T15:00:00Z"},
            }
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Create logs - only realculprit at crime scene
            with open(os.path.join(tmpdir, "access.csv"), 'w') as f:
                f.write("timestamp,username,location,action\n")
                f.write("2024-09-10T15:00:00Z,suspect1,cafeteria,badge-scan\n")
                f.write("2024-09-10T15:00:00Z,suspect2,parking,badge-scan\n")
                f.write("2024-09-10T14:58:00Z,realculprit,safe-room,badge-scan\n")
                f.write("2024-09-10T15:00:00Z,suspect3,office,badge-scan\n")
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "realculprit", f"Should identify realculprit among multiple suspects, got: {answer}"
    
    def test_decoy_data_ignored(self):
        """Script should ignore irrelevant users not in alibis."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            manifest = {"crime_location": "evidence-room", "crime_time": "2024-10-05T11:00:00Z", "time_window_minutes": 15}
            alibis = {"actualculprit": {"location": "break-room", "time": "2024-10-05T11:00:00Z"}}
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Create logs with decoy users at crime scene
            with open(os.path.join(tmpdir, "access.csv"), 'w') as f:
                f.write("timestamp,username,location,action\n")
                f.write("2024-10-05T10:58:00Z,decoyuser1,evidence-room,badge-scan\n")
                f.write("2024-10-05T10:59:00Z,decoyuser2,evidence-room,badge-scan\n")
                f.write("2024-10-05T10:57:00Z,actualculprit,evidence-room,badge-scan\n")
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "actualculprit", f"Should identify actualculprit ignoring decoys, got: {answer}"


class TestDynamicExtraction:
    """Tests to ensure script dynamically reads logs (not hardcoded)."""
    
    def test_different_culprit_name(self):
        """Script should work with different culprit names."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            unique_culprit = "uniqueculprit12345"
            
            manifest = {"crime_location": "test-room", "crime_time": "2024-11-11T11:11:00Z", "time_window_minutes": 15}
            alibis = {unique_culprit: {"location": "elsewhere", "time": "2024-11-11T11:11:00Z"}}
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            with open(os.path.join(tmpdir, "access.csv"), 'w') as f:
                f.write("timestamp,username,location,action\n")
                f.write(f"2024-11-11T11:09:00Z,{unique_culprit},test-room,badge-scan\n")
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == unique_culprit, f"Should identify unique culprit '{unique_culprit}', got: {answer}"
    
    def test_different_crime_location(self):
        """Script should work with different crime locations."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            unique_location = "secret-underground-bunker"
            
            manifest = {"crime_location": unique_location, "crime_time": "2024-12-25T00:00:00Z", "time_window_minutes": 15}
            alibis = {"locationtest": {"location": "north-pole", "time": "2024-12-25T00:00:00Z"}}
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            with open(os.path.join(tmpdir, "access.csv"), 'w') as f:
                f.write("timestamp,username,location,action\n")
                f.write(f"2024-12-24T23:58:00Z,locationtest,{unique_location},badge-scan\n")
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "locationtest", f"Should work with unique location, got: {answer}"

class TestTemporaryDirectoryHandling:
    """Tests for temporary directory usage and cleanup."""
    
    def test_temp_directory_cleaned_up(self):
        """Script should clean up temporary extraction directories."""
        cleanup_answer_file()
        
        # Get list of temp directories before
        temp_base = tempfile.gettempdir()
        dirs_before = set(os.listdir(temp_base))
        
        returncode, stdout, stderr = run_script()
        
        # Get list of temp directories after
        dirs_after = set(os.listdir(temp_base))
        
        # Any new directories created should be cleaned up
        new_dirs = dirs_after - dirs_before
        # Filter for directories that look like they were created by the script
        script_temp_dirs = [d for d in new_dirs if 'log' in d.lower() or 'extract' in d.lower() or 'tmp' in d.lower()]
        
        assert len(script_temp_dirs) == 0, f"Temporary directories not cleaned up: {script_temp_dirs}"
    
    def test_temp_directory_used_for_extraction(self):
        """Script should use temporary directory for archive extraction."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            os.makedirs(os.path.join(tmpdir, "archives"), exist_ok=True)
            
            manifest = {"crime_location": "vault", "crime_time": "2024-04-01T12:00:00Z", "time_window_minutes": 15}
            alibis = {"temptest": {"location": "office", "time": "2024-04-01T12:00:00Z"}}
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Create archive with evidence
            with tempfile.TemporaryDirectory() as archivedir:
                csv_file = os.path.join(archivedir, "evidence.csv")
                with open(csv_file, 'w') as f:
                    f.write("timestamp,username,location,action\n")
                    f.write("2024-04-01T11:58:00Z,temptest,vault,badge-scan\n")
                
                subprocess.run(
                    ["tar", "-czf", os.path.join(tmpdir, "archives", "backup.tar.gz"), "-C", archivedir, "evidence.csv"],
                    capture_output=True
                )
            
            # Get directory state before
            state_before = get_directory_hash(tmpdir)
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            # Verify log directory unchanged (extraction happened elsewhere)
            state_after = get_directory_hash(tmpdir)
            assert state_before == state_after, "Archives should be extracted to temp directory, not source"
            
            answer = read_answer_file()
            assert answer == "temptest", f"Should still identify culprit from extracted archive, got: {answer}"


class TestJSONArrayParsing:
    """Tests for parsing JSON array format (not just JSON Lines)."""
    
    def test_json_array_format(self):
        """Script should correctly parse JSON array format logs."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            manifest = {"crime_location": "server-room", "crime_time": "2024-02-20T10:00:00Z", "time_window_minutes": 15}
            alibis = {
                "arrayculprit": {"location": "cafeteria", "time": "2024-02-20T10:00:00Z"},
                "innocent": {"location": "office", "time": "2024-02-20T10:00:00Z"}
            }
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Create JSON ARRAY format (not JSON Lines)
            json_array = [
                {"timestamp": "2024-02-20T09:58:00Z", "username": "arrayculprit", "location": "server-room", "action": "login"},
                {"timestamp": "2024-02-20T10:00:00Z", "username": "innocent", "location": "office", "action": "login"}
            ]
            
            with open(os.path.join(tmpdir, "access.json"), 'w') as f:
                json.dump(json_array, f)
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "arrayculprit", f"Should identify arrayculprit from JSON array format, got: {answer}"
    
    def test_mixed_json_formats(self):
        """Script should handle both JSON array and JSON Lines in same directory."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            manifest = {"crime_location": "lab", "crime_time": "2024-03-15T14:00:00Z", "time_window_minutes": 15}
            alibis = {"mixedculprit": {"location": "lobby", "time": "2024-03-15T14:00:00Z"}}
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # JSON Lines format
            with open(os.path.join(tmpdir, "events.json"), 'w') as f:
                f.write('{"timestamp": "2024-03-15T13:50:00Z", "username": "mixedculprit", "location": "lobby", "action": "entry"}\n')
            
            # JSON Array format with crime evidence
            json_array = [
                {"timestamp": "2024-03-15T13:58:00Z", "username": "mixedculprit", "location": "lab", "action": "access"}
            ]
            with open(os.path.join(tmpdir, "access_array.json"), 'w') as f:
                json.dump(json_array, f)
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "mixedculprit", f"Should handle mixed JSON formats, got: {answer}"

class TestRequiredCommandExecution:
    """Tests to verify all required commands are actually executed."""

    def test_find_command_executed(self):
        """Verify find command is actually executed."""
        cleanup_answer_file()

        with tempfile.TemporaryDirectory() as tmpdir:
            bin_dir = os.path.join(tmpdir, "bin")
            os.makedirs(bin_dir)

            log_file = os.path.join(tmpdir, "find_called.txt")
            wrapper = os.path.join(bin_dir, "find")
            with open(wrapper, 'w') as f:
                f.write("#!/bin/bash\n")
                f.write(f"echo 'find_executed' >> {log_file}\n")
                f.write('exec /usr/bin/find "$@"\n')
            os.chmod(wrapper, 0o755)

            logs_dir = os.path.join(tmpdir, "logs")
            create_test_logs(
                logs_dir,
                culprit="findtest",
                suspects={"findtest": "home", "other": "office"},
                crime_location="server-room",
                crime_time="2024-01-15T14:30:00Z"
            )

            env = os.environ.copy()
            env['PATH'] = f"{bin_dir}:{env['PATH']}"

            subprocess.run([SCRIPT_PATH, logs_dir], capture_output=True, text=True, env=env, timeout=SCRIPT_TIMEOUT)

            assert os.path.exists(log_file), "find command was not executed"
            with open(log_file, 'r') as f:
                assert 'find_executed' in f.read(), "find command was not executed"

    def test_grep_command_executed(self):
        """Verify grep command is actually executed."""
        cleanup_answer_file()

        with tempfile.TemporaryDirectory() as tmpdir:
            bin_dir = os.path.join(tmpdir, "bin")
            os.makedirs(bin_dir)

            log_file = os.path.join(tmpdir, "grep_called.txt")
            wrapper = os.path.join(bin_dir, "grep")
            with open(wrapper, 'w') as f:
                f.write("#!/bin/bash\n")
                f.write(f"echo 'grep_executed' >> {log_file}\n")
                f.write('exec /usr/bin/grep "$@"\n')
            os.chmod(wrapper, 0o755)

            logs_dir = os.path.join(tmpdir, "logs")
            create_test_logs(
                logs_dir,
                culprit="greptest",
                suspects={"greptest": "home", "other": "office"},
                crime_location="server-room",
                crime_time="2024-01-15T14:30:00Z"
            )

            env = os.environ.copy()
            env['PATH'] = f"{bin_dir}:{env['PATH']}"

            subprocess.run([SCRIPT_PATH, logs_dir], capture_output=True, text=True, env=env, timeout=SCRIPT_TIMEOUT)

            assert os.path.exists(log_file), "grep command was not executed"
            with open(log_file, 'r') as f:
                assert 'grep_executed' in f.read(), "grep command was not executed"

    def test_awk_command_executed(self):
        """Verify awk command is actually executed."""
        cleanup_answer_file()

        with tempfile.TemporaryDirectory() as tmpdir:
            bin_dir = os.path.join(tmpdir, "bin")
            os.makedirs(bin_dir)

            log_file = os.path.join(tmpdir, "awk_called.txt")
            wrapper = os.path.join(bin_dir, "awk")
            with open(wrapper, 'w') as f:
                f.write("#!/bin/bash\n")
                f.write(f"echo 'awk_executed' >> {log_file}\n")
                f.write('exec /usr/bin/awk "$@"\n')
            os.chmod(wrapper, 0o755)

            logs_dir = os.path.join(tmpdir, "logs")
            os.makedirs(logs_dir, exist_ok=True)

            manifest = {"crime_location": "admin", "crime_time": "2024-03-10T16:00:00Z", "time_window_minutes": 15}
            alibis = {"awktest": {"location": "lobby", "time": "2024-03-10T16:00:00Z"}}

            with open(os.path.join(logs_dir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(logs_dir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)

            with open(os.path.join(logs_dir, "access.log"), 'w') as f:
                f.write('192.168.1.100 - awktest [10/Mar/2024:15:58:00 +0000] "GET /admin HTTP/1.1" 200 1234\n')

            env = os.environ.copy()
            env['PATH'] = f"{bin_dir}:{env['PATH']}"

            subprocess.run([SCRIPT_PATH, logs_dir], capture_output=True, text=True, env=env, timeout=SCRIPT_TIMEOUT)

            assert os.path.exists(log_file), "awk command was not executed"
            with open(log_file, 'r') as f:
                assert 'awk_executed' in f.read(), "awk command was not executed"

    def test_jq_command_executed(self):
        """Verify jq command is actually executed."""
        cleanup_answer_file()

        with tempfile.TemporaryDirectory() as tmpdir:
            bin_dir = os.path.join(tmpdir, "bin")
            os.makedirs(bin_dir)

            log_file = os.path.join(tmpdir, "jq_called.txt")
            wrapper = os.path.join(bin_dir, "jq")
            with open(wrapper, 'w') as f:
                f.write("#!/bin/bash\n")
                f.write(f"echo 'jq_executed' >> {log_file}\n")
                f.write('exec /usr/bin/jq "$@"\n')
            os.chmod(wrapper, 0o755)

            logs_dir = os.path.join(tmpdir, "logs")
            os.makedirs(logs_dir, exist_ok=True)

            manifest = {"crime_location": "office", "crime_time": "2024-08-01T10:00:00Z", "time_window_minutes": 15}
            alibis = {"jqtest": {"location": "home", "time": "2024-08-01T10:00:00Z"}}

            with open(os.path.join(logs_dir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(logs_dir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)

            with open(os.path.join(logs_dir, "events.json"), 'w') as f:
                f.write('{"timestamp": "2024-08-01T09:58:00Z", "username": "jqtest", "location": "office", "action": "login"}\n')

            env = os.environ.copy()
            env['PATH'] = f"{bin_dir}:{env['PATH']}"

            subprocess.run([SCRIPT_PATH, logs_dir], capture_output=True, text=True, env=env, timeout=SCRIPT_TIMEOUT)

            assert os.path.exists(log_file), "jq command was not executed"
            with open(log_file, 'r') as f:
                assert 'jq_executed' in f.read(), "jq command was not executed"

    def test_sort_command_executed(self):
        """Verify sort command is actually executed."""
        cleanup_answer_file()

        with tempfile.TemporaryDirectory() as tmpdir:
            bin_dir = os.path.join(tmpdir, "bin")
            os.makedirs(bin_dir)

            log_file = os.path.join(tmpdir, "sort_called.txt")
            wrapper = os.path.join(bin_dir, "sort")
            with open(wrapper, 'w') as f:
                f.write("#!/bin/bash\n")
                f.write(f"echo 'sort_executed' >> {log_file}\n")
                f.write('exec /usr/bin/sort "$@"\n')
            os.chmod(wrapper, 0o755)

            logs_dir = os.path.join(tmpdir, "logs")
            create_test_logs(
                logs_dir,
                culprit="sorttest",
                suspects={"sorttest": "home", "other": "office"},
                crime_location="server-room",
                crime_time="2024-01-15T14:30:00Z"
            )

            env = os.environ.copy()
            env['PATH'] = f"{bin_dir}:{env['PATH']}"

            subprocess.run([SCRIPT_PATH, logs_dir], capture_output=True, text=True, env=env, timeout=SCRIPT_TIMEOUT)

            assert os.path.exists(log_file), "sort command was not executed"
            with open(log_file, 'r') as f:
                assert 'sort_executed' in f.read(), "sort command was not executed"

class TestNestedArchiveExtraction:
    """Tests for handling nested compressed archives."""
    
    def test_nested_zip_in_tar_extraction(self):
        """Script should extract zip within tar.gz."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            logs_dir = os.path.join(tmpdir, "logs")
            os.makedirs(logs_dir, exist_ok=True)
            
            manifest = {"crime_location": "lab", "crime_time": "2024-05-15T09:00:00Z", "time_window_minutes": 15}
            alibis = {"mixedculprit": {"location": "home", "time": "2024-05-15T09:00:00Z"}}
            
            with open(os.path.join(logs_dir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(logs_dir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            with tempfile.TemporaryDirectory() as build_dir:
                # Create evidence JSON
                json_file = os.path.join(build_dir, "evidence.json")
                with open(json_file, 'w') as f:
                    f.write('{"timestamp": "2024-05-15T08:58:00Z", "username": "mixedculprit", "location": "lab", "action": "access"}\n')
                
                # Create inner.zip
                inner_zip = os.path.join(build_dir, "inner.zip")
                subprocess.run(["zip", "-q", inner_zip, "-j", json_file], capture_output=True)
                
                # Create outer.tar.gz containing inner.zip
                subprocess.run(
                    ["tar", "-czf", os.path.join(logs_dir, "outer.tar.gz"), "-C", build_dir, "inner.zip"],
                    capture_output=True
                )
            
            returncode, stdout, stderr = run_script(log_path=logs_dir)
            
            answer = read_answer_file()
            assert answer == "mixedculprit", f"Should identify culprit from nested zip in tar, got: {answer}"                

class TestMissingRequiredFiles:
    """Tests for handling missing manifest.json and alibis.json files."""
    
    def test_missing_manifest_fails(self):
        """Script should exit non-zero when manifest.json is missing."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create alibis but NO manifest
            alibis = {"testuser": {"location": "home", "time": "2024-01-15T14:30:00Z"}}
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Create a valid log file
            with open(os.path.join(tmpdir, "access.csv"), 'w') as f:
                f.write("timestamp,username,location,action\n")
                f.write("2024-01-15T14:28:00Z,testuser,server-room,badge-scan\n")
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            assert returncode != 0, "Script should exit with non-zero status when manifest.json is missing"
    
    def test_missing_alibis_fails(self):
        """Script should exit non-zero when alibis.json is missing."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create manifest but NO alibis
            manifest = {
                "crime_location": "server-room",
                "crime_time": "2024-01-15T14:30:00Z",
                "time_window_minutes": 15
            }
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            
            # Create a valid log file
            with open(os.path.join(tmpdir, "access.csv"), 'w') as f:
                f.write("timestamp,username,location,action\n")
                f.write("2024-01-15T14:28:00Z,testuser,server-room,badge-scan\n")
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            assert returncode != 0, "Script should exit with non-zero status when alibis.json is missing"
    
    def test_missing_both_manifest_and_alibis_fails(self):
        """Script should exit non-zero when both manifest.json and alibis.json are missing."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create only a log file, no manifest or alibis
            with open(os.path.join(tmpdir, "access.csv"), 'w') as f:
                f.write("timestamp,username,location,action\n")
                f.write("2024-01-15T14:28:00Z,testuser,server-room,badge-scan\n")
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            assert returncode != 0, "Script should exit with non-zero status when manifest.json and alibis.json are missing"


class TestIrregularLogLines:
    """Tests for handling malformed or irregular log entries."""
    
    def test_malformed_csv_lines_skipped(self):
        """Script should skip malformed CSV lines and still identify culprit."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            manifest = {"crime_location": "server-room", "crime_time": "2024-01-15T14:30:00Z", "time_window_minutes": 15}
            alibis = {"validuser": {"location": "home", "time": "2024-01-15T14:30:00Z"}}
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Create CSV with malformed lines mixed in
            with open(os.path.join(tmpdir, "access.csv"), 'w') as f:
                f.write("timestamp,username,location,action\n")
                f.write("this is not a valid csv line\n")
                f.write("2024-01-15T14:28:00Z,validuser,server-room,badge-scan\n")
                f.write("incomplete,line\n")
                f.write(",,,\n")
                f.write("another invalid line without proper fields\n")
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "validuser", f"Should identify validuser despite malformed CSV lines, got: {answer}"
    
    def test_malformed_json_lines_skipped(self):
        """Script should skip malformed JSON lines and still identify culprit."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            manifest = {"crime_location": "datacenter", "crime_time": "2024-02-20T10:00:00Z", "time_window_minutes": 15}
            alibis = {"jsonuser": {"location": "cafeteria", "time": "2024-02-20T10:00:00Z"}}
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Create JSON log with malformed lines
            with open(os.path.join(tmpdir, "access.json"), 'w') as f:
                f.write('{"timestamp": "2024-02-20T09:58:00Z", "username": "jsonuser", "location": "datacenter", "action": "login"}\n')
                f.write('this is not valid json\n')
                f.write('{incomplete json object\n')
                f.write('{"missing": "required fields"}\n')
                f.write('\n')  # empty line
                f.write('{"timestamp": "2024-02-20T10:00:00Z", "username": "otheruser", "location": "office"}\n')
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "jsonuser", f"Should identify jsonuser despite malformed JSON lines, got: {answer}"
    
    def test_malformed_apache_lines_skipped(self):
        """Script should skip malformed Apache log lines and still identify culprit."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            manifest = {"crime_location": "admin", "crime_time": "2024-03-10T16:00:00Z", "time_window_minutes": 15}
            alibis = {"apacheuser": {"location": "lobby", "time": "2024-03-10T16:00:00Z"}}
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Create Apache log with malformed lines
            with open(os.path.join(tmpdir, "access.log"), 'w') as f:
                f.write('192.168.1.100 - apacheuser [10/Mar/2024:15:58:00 +0000] "GET /admin HTTP/1.1" 200 1234\n')
                f.write('not a valid apache log line\n')
                f.write('192.168.1.100 - - [invalid date format] "GET /test HTTP/1.1" 200 0\n')
                f.write('\n')  # empty line
                f.write('partial log entry without all fields\n')
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "apacheuser", f"Should identify apacheuser despite malformed Apache lines, got: {answer}"
    
    def test_mixed_format_with_irregular_lines(self):
        """Script should handle multiple formats with irregular lines throughout."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            manifest = {"crime_location": "vault", "crime_time": "2024-04-15T12:00:00Z", "time_window_minutes": 15}
            alibis = {"mixeduser": {"location": "office", "time": "2024-04-15T12:00:00Z"}}
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # CSV with irregularities
            with open(os.path.join(tmpdir, "badges.csv"), 'w') as f:
                f.write("timestamp,username,location,action\n")
                f.write("corrupted line here\n")
                f.write("2024-04-15T11:58:00Z,mixeduser,vault,badge-scan\n")
            
            # JSON with irregularities
            with open(os.path.join(tmpdir, "events.json"), 'w') as f:
                f.write('not json at all\n')
                f.write('{"timestamp": "2024-04-15T12:00:00Z", "username": "otheruser", "location": "office", "action": "login"}\n')
            
            # Apache with irregularities
            with open(os.path.join(tmpdir, "http.log"), 'w') as f:
                f.write('random garbage line\n')
                f.write('192.168.1.50 - mixeduser [15/Apr/2024:11:59:00 +0000] "GET /vault HTTP/1.1" 200 100\n')
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "mixeduser", f"Should identify mixeduser despite irregular lines across formats, got: {answer}"
    
    def test_empty_lines_handled(self):
        """Script should handle files with empty lines."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            manifest = {"crime_location": "lab", "crime_time": "2024-05-20T14:00:00Z", "time_window_minutes": 15}
            alibis = {"emptylineuser": {"location": "home", "time": "2024-05-20T14:00:00Z"}}
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # CSV with many empty lines
            with open(os.path.join(tmpdir, "access.csv"), 'w') as f:
                f.write("timestamp,username,location,action\n")
                f.write("\n")
                f.write("\n")
                f.write("2024-05-20T13:58:00Z,emptylineuser,lab,badge-scan\n")
                f.write("\n")
                f.write("\n")
                f.write("\n")
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "emptylineuser", f"Should identify emptylineuser despite empty lines, got: {answer}"
    
    def test_whitespace_only_lines_handled(self):
        """Script should handle files with whitespace-only lines."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            manifest = {"crime_location": "garage", "crime_time": "2024-06-10T09:00:00Z", "time_window_minutes": 15}
            alibis = {"whitespaceuser": {"location": "meeting", "time": "2024-06-10T09:00:00Z"}}
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # CSV with whitespace lines
            with open(os.path.join(tmpdir, "access.csv"), 'w') as f:
                f.write("timestamp,username,location,action\n")
                f.write("   \n")
                f.write("\t\t\n")
                f.write("2024-06-10T08:58:00Z,whitespaceuser,garage,badge-scan\n")
                f.write("  \t  \n")
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "whitespaceuser", f"Should identify whitespaceuser despite whitespace lines, got: {answer}"

class TestInvalidJSONHandling:
    """Tests for handling invalid JSON in manifest.json and alibis.json."""
    
    def test_malformed_manifest_json_fails(self):
        """Script should exit non-zero when manifest.json contains invalid JSON."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create valid alibis
            alibis = {"testuser": {"location": "home", "time": "2024-01-15T14:30:00Z"}}
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Create INVALID manifest.json
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                f.write('{"crime_location": "server-room", "crime_time": INVALID JSON HERE}')
            
            # Create a valid log file
            with open(os.path.join(tmpdir, "access.csv"), 'w') as f:
                f.write("timestamp,username,location,action\n")
                f.write("2024-01-15T14:28:00Z,testuser,server-room,badge-scan\n")
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            assert returncode != 0, "Script should exit non-zero when manifest.json is malformed"
    
    def test_malformed_alibis_json_fails(self):
        """Script should exit non-zero when alibis.json contains invalid JSON."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create valid manifest
            manifest = {
                "crime_location": "server-room",
                "crime_time": "2024-01-15T14:30:00Z",
                "time_window_minutes": 15
            }
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            
            # Create INVALID alibis.json
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                f.write('{"testuser": {"location": "home" MISSING BRACKET')
            
            # Create a valid log file
            with open(os.path.join(tmpdir, "access.csv"), 'w') as f:
                f.write("timestamp,username,location,action\n")
                f.write("2024-01-15T14:28:00Z,testuser,server-room,badge-scan\n")
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            assert returncode != 0, "Script should exit non-zero when alibis.json is malformed"
    
    def test_empty_manifest_json_fails(self):
        """Script should exit non-zero when manifest.json is empty."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create valid alibis
            alibis = {"testuser": {"location": "home", "time": "2024-01-15T14:30:00Z"}}
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Create empty manifest.json
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                f.write('')
            
            # Create a valid log file
            with open(os.path.join(tmpdir, "access.csv"), 'w') as f:
                f.write("timestamp,username,location,action\n")
                f.write("2024-01-15T14:28:00Z,testuser,server-room,badge-scan\n")
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            assert returncode != 0, "Script should exit non-zero when manifest.json is empty"
    
    def test_empty_alibis_json_fails(self):
        """Script should exit non-zero when alibis.json is empty."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create valid manifest
            manifest = {
                "crime_location": "server-room",
                "crime_time": "2024-01-15T14:30:00Z",
                "time_window_minutes": 15
            }
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            
            # Create empty alibis.json
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                f.write('')
            
            # Create a valid log file
            with open(os.path.join(tmpdir, "access.csv"), 'w') as f:
                f.write("timestamp,username,location,action\n")
                f.write("2024-01-15T14:28:00Z,testuser,server-room,badge-scan\n")
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            assert returncode != 0, "Script should exit non-zero when alibis.json is empty"
    
    def test_manifest_missing_required_fields_fails(self):
        """Script should exit non-zero when manifest.json is missing required fields."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create valid alibis
            alibis = {"testuser": {"location": "home", "time": "2024-01-15T14:30:00Z"}}
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Create manifest missing crime_location
            manifest = {
                "crime_time": "2024-01-15T14:30:00Z",
                "time_window_minutes": 15
            }
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            
            # Create a valid log file
            with open(os.path.join(tmpdir, "access.csv"), 'w') as f:
                f.write("timestamp,username,location,action\n")
                f.write("2024-01-15T14:28:00Z,testuser,server-room,badge-scan\n")
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            assert returncode != 0, "Script should exit non-zero when manifest.json is missing required fields"


class TestNoParseableLogsDirectory:
    """Tests for directories with files but no parseable log files."""
    
    def test_directory_with_only_text_files_fails(self):
        """Script should fail when directory has files but none are parseable logs."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create valid manifest and alibis
            manifest = {
                "crime_location": "server-room",
                "crime_time": "2024-01-15T14:30:00Z",
                "time_window_minutes": 15
            }
            alibis = {"testuser": {"location": "home", "time": "2024-01-15T14:30:00Z"}}
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Create non-log files only
            with open(os.path.join(tmpdir, "readme.txt"), 'w') as f:
                f.write("This is just a readme file\n")
            with open(os.path.join(tmpdir, "notes.md"), 'w') as f:
                f.write("# Some notes\nNothing useful here\n")
            with open(os.path.join(tmpdir, "data.xml"), 'w') as f:
                f.write("<root><item>not a log</item></root>\n")
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            assert returncode != 0, "Script should exit non-zero when no parseable log files exist"
    
    def test_directory_with_only_binary_files_fails(self):
        """Script should fail when directory contains only binary files."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create valid manifest and alibis
            manifest = {
                "crime_location": "server-room",
                "crime_time": "2024-01-15T14:30:00Z",
                "time_window_minutes": 15
            }
            alibis = {"testuser": {"location": "home", "time": "2024-01-15T14:30:00Z"}}
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Create binary file
            with open(os.path.join(tmpdir, "data.bin"), 'wb') as f:
                f.write(b'\x00\x01\x02\x03\x04\x05')
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            assert returncode != 0, "Script should exit non-zero when only binary files exist"
    
    def test_directory_with_empty_log_files_fails(self):
        """Script should fail when log files exist but are all empty."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create valid manifest and alibis
            manifest = {
                "crime_location": "server-room",
                "crime_time": "2024-01-15T14:30:00Z",
                "time_window_minutes": 15
            }
            alibis = {"testuser": {"location": "home", "time": "2024-01-15T14:30:00Z"}}
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Create empty log files
            with open(os.path.join(tmpdir, "access.csv"), 'w') as f:
                pass  # empty file
            with open(os.path.join(tmpdir, "events.json"), 'w') as f:
                pass  # empty file
            with open(os.path.join(tmpdir, "http.log"), 'w') as f:
                pass  # empty file
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            assert returncode != 0, "Script should exit non-zero when all log files are empty"
    
    def test_directory_with_only_headers_fails(self):
        """Script should fail when CSV files contain only headers."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create valid manifest and alibis
            manifest = {
                "crime_location": "server-room",
                "crime_time": "2024-01-15T14:30:00Z",
                "time_window_minutes": 15
            }
            alibis = {"testuser": {"location": "home", "time": "2024-01-15T14:30:00Z"}}
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Create CSV with only header
            with open(os.path.join(tmpdir, "access.csv"), 'w') as f:
                f.write("timestamp,username,location,action\n")
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            assert returncode != 0, "Script should exit non-zero when CSV files contain only headers"


class TestTimestampNormalization:
    """Tests to verify timestamp normalization and time window calculations."""
    
    def test_timestamp_at_exact_window_boundary_included(self):
        """Culprit should be identified when timestamp is exactly at window boundary."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Crime at 14:30, window is 15 minutes
            # Log entry at 14:15 is exactly 15 minutes before - should be included
            manifest = {
                "crime_location": "server-room",
                "crime_time": "2024-01-15T14:30:00Z",
                "time_window_minutes": 15
            }
            alibis = {"boundaryuser": {"location": "home", "time": "2024-01-15T14:30:00Z"}}
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Entry at exactly 15 minutes before crime time
            with open(os.path.join(tmpdir, "access.csv"), 'w') as f:
                f.write("timestamp,username,location,action\n")
                f.write("2024-01-15T14:15:00Z,boundaryuser,server-room,badge-scan\n")
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "boundaryuser", f"Should identify boundaryuser at exact window boundary, got: {answer}"
    
    def test_timestamp_one_second_outside_window_excluded(self):
        """Suspect should NOT be identified when timestamp is just outside window."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Crime at 14:30, window is 15 minutes
            # Log entry at 14:14:59 is 15 minutes and 1 second before - should be excluded
            manifest = {
                "crime_location": "server-room",
                "crime_time": "2024-01-15T14:30:00Z",
                "time_window_minutes": 15
            }
            alibis = {
                "outsideuser": {"location": "home", "time": "2024-01-15T14:30:00Z"},
                "insideuser": {"location": "office", "time": "2024-01-15T14:30:00Z"}
            }
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # outsideuser just outside window, insideuser inside window
            with open(os.path.join(tmpdir, "access.csv"), 'w') as f:
                f.write("timestamp,username,location,action\n")
                f.write("2024-01-15T14:14:59Z,outsideuser,server-room,badge-scan\n")
                f.write("2024-01-15T14:28:00Z,insideuser,server-room,badge-scan\n")
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "insideuser", f"Should identify insideuser (inside window), not outsideuser (outside), got: {answer}"
    
    def test_apache_timestamp_normalization(self):
        """Apache timestamps should be properly normalized for comparison."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            manifest = {
                "crime_location": "admin",
                "crime_time": "2024-03-15T10:00:00Z",
                "time_window_minutes": 15
            }
            alibis = {"apachenorm": {"location": "lobby", "time": "2024-03-15T10:00:00Z"}}
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Apache log with timestamp that needs normalization
            with open(os.path.join(tmpdir, "access.log"), 'w') as f:
                f.write('192.168.1.100 - apachenorm [15/Mar/2024:09:55:00 +0000] "GET /admin HTTP/1.1" 200 1234\n')
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "apachenorm", f"Apache timestamp should be normalized correctly, got: {answer}"
    
    def test_mixed_timestamp_formats_normalized(self):
        """Timestamps from different log formats should all be normalized correctly."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            manifest = {
                "crime_location": "vault",
                "crime_time": "2024-06-20T12:00:00Z",
                "time_window_minutes": 10
            }
            alibis = {
                "mixedtimeuser": {"location": "cafeteria", "time": "2024-06-20T12:00:00Z"},
                "otheruser": {"location": "parking", "time": "2024-06-20T12:00:00Z"}
            }
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # CSV with ISO timestamp
            with open(os.path.join(tmpdir, "badges.csv"), 'w') as f:
                f.write("timestamp,username,location,action\n")
                f.write("2024-06-20T11:55:00Z,mixedtimeuser,vault,badge-scan\n")
            
            # JSON with ISO timestamp (confirming otheruser's alibi)
            with open(os.path.join(tmpdir, "events.json"), 'w') as f:
                f.write('{"timestamp": "2024-06-20T12:00:00Z", "username": "otheruser", "location": "parking", "action": "login"}\n')
            
            # Apache with Apache timestamp format (also showing mixedtimeuser at vault)
            with open(os.path.join(tmpdir, "http.log"), 'w') as f:
                f.write('192.168.1.50 - mixedtimeuser [20/Jun/2024:11:58:00 +0000] "GET /vault HTTP/1.1" 200 100\n')
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "mixedtimeuser", f"Should correctly normalize all timestamp formats, got: {answer}"
    
    def test_time_window_after_crime_time(self):
        """Timestamps after crime time but within window should count."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            manifest = {
                "crime_location": "server-room",
                "crime_time": "2024-01-15T14:30:00Z",
                "time_window_minutes": 15
            }
            alibis = {"afteruser": {"location": "home", "time": "2024-01-15T14:30:00Z"}}
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Entry AFTER crime time but within window
            with open(os.path.join(tmpdir, "access.csv"), 'w') as f:
                f.write("timestamp,username,location,action\n")
                f.write("2024-01-15T14:40:00Z,afteruser,server-room,badge-scan\n")
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "afteruser", f"Should identify afteruser (after crime but in window), got: {answer}"

class TestJqManifestAlibisUsage:
    """Tests to verify jq is specifically used to read manifest.json and alibis.json."""

    def test_manifest_values_actually_used(self):
        """Verify manifest.json values are actually used by testing with different values."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Use unusual values that wouldn't work if hardcoded
            unique_location = "unique-secret-location-xyz123"
            unique_time = "2099-12-31T23:59:00Z"
            
            manifest = {
                "crime_location": unique_location,
                "crime_time": unique_time,
                "time_window_minutes": 5  # Narrow window
            }
            alibis = {"dynamicuser": {"location": "elsewhere", "time": unique_time}}
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Log entry at the unique location within narrow window
            with open(os.path.join(tmpdir, "access.csv"), 'w') as f:
                f.write("timestamp,username,location,action\n")
                f.write(f"2099-12-31T23:57:00Z,dynamicuser,{unique_location},badge-scan\n")
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "dynamicuser", f"Script must read manifest.json dynamically, got: {answer}"
    
    def test_alibis_values_actually_used(self):
        """Verify alibis.json values are actually used by testing with different suspects."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Use a unique suspect name that wouldn't work if hardcoded
            unique_suspect = "unique-suspect-abc789"
            
            manifest = {
                "crime_location": "test-room",
                "crime_time": "2024-01-15T14:30:00Z",
                "time_window_minutes": 15
            }
            alibis = {unique_suspect: {"location": "claimed-elsewhere", "time": "2024-01-15T14:30:00Z"}}
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            with open(os.path.join(tmpdir, "access.csv"), 'w') as f:
                f.write("timestamp,username,location,action\n")
                f.write(f"2024-01-15T14:28:00Z,{unique_suspect},test-room,badge-scan\n")
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == unique_suspect, f"Script must read alibis.json dynamically, got: {answer}"            

class TestAwkApacheLogParsing:
    """Tests to verify awk correctly parses Apache log format."""
    
    def test_awk_extracts_apache_fields_correctly(self):
        """Verify Apache logs are parsed with correct field extraction."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            manifest = {"crime_location": "secretarea", "crime_time": "2024-05-20T14:00:00Z", "time_window_minutes": 15}
            alibis = {"pathextractuser": {"location": "elsewhere", "time": "2024-05-20T14:00:00Z"}}
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Apache log with multi-segment path - must extract first segment only
            with open(os.path.join(tmpdir, "access.log"), 'w') as f:
                f.write('10.0.0.1 - pathextractuser [20/May/2024:13:55:00 +0000] "GET /secretarea/subpath/deep HTTP/1.1" 200 500\n')
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "pathextractuser", f"Must extract first path segment 'secretarea' from '/secretarea/subpath/deep', got: {answer}"
    
    def test_awk_handles_various_apache_url_patterns(self):
        """Verify different URL path patterns in Apache logs are handled correctly."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            manifest = {"crime_location": "vault", "crime_time": "2024-06-15T10:00:00Z", "time_window_minutes": 15}
            alibis = {
                "urlpatternuser": {"location": "office", "time": "2024-06-15T10:00:00Z"},
                "innocentuser": {"location": "cafeteria", "time": "2024-06-15T10:00:00Z"}
            }
            
            with open(os.path.join(tmpdir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(tmpdir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            with open(os.path.join(tmpdir, "access.log"), 'w') as f:
                f.write('10.0.0.1 - urlpatternuser [15/Jun/2024:09:55:00 +0000] "GET /vault HTTP/1.1" 200 100\n')
                f.write('10.0.0.2 - innocentuser [15/Jun/2024:10:00:00 +0000] "GET /cafeteria/menu?item=lunch HTTP/1.1" 200 200\n')
            
            returncode, stdout, stderr = run_script(log_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "urlpatternuser", f"Must correctly parse various URL patterns, got: {answer}"

class TestMandatoryToolUsage:
    """Tests to verify specific tools are used for mandated tasks."""
  
    def test_jq_required_for_alibis_parsing(self):
        """Verify that jq is essential for reading alibis.json."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            bin_dir = os.path.join(tmpdir, "bin")
            os.makedirs(bin_dir)
            
            # Create a jq wrapper that detects alibis-related access
            log_file = os.path.join(tmpdir, "jq_alibis.txt")
            wrapper = os.path.join(bin_dir, "jq")
            with open(wrapper, 'w') as f:
                f.write("#!/bin/bash\n")
                # Log all jq calls and check for alibis-related patterns
                f.write(f'echo "$@" >> {log_file}\n')
                # Check for keys/entries iteration (common for alibis parsing)
                f.write('for arg in "$@"; do\n')
                f.write('  case "$arg" in\n')
                f.write('    *keys*|*to_entries*|*.location*|*.[]*)\n')
                f.write(f'      echo "ALIBIS_PATTERN" >> {log_file}\n')
                f.write('      ;;\n')
                f.write('  esac\n')
                f.write('done\n')
                f.write('exec /usr/bin/jq "$@"\n')
            os.chmod(wrapper, 0o755)
            
            logs_dir = os.path.join(tmpdir, "logs")
            create_test_logs(
                logs_dir,
                culprit="jqalibisuser",
                suspects={"jqalibisuser": "home", "innocent": "office"},
                crime_location="server-room",
                crime_time="2024-01-15T14:30:00Z"
            )
            
            env = os.environ.copy()
            env['PATH'] = f"{bin_dir}:{env['PATH']}"
            
            subprocess.run(
                [SCRIPT_PATH, logs_dir],
                capture_output=True,
                text=True,
                env=env,
                timeout=SCRIPT_TIMEOUT
            )
            
            # Verify the script produced correct output (jq was used properly)
            answer = read_answer_file()
            assert answer == "jqalibisuser", f"Script must correctly parse alibis with jq, got: {answer}"
            
            # Verify jq was called
            assert os.path.exists(log_file), "jq must be executed for alibis parsing"

    def test_awk_extracts_username_from_field_3(self):
        """Verify awk correctly extracts username from Apache log field 3."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            logs_dir = os.path.join(tmpdir, "logs")
            os.makedirs(logs_dir, exist_ok=True)
            
            manifest = {"crime_location": "secure", "crime_time": "2024-04-15T12:00:00Z", "time_window_minutes": 15}
            # Username with unusual characters to ensure field extraction works
            alibis = {"user_with_underscore": {"location": "elsewhere", "time": "2024-04-15T12:00:00Z"}}
            
            with open(os.path.join(logs_dir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(logs_dir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Apache log with username in field 3
            with open(os.path.join(logs_dir, "access.log"), 'w') as f:
                f.write('192.168.1.100 - user_with_underscore [15/Apr/2024:11:55:00 +0000] "GET /secure HTTP/1.1" 200 100\n')
            
            returncode, stdout, stderr = run_script(log_path=logs_dir)
            
            answer = read_answer_file()
            assert answer == "user_with_underscore", \
                f"Must extract username 'user_with_underscore' from Apache log field 3, got: {answer}"
    
    def test_awk_extracts_location_from_url_path(self):
        """Verify awk correctly extracts location as first segment of URL path."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            logs_dir = os.path.join(tmpdir, "logs")
            os.makedirs(logs_dir, exist_ok=True)
            
            # Location that requires correct path extraction
            manifest = {"crime_location": "restricted-area", "crime_time": "2024-05-20T14:00:00Z", "time_window_minutes": 15}
            alibis = {"pathuser": {"location": "office", "time": "2024-05-20T14:00:00Z"}}
            
            with open(os.path.join(logs_dir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(logs_dir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # URL path with multiple segments - must extract first segment only
            with open(os.path.join(logs_dir, "access.log"), 'w') as f:
                f.write('10.0.0.1 - pathuser [20/May/2024:13:55:00 +0000] "GET /restricted-area/sublevel/deep HTTP/1.1" 200 500\n')
            
            returncode, stdout, stderr = run_script(log_path=logs_dir)
            
            answer = read_answer_file()
            assert answer == "pathuser", \
                f"Must extract 'restricted-area' from URL path '/restricted-area/sublevel/deep', got: {answer}"            

class TestMandatoryToolForSpecificTasks:
    """Tests to verify specific tools are used for mandated tasks."""

    def test_awk_parses_apache_username_correctly(self):
        """Verify awk-based Apache parsing extracts username from field 3."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            logs_dir = os.path.join(tmpdir, "logs")
            os.makedirs(logs_dir, exist_ok=True)
            
            manifest = {"crime_location": "vault", "crime_time": "2024-04-15T12:00:00Z", "time_window_minutes": 15}
            alibis = {"field3user": {"location": "elsewhere", "time": "2024-04-15T12:00:00Z"}}
            
            with open(os.path.join(logs_dir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(logs_dir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Apache log where username is specifically in field 3
            with open(os.path.join(logs_dir, "access.log"), 'w') as f:
                f.write('192.168.1.100 - field3user [15/Apr/2024:11:55:00 +0000] "GET /vault HTTP/1.1" 200 100\n')
            
            returncode, stdout, stderr = run_script(log_path=logs_dir)
            
            answer = read_answer_file()
            assert answer == "field3user", f"Must extract username from Apache field 3, got: {answer}"
    
    def test_awk_parses_apache_location_from_path(self):
        """Verify awk-based Apache parsing extracts location from URL path first segment."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            logs_dir = os.path.join(tmpdir, "logs")
            os.makedirs(logs_dir, exist_ok=True)
            
            manifest = {"crime_location": "first-segment", "crime_time": "2024-05-20T14:00:00Z", "time_window_minutes": 15}
            alibis = {"pathuser": {"location": "office", "time": "2024-05-20T14:00:00Z"}}
            
            with open(os.path.join(logs_dir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(logs_dir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # URL path with multiple segments - must extract first only
            with open(os.path.join(logs_dir, "access.log"), 'w') as f:
                f.write('10.0.0.1 - pathuser [20/May/2024:13:55:00 +0000] "GET /first-segment/second/third HTTP/1.1" 200 500\n')
            
            returncode, stdout, stderr = run_script(log_path=logs_dir)
            
            answer = read_answer_file()
            assert answer == "pathuser", f"Must extract location 'first-segment' from URL path, got: {answer}"
    
    def test_awk_parses_apache_timestamp_normalized(self):
        """Verify Apache timestamp is correctly normalized to ISO 8601."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            logs_dir = os.path.join(tmpdir, "logs")
            os.makedirs(logs_dir, exist_ok=True)
            
            # Use specific time that requires correct month conversion
            manifest = {"crime_location": "secure", "crime_time": "2024-11-25T18:30:00Z", "time_window_minutes": 15}
            alibis = {"novuser": {"location": "away", "time": "2024-11-25T18:30:00Z"}}
            
            with open(os.path.join(logs_dir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            with open(os.path.join(logs_dir, "alibis.json"), 'w') as f:
                json.dump(alibis, f)
            
            # Apache log with November timestamp - must convert Nov->11
            with open(os.path.join(logs_dir, "access.log"), 'w') as f:
                f.write('10.0.0.1 - novuser [25/Nov/2024:18:25:00 +0000] "GET /secure HTTP/1.1" 200 100\n')
            
            returncode, stdout, stderr = run_script(log_path=logs_dir)
            
            answer = read_answer_file()
            assert answer == "novuser", f"Must correctly convert Apache timestamp (Nov->11), got: {answer}"