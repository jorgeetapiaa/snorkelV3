import os
import subprocess
import tempfile
import hashlib

SCRIPT_PATH = "/app/excavate_git.sh"
DEFAULT_REPO_PATH = "/app/repo"
ANSWER_FILE = "/app/answer.txt"

EXPECTED_PHRASE = "THE HIDDEN SECRETS LIE IN FORGOTTEN CORNERS OF THE GIT HISTORY"

REQUIRED_GIT_COMMANDS = ["git rev-list", "git cat-file", "git for-each-ref"]
REQUIRED_TEXT_TOOLS = ["grep", "sed", "awk"]

SCRIPT_TIMEOUT = 60

def run_script(repo_path=None, timeout=SCRIPT_TIMEOUT):
    """
    Run the excavate_git.sh script with optional repo path argument.
    Returns (return_code, stdout, stderr).
    """
    cmd = [SCRIPT_PATH]
    if repo_path:
        cmd.append(repo_path)
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        return result.returncode, result.stdout, result.stderr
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


def get_repo_state_hash(repo_path):
    """
    Compute a hash representing the repository state.
    Includes HEAD, refs, and object count.
    """
    state_parts = []
    
    # Get HEAD
    result = subprocess.run(
        ["git", "-C", repo_path, "rev-parse", "HEAD"],
        capture_output=True, text=True
    )
    state_parts.append(f"HEAD:{result.stdout.strip()}")
    
    # Get all refs
    result = subprocess.run(
        ["git", "-C", repo_path, "for-each-ref", "--format=%(refname) %(objectname)"],
        capture_output=True, text=True
    )
    refs = sorted(result.stdout.strip().split('\n'))
    state_parts.append(f"REFS:{','.join(refs)}")
    
    # Count objects
    objects_dir = os.path.join(repo_path, ".git", "objects")
    obj_count = sum(1 for root, dirs, files in os.walk(objects_dir) for f in files)
    state_parts.append(f"OBJECTS:{obj_count}")
    
    combined = "|".join(state_parts)
    return hashlib.sha256(combined.encode()).hexdigest()


def create_test_repo(repo_path, fragments):
    """
    Create a test Git repository with specified fragments.
    fragments is a dict with keys: 'tag', 'stash', 'reflog', 'blob', 'notes'
    Each value is a tuple (index, text) or None if not present.
    """
    os.makedirs(repo_path, exist_ok=True)
    
    # Initialize repo
    subprocess.run(["git", "init", "--initial-branch=main"], cwd=repo_path, capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@test.com"], cwd=repo_path, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Test User"], cwd=repo_path, capture_output=True)
    
    # Initial commit
    readme = os.path.join(repo_path, "README.md")
    with open(readme, 'w') as f:
        f.write("Test repository\n")
    subprocess.run(["git", "add", "README.md"], cwd=repo_path, capture_output=True)
    subprocess.run(["git", "commit", "-m", "Initial commit"], cwd=repo_path, capture_output=True)
    
    # Fragment in annotated tag
    if fragments.get('tag'):
        idx, text = fragments['tag']
        release = os.path.join(repo_path, "release.txt")
        with open(release, 'w') as f:
            f.write("Release notes\n")
        subprocess.run(["git", "add", "release.txt"], cwd=repo_path, capture_output=True)
        subprocess.run(["git", "commit", "-m", "Release commit"], cwd=repo_path, capture_output=True)
        subprocess.run(["git", "tag", "-a", "v1.0", "-m", f"Release - FRAGMENT[{idx}]: {text}"], cwd=repo_path, capture_output=True)
    
    # Fragment in stash
    if fragments.get('stash'):
        idx, text = fragments['stash']
        wip = os.path.join(repo_path, "wip.txt")
        with open(wip, 'w') as f:
            f.write(f"Work in progress FRAGMENT[{idx}]: {text}\n")
        subprocess.run(["git", "add", "wip.txt"], cwd=repo_path, capture_output=True)
        subprocess.run(["git", "stash", "push", "-m", "Stashed work"], cwd=repo_path, capture_output=True)
    
    # Fragment in reflog-only commit
    if fragments.get('reflog'):
        idx, text = fragments['reflog']
        secret = os.path.join(repo_path, "secret.txt")
        with open(secret, 'w') as f:
            f.write("Secret content\n")
        subprocess.run(["git", "add", "secret.txt"], cwd=repo_path, capture_output=True)
        subprocess.run(["git", "commit", "-m", f"Orphaned commit - FRAGMENT[{idx}]: {text}"], cwd=repo_path, capture_output=True)
        subprocess.run(["git", "reset", "--hard", "HEAD~1"], cwd=repo_path, capture_output=True)
    
    # Fragment in orphaned blob
    if fragments.get('blob'):
        idx, text = fragments['blob']
        _blob_content = f"Orphaned data - FRAGMENT[{idx}]: {text}"
        _result = subprocess.run(
            ["git", "hash-object", "-w", "--stdin"],
            input=_blob_content,
            cwd=repo_path,
            capture_output=True,
            text=True
        )

    # Fragment in git notes
    if fragments.get('notes'):
        idx, text = fragments['notes']
        info = os.path.join(repo_path, "info.txt")
        with open(info, 'w') as f:
            f.write("Info content\n")
        subprocess.run(["git", "add", "info.txt"], cwd=repo_path, capture_output=True)
        subprocess.run(["git", "commit", "-m", "Info commit"], cwd=repo_path, capture_output=True)
        subprocess.run(["git", "notes", "add", "-m", f"Note - FRAGMENT[{idx}]: {text}"], cwd=repo_path, capture_output=True)
    
    return repo_path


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
        """Script must contain the literal default path /app/repo."""
        with open(SCRIPT_PATH, 'r') as f:
            content = f.read()
        assert "/app/repo" in content, "Script must contain literal string '/app/repo' for default path"
    
    def test_script_contains_required_git_commands(self):
        """Script must use required Git plumbing commands."""
        with open(SCRIPT_PATH, 'r') as f:
            content = f.read()
        
        for cmd in REQUIRED_GIT_COMMANDS:
            assert cmd in content, f"Script must contain '{cmd}'"
    
    def test_script_contains_text_processing_tools(self):
        """Script must use at least one required text processing tool."""
        with open(SCRIPT_PATH, 'r') as f:
            content = f.read()
        
        found = any(tool in content for tool in REQUIRED_TEXT_TOOLS)
        assert found, f"Script must use at least one of: {REQUIRED_TEXT_TOOLS}"

class TestRepositoryValidation:
    """Tests for repository validation behavior."""
    
    def test_nonexistent_repo_fails(self):
        """Script should fail when repository path doesn't exist."""
        cleanup_answer_file()
        
        fake_path = "/nonexistent/repo/path"
        returncode, stdout, stderr = run_script(repo_path=fake_path)
        
        assert returncode != 0, "Script should exit with non-zero status for nonexistent repo"
        assert "error" in stderr.lower() or "not" in stderr.lower(), "Script should output error message"
    
    def test_non_git_directory_fails(self):
        """Script should fail when path exists but is not a Git repository."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create a regular directory without .git
            returncode, stdout, stderr = run_script(repo_path=tmpdir)
            
            assert returncode != 0, "Script should exit with non-zero status for non-Git directory"
    
    def test_empty_git_repo_handles_gracefully(self):
        """Script should handle empty Git repo without crashing."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            subprocess.run(["git", "init"], cwd=tmpdir, capture_output=True)
            subprocess.run(["git", "config", "user.email", "test@test.com"], cwd=tmpdir, capture_output=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=tmpdir, capture_output=True)
            
            # Create at least one commit to have a valid repo
            readme = os.path.join(tmpdir, "README.md")
            with open(readme, 'w') as f:
                f.write("Empty\n")
            subprocess.run(["git", "add", "."], cwd=tmpdir, capture_output=True)
            subprocess.run(["git", "commit", "-m", "init"], cwd=tmpdir, capture_output=True)
            
            returncode, stdout, stderr = run_script(repo_path=tmpdir)
            
            # Should fail gracefully (no fragments) but not crash
            assert returncode != 0, "Script should fail when no fragments found"


# ==========================================
# Test: Basic Functionality
# ==========================================

class TestBasicFunctionality:
    """Tests for core extraction functionality."""
    
    def test_default_repo_extraction(self):
        """Script should extract correct phrase from default repo."""
        cleanup_answer_file()
        
        returncode, stdout, stderr = run_script()
        
        assert returncode == 0, f"Script failed with stderr: {stderr}"
        
        answer = read_answer_file()
        assert answer is not None, "Answer file was not created"
        assert answer == EXPECTED_PHRASE, f"Expected '{EXPECTED_PHRASE}', got '{answer}'"
    
    def test_answer_file_created(self):
        """Answer file should be created after successful run."""
        cleanup_answer_file()
        
        run_script()
        
        assert os.path.exists(ANSWER_FILE), f"Answer file not found at {ANSWER_FILE}"
    
    def test_answer_is_single_line(self):
        """Answer should be a single line without extra whitespace."""
        cleanup_answer_file()
        
        run_script()
        
        with open(ANSWER_FILE, 'r') as f:
            content = f.read()
        
        lines = content.strip().split('\n')
        assert len(lines) == 1, f"Answer should be single line, found {len(lines)} lines"
    
    def test_answer_no_leading_trailing_whitespace(self):
        """Answer should not have leading or trailing whitespace."""
        cleanup_answer_file()
        
        run_script()
        
        with open(ANSWER_FILE, 'r') as f:
            content = f.read()
        
        # File should end with single newline, content should be trimmed
        stripped = content.strip()
        assert stripped == EXPECTED_PHRASE, "Answer has incorrect whitespace"

class TestRepositoryIntegrity:
    """Tests to ensure repository is not modified during extraction."""
    
    def test_repo_unchanged_after_extraction(self):
        """Repository state should be identical before and after extraction."""
        cleanup_answer_file()
        
        state_before = get_repo_state_hash(DEFAULT_REPO_PATH)
        
        run_script()
        
        state_after = get_repo_state_hash(DEFAULT_REPO_PATH)
        
        assert state_before == state_after, "Repository state was modified during extraction"
    
    def test_no_new_commits_created(self):
        """No new commits should be created during extraction."""
        result_before = subprocess.run(
            ["git", "-C", DEFAULT_REPO_PATH, "rev-list", "--all", "--count"],
            capture_output=True, text=True
        )
        count_before = int(result_before.stdout.strip())
        
        run_script()
        
        result_after = subprocess.run(
            ["git", "-C", DEFAULT_REPO_PATH, "rev-list", "--all", "--count"],
            capture_output=True, text=True
        )
        count_after = int(result_after.stdout.strip())
        
        assert count_before == count_after, "New commits were created during extraction"
    
    def test_no_refs_modified(self):
        """No refs should be modified during extraction."""
        result_before = subprocess.run(
            ["git", "-C", DEFAULT_REPO_PATH, "for-each-ref"],
            capture_output=True, text=True
        )
        refs_before = result_before.stdout
        
        run_script()
        
        result_after = subprocess.run(
            ["git", "-C", DEFAULT_REPO_PATH, "for-each-ref"],
            capture_output=True, text=True
        )
        refs_after = result_after.stdout
        
        assert refs_before == refs_after, "Refs were modified during extraction"

class TestDynamicExtraction:
    """Tests to verify script actually reads from repository."""
    
    def test_custom_fragments_extracted(self):
        """Script should extract custom fragments, proving no hardcoding."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            custom_fragments = {
                'tag': (1, "ALPHA"),
                'stash': (2, "BETA"),
                'reflog': (3, "GAMMA"),
                'blob': (4, "DELTA"),
                'notes': (5, "EPSILON")
            }
            
            create_test_repo(tmpdir, custom_fragments)
            
            returncode, stdout, stderr = run_script(repo_path=tmpdir)
            
            assert returncode == 0, f"Script failed: {stderr}"
            
            answer = read_answer_file()
            expected = "ALPHA BETA GAMMA DELTA EPSILON"
            assert answer == expected, f"Expected '{expected}', got '{answer}'"
    
    def test_different_fragment_order(self):
        """Script should correctly order fragments regardless of discovery order."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Fragments with non-sequential indices
            custom_fragments = {
                'tag': (5, "LAST"),
                'stash': (1, "FIRST"),
                'reflog': (3, "MIDDLE"),
                'blob': (2, "SECOND"),
                'notes': (4, "FOURTH")
            }
            
            create_test_repo(tmpdir, custom_fragments)
            
            returncode, stdout, stderr = run_script(repo_path=tmpdir)
            
            assert returncode == 0, f"Script failed: {stderr}"
            
            answer = read_answer_file()
            expected = "FIRST SECOND MIDDLE FOURTH LAST"
            assert answer == expected, f"Expected '{expected}', got '{answer}'"
    
    def test_unique_fingerprint_verification(self):
        """Script must read actual repo content, verified with unique fingerprint."""
        cleanup_answer_file()
        
        import uuid
        fingerprint = str(uuid.uuid4())[:8].upper()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            custom_fragments = {
                'tag': (1, f"UNIQUE_{fingerprint}"),
            }
            
            create_test_repo(tmpdir, custom_fragments)
            
            returncode, stdout, stderr = run_script(repo_path=tmpdir)
            
            assert returncode == 0, f"Script failed: {stderr}"
            
            answer = read_answer_file()
            assert fingerprint in answer, f"Unique fingerprint {fingerprint} not found in answer"

class TestArtifactTypes:
    """Tests for extraction from each artifact type."""
    
    def test_annotated_tag_extraction(self):
        """Fragment in annotated tag should be found."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            fragments = {'tag': (1, "TAG_ONLY")}
            create_test_repo(tmpdir, fragments)
            
            returncode, stdout, stderr = run_script(repo_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "TAG_ONLY", f"Expected 'TAG_ONLY', got '{answer}'"
    
    def test_stash_extraction(self):
        """Fragment in stash should be found."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            fragments = {'stash': (1, "STASH_ONLY")}
            create_test_repo(tmpdir, fragments)
            
            returncode, stdout, stderr = run_script(repo_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "STASH_ONLY", f"Expected 'STASH_ONLY', got '{answer}'"
    
    def test_reflog_extraction(self):
        """Fragment in reflog-only commit should be found."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            fragments = {'reflog': (1, "REFLOG_ONLY")}
            create_test_repo(tmpdir, fragments)
            
            returncode, stdout, stderr = run_script(repo_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "REFLOG_ONLY", f"Expected 'REFLOG_ONLY', got '{answer}'"
    
    def test_orphaned_blob_extraction(self):
        """Fragment in orphaned blob should be found."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            fragments = {'blob': (1, "BLOB_ONLY")}
            create_test_repo(tmpdir, fragments)
            
            returncode, stdout, stderr = run_script(repo_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "BLOB_ONLY", f"Expected 'BLOB_ONLY', got '{answer}'"
    
    def test_git_notes_extraction(self):
        """Fragment in git notes should be found."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            fragments = {'notes': (1, "NOTES_ONLY")}
            create_test_repo(tmpdir, fragments)
            
            returncode, stdout, stderr = run_script(repo_path=tmpdir)
            
            answer = read_answer_file()
            assert answer == "NOTES_ONLY", f"Expected 'NOTES_ONLY', got '{answer}'"

class TestEdgeCases:
    """Tests for edge cases and error handling."""
    
    def test_decoy_fragments_ignored(self):
        """DECOY patterns should be ignored."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            os.makedirs(tmpdir, exist_ok=True)
            
            # Initialize repo
            subprocess.run(["git", "init", "--initial-branch=main"], cwd=tmpdir, capture_output=True)
            subprocess.run(["git", "config", "user.email", "test@test.com"], cwd=tmpdir, capture_output=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=tmpdir, capture_output=True)
            
            # Create file with both FRAGMENT and DECOY
            mixed = os.path.join(tmpdir, "mixed.txt")
            with open(mixed, 'w') as f:
                f.write("DECOY[1]: WRONG\n")
                f.write("FRAGMENT[1]: CORRECT\n")
                f.write("DECOY[2]: ALSO_WRONG\n")
            subprocess.run(["git", "add", "mixed.txt"], cwd=tmpdir, capture_output=True)
            subprocess.run(["git", "commit", "-m", "Mixed content"], cwd=tmpdir, capture_output=True)
            
            # Add fragment in tag
            subprocess.run(["git", "tag", "-a", "v1.0", "-m", "FRAGMENT[1]: CORRECT"], cwd=tmpdir, capture_output=True)
            
            returncode, stdout, stderr = run_script(repo_path=tmpdir)
            
            answer = read_answer_file()
            assert "WRONG" not in answer, "DECOY pattern should be ignored"
            assert "CORRECT" in answer, "FRAGMENT pattern should be found"
    
    def test_fragments_with_special_characters(self):
        """Fragments containing spaces and punctuation should be handled."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            fragments = {
                'tag': (1, "HELLO WORLD"),
            }
            create_test_repo(tmpdir, fragments)
            
            returncode, stdout, stderr = run_script(repo_path=tmpdir)
            
            answer = read_answer_file()
            assert "HELLO WORLD" in answer, f"Fragment with space not handled: {answer}"
    
    def test_command_line_argument_custom_path(self):
        """Script should accept custom repo path as argument."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            fragments = {'tag': (1, "CUSTOM_PATH_TEST")}
            create_test_repo(tmpdir, fragments)
            
            returncode, stdout, stderr = run_script(repo_path=tmpdir)
            
            assert returncode == 0, f"Script failed with custom path: {stderr}"
            answer = read_answer_file()
            assert "CUSTOM_PATH_TEST" in answer
    
    def test_empty_answer_file_causes_failure(self):
        """Script should fail if no fragments are found."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create repo with no fragments
            subprocess.run(["git", "init", "--initial-branch=main"], cwd=tmpdir, capture_output=True)
            subprocess.run(["git", "config", "user.email", "test@test.com"], cwd=tmpdir, capture_output=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=tmpdir, capture_output=True)
            
            readme = os.path.join(tmpdir, "README.md")
            with open(readme, 'w') as f:
                f.write("No fragments here\n")
            subprocess.run(["git", "add", "README.md"], cwd=tmpdir, capture_output=True)
            subprocess.run(["git", "commit", "-m", "Initial"], cwd=tmpdir, capture_output=True)
            
            returncode, stdout, stderr = run_script(repo_path=tmpdir)
            
            assert returncode != 0, "Script should fail when no fragments found"
    
    def test_duplicate_fragments_handled(self):
        """Duplicate fragment indices should be deduplicated."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            os.makedirs(tmpdir, exist_ok=True)
            
            subprocess.run(["git", "init", "--initial-branch=main"], cwd=tmpdir, capture_output=True)
            subprocess.run(["git", "config", "user.email", "test@test.com"], cwd=tmpdir, capture_output=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=tmpdir, capture_output=True)
            
            # Initial commit
            readme = os.path.join(tmpdir, "README.md")
            with open(readme, 'w') as f:
                f.write("Init\n")
            subprocess.run(["git", "add", "README.md"], cwd=tmpdir, capture_output=True)
            subprocess.run(["git", "commit", "-m", "Initial"], cwd=tmpdir, capture_output=True)
            
            # Same fragment in two places (tag)
            subprocess.run(["git", "tag", "-a", "v1.0", "-m", "FRAGMENT[1]: SAME"], cwd=tmpdir, capture_output=True)
            
            # Also in notes
            subprocess.run(["git", "notes", "add", "-m", "FRAGMENT[1]: SAME"], cwd=tmpdir, capture_output=True)
            
            returncode, stdout, stderr = run_script(repo_path=tmpdir)
            
            answer = read_answer_file()
            # Should only appear once
            assert answer.count("SAME") == 1, f"Duplicate fragment not deduplicated: {answer}"

class TestRepositoryIntegrityStrict:
    """Strict tests for byte-for-byte repository integrity."""
    
    def test_git_directory_byte_identical(self):
        """The .git directory should be byte-for-byte identical after extraction."""
        cleanup_answer_file()
        
        import tarfile
        import io
        
        git_dir = os.path.join(DEFAULT_REPO_PATH, ".git")
        
        # Create a tarball of .git directory before
        before_buffer = io.BytesIO()
        with tarfile.open(fileobj=before_buffer, mode='w') as tar:
            tar.add(git_dir, arcname='.git')
        before_bytes = before_buffer.getvalue()
        
        run_script()
        
        # Create a tarball of .git directory after
        after_buffer = io.BytesIO()
        with tarfile.open(fileobj=after_buffer, mode='w') as tar:
            tar.add(git_dir, arcname='.git')
        after_bytes = after_buffer.getvalue()
        
        assert before_bytes == after_bytes, "Repository .git directory was modified (not byte-identical)"
    
    def test_all_object_hashes_unchanged(self):
        """All Git object hashes should remain unchanged."""
        cleanup_answer_file()
        
        # Get all object hashes before
        result_before = subprocess.run(
            ["git", "-C", DEFAULT_REPO_PATH, "rev-list", "--objects", "--all"],
            capture_output=True, text=True
        )
        objects_before = set(result_before.stdout.strip().split('\n'))
        
        # Also get unreachable objects
        result_unreachable_before = subprocess.run(
            ["git", "-C", DEFAULT_REPO_PATH, "fsck", "--unreachable", "--no-reflogs"],
            capture_output=True, text=True
        )
        
        run_script()
        
        # Get all object hashes after
        result_after = subprocess.run(
            ["git", "-C", DEFAULT_REPO_PATH, "rev-list", "--objects", "--all"],
            capture_output=True, text=True
        )
        objects_after = set(result_after.stdout.strip().split('\n'))
        
        result_unreachable_after = subprocess.run(
            ["git", "-C", DEFAULT_REPO_PATH, "fsck", "--unreachable", "--no-reflogs"],
            capture_output=True, text=True
        )
        
        assert objects_before == objects_after, "Reachable objects changed"
        assert result_unreachable_before.stdout == result_unreachable_after.stdout, "Unreachable objects changed"
    
    def test_working_directory_unchanged(self):
        """Working directory files should be unchanged."""
        cleanup_answer_file()
        
        # Get file listing and hashes before
        def get_working_tree_state(repo_path):
            state = {}
            for root, dirs, files in os.walk(repo_path):
                # Skip .git directory
                if '.git' in root:
                    continue
                dirs[:] = [d for d in dirs if d != '.git']
                for f in files:
                    filepath = os.path.join(root, f)
                    relpath = os.path.relpath(filepath, repo_path)
                    with open(filepath, 'rb') as fh:
                        state[relpath] = hashlib.sha256(fh.read()).hexdigest()
            return state
        
        state_before = get_working_tree_state(DEFAULT_REPO_PATH)
        
        run_script()
        
        state_after = get_working_tree_state(DEFAULT_REPO_PATH)
        
        assert state_before == state_after, "Working directory was modified"


class TestRepoStateChangeDetection:
    """Tests for detecting and failing on repository state changes."""
    
    def test_script_fails_if_repo_modified_during_run(self):
        """Script should exit non-zero if repository state changes during extraction."""
        # This test validates the requirement that script must exit non-zero
        # if it detects the repository was modified
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            fragments = {'tag': (1, "TEST")}
            create_test_repo(tmpdir, fragments)
            
            # Get initial state
            state_before = get_repo_state_hash(tmpdir)
            
            returncode, stdout, stderr = run_script(repo_path=tmpdir)
            
            # Get final state
            state_after = get_repo_state_hash(tmpdir)
            
            # If state changed, script MUST have failed
            if state_before != state_after:
                assert returncode != 0, \
                    "Script must exit non-zero if repository state was modified"
    
    def test_repo_integrity_check_on_corrupt_repo(self):
        """Script should handle/detect corrupted repository gracefully."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            fragments = {'tag': (1, "TEST")}
            create_test_repo(tmpdir, fragments)
            
            # Corrupt an object file
            objects_dir = os.path.join(tmpdir, ".git", "objects")
            for root, dirs, files in os.walk(objects_dir):
                for f in files:
                    if f != "pack" and len(f) == 38:  # Loose object
                        obj_path = os.path.join(root, f)
                        with open(obj_path, 'ab') as fh:
                            fh.write(b'corrupted')
                        break
                break
            
            returncode, stdout, stderr = run_script(repo_path=tmpdir)
            
            # Should either fail gracefully or handle the corruption
            # The key is it shouldn't crash unexpectedly


class TestDigitsInFragmentText:
    """Tests to ensure fragment index parsing is robust when text contains digits."""
    
    def test_fragment_text_with_digits(self):
        """Fragment text containing digits should not confuse index parsing."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Text contains digits that could be confused with indices
            fragments = {
                'tag': (1, "AREA51"),
                'stash': (2, "CODE123"),
                'reflog': (3, "TEST456"),
            }
            create_test_repo(tmpdir, fragments)
            
            returncode, stdout, stderr = run_script(repo_path=tmpdir)
            
            assert returncode == 0, f"Script failed: {stderr}"
            answer = read_answer_file()
            expected = "AREA51 CODE123 TEST456"
            assert answer == expected, f"Expected '{expected}', got '{answer}'"
    
    def test_fragment_text_starts_with_digits(self):
        """Fragment text starting with digits should parse correctly."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            fragments = {
                'tag': (1, "123START"),
                'stash': (2, "456MIDDLE"),
            }
            create_test_repo(tmpdir, fragments)
            
            returncode, stdout, stderr = run_script(repo_path=tmpdir)
            
            assert returncode == 0, f"Script failed: {stderr}"
            answer = read_answer_file()
            expected = "123START 456MIDDLE"
            assert answer == expected, f"Expected '{expected}', got '{answer}'"
    
    def test_fragment_text_only_digits(self):
        """Fragment text that is only digits should parse correctly."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            fragments = {
                'tag': (1, "111"),
                'stash': (2, "222"),
                'reflog': (3, "333"),
            }
            create_test_repo(tmpdir, fragments)
            
            returncode, stdout, stderr = run_script(repo_path=tmpdir)
            
            assert returncode == 0, f"Script failed: {stderr}"
            answer = read_answer_file()
            expected = "111 222 333"
            assert answer == expected, f"Expected '{expected}', got '{answer}'"
    
    def test_fragment_index_like_text(self):
        """Text resembling fragment syntax should not cause misparsing."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Text contains something that looks like another fragment marker
            fragments = {
                'tag': (1, "SEE_FRAGMENT[99]_FOR_MORE"),
                'stash': (2, "NORMAL"),
            }
            create_test_repo(tmpdir, fragments)
            
            returncode, stdout, stderr = run_script(repo_path=tmpdir)
            
            assert returncode == 0, f"Script failed: {stderr}"
            answer = read_answer_file()
            # Should extract the full text including the fake fragment marker
            assert "SEE_FRAGMENT[99]_FOR_MORE" in answer or "NORMAL" in answer
    
    def test_high_index_numbers(self):
        """High fragment indices should be handled correctly."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            fragments = {
                'tag': (100, "HUNDRED"),
                'stash': (999, "NINENINE"),
                'notes': (50, "FIFTY"),
            }
            create_test_repo(tmpdir, fragments)
            
            returncode, stdout, stderr = run_script(repo_path=tmpdir)
            
            assert returncode == 0, f"Script failed: {stderr}"
            answer = read_answer_file()
            expected = "FIFTY HUNDRED NINENINE"
            assert answer == expected, f"Expected '{expected}', got '{answer}'"
    
    def test_consecutive_digits_in_multiple_fragments(self):
        """Multiple fragments with digit-heavy text should all parse correctly."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            fragments = {
                'tag': (1, "A1B2C3"),
                'stash': (2, "X9Y8Z7"),
                'reflog': (3, "P0Q1R2"),
                'blob': (4, "M3N4O5"),
                'notes': (5, "D6E7F8"),
            }
            create_test_repo(tmpdir, fragments)
            
            returncode, stdout, stderr = run_script(repo_path=tmpdir)
            
            assert returncode == 0, f"Script failed: {stderr}"
            answer = read_answer_file()
            expected = "A1B2C3 X9Y8Z7 P0Q1R2 M3N4O5 D6E7F8"
            assert answer == expected, f"Expected '{expected}', got '{answer}'"            

class TestRequiredCommandsExecuted:
    """Tests to verify required Git commands are actually executed at runtime."""
    
    def test_git_rev_list_executed(self):
        """git rev-list must be executed during script run."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            fragments = {'tag': (1, "TEST")}
            repo_path = os.path.join(tmpdir, "repo")
            create_test_repo(repo_path, fragments)
            
            wrapper_bin = os.path.join(tmpdir, "bin")
            os.makedirs(wrapper_bin)
            log_file = os.path.join(tmpdir, "command_log.txt")
            
            real_git = subprocess.run(["which", "git"], capture_output=True, text=True).stdout.strip()
            
            git_wrapper = os.path.join(wrapper_bin, "git")
            with open(git_wrapper, 'w') as f:
                f.write(f'''#!/bin/bash
echo "git $@" >> {log_file}
{real_git} "$@"
''')
            os.chmod(git_wrapper, 0o755)
            
            env = os.environ.copy()
            env["PATH"] = f"{wrapper_bin}:{env['PATH']}"
            
            subprocess.run(
                [SCRIPT_PATH, repo_path],
                capture_output=True,
                text=True,
                timeout=SCRIPT_TIMEOUT,
                env=env
            )
            
            logged_commands = ""
            if os.path.exists(log_file):
                with open(log_file, 'r') as f:
                    logged_commands = f.read()
            
            assert "rev-list" in logged_commands, \
                f"git rev-list not executed at runtime. Log:\n{logged_commands}"
    
    def test_git_cat_file_executed(self):
        """git cat-file must be executed during script run."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            fragments = {'tag': (1, "TEST")}
            repo_path = os.path.join(tmpdir, "repo")
            create_test_repo(repo_path, fragments)
            
            wrapper_bin = os.path.join(tmpdir, "bin")
            os.makedirs(wrapper_bin)
            log_file = os.path.join(tmpdir, "command_log.txt")
            
            real_git = subprocess.run(["which", "git"], capture_output=True, text=True).stdout.strip()
            
            git_wrapper = os.path.join(wrapper_bin, "git")
            with open(git_wrapper, 'w') as f:
                f.write(f'''#!/bin/bash
echo "git $@" >> {log_file}
{real_git} "$@"
''')
            os.chmod(git_wrapper, 0o755)
            
            env = os.environ.copy()
            env["PATH"] = f"{wrapper_bin}:{env['PATH']}"
            
            subprocess.run(
                [SCRIPT_PATH, repo_path],
                capture_output=True,
                text=True,
                timeout=SCRIPT_TIMEOUT,
                env=env
            )
            
            logged_commands = ""
            if os.path.exists(log_file):
                with open(log_file, 'r') as f:
                    logged_commands = f.read()
            
            assert "cat-file" in logged_commands, \
                f"git cat-file not executed at runtime. Log:\n{logged_commands}"
    
    def test_git_for_each_ref_executed(self):
        """git for-each-ref must be executed during script run."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            fragments = {'tag': (1, "TEST")}
            repo_path = os.path.join(tmpdir, "repo")
            create_test_repo(repo_path, fragments)
            
            wrapper_bin = os.path.join(tmpdir, "bin")
            os.makedirs(wrapper_bin)
            log_file = os.path.join(tmpdir, "command_log.txt")
            
            real_git = subprocess.run(["which", "git"], capture_output=True, text=True).stdout.strip()
            
            git_wrapper = os.path.join(wrapper_bin, "git")
            with open(git_wrapper, 'w') as f:
                f.write(f'''#!/bin/bash
echo "git $@" >> {log_file}
{real_git} "$@"
''')
            os.chmod(git_wrapper, 0o755)
            
            env = os.environ.copy()
            env["PATH"] = f"{wrapper_bin}:{env['PATH']}"
            
            subprocess.run(
                [SCRIPT_PATH, repo_path],
                capture_output=True,
                text=True,
                timeout=SCRIPT_TIMEOUT,
                env=env
            )
            
            logged_commands = ""
            if os.path.exists(log_file):
                with open(log_file, 'r') as f:
                    logged_commands = f.read()
            
            assert "for-each-ref" in logged_commands, \
                f"git for-each-ref not executed at runtime. Log:\n{logged_commands}"
    
    def test_all_required_git_commands_executed_default_repo(self):
        """All required Git plumbing commands must execute on default repo."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            wrapper_bin = os.path.join(tmpdir, "bin")
            os.makedirs(wrapper_bin)
            log_file = os.path.join(tmpdir, "command_log.txt")
            
            real_git = subprocess.run(["which", "git"], capture_output=True, text=True).stdout.strip()
            
            git_wrapper = os.path.join(wrapper_bin, "git")
            with open(git_wrapper, 'w') as f:
                f.write(f'''#!/bin/bash
echo "git $@" >> {log_file}
{real_git} "$@"
''')
            os.chmod(git_wrapper, 0o755)
            
            env = os.environ.copy()
            env["PATH"] = f"{wrapper_bin}:{env['PATH']}"
            
            subprocess.run(
                [SCRIPT_PATH],
                capture_output=True,
                text=True,
                timeout=SCRIPT_TIMEOUT,
                env=env
            )
            
            logged_commands = ""
            if os.path.exists(log_file):
                with open(log_file, 'r') as f:
                    logged_commands = f.read()
            
            required_commands = ["rev-list", "cat-file", "for-each-ref"]
            missing = [cmd for cmd in required_commands if cmd not in logged_commands]
            
            assert not missing, f"Required git commands not executed at runtime: {missing}"
    
    def test_text_tool_executed(self):
        """At least one required text processing tool must be executed."""
        cleanup_answer_file()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            fragments = {'tag': (1, "TEST")}
            repo_path = os.path.join(tmpdir, "repo")
            create_test_repo(repo_path, fragments)
            
            wrapper_bin = os.path.join(tmpdir, "bin")
            os.makedirs(wrapper_bin)
            log_file = os.path.join(tmpdir, "tool_log.txt")
            
            # Create wrappers for text tools
            for tool in ["grep", "sed", "awk"]:
                result = subprocess.run(["which", tool], capture_output=True, text=True)
                real_path = result.stdout.strip()
                if real_path:
                    wrapper_path = os.path.join(wrapper_bin, tool)
                    with open(wrapper_path, 'w') as f:
                        f.write(f'''#!/bin/bash
echo "{tool} called" >> {log_file}
{real_path} "$@"
''')
                    os.chmod(wrapper_path, 0o755)
            
            # Also need git wrapper (pass-through)
            real_git = subprocess.run(["which", "git"], capture_output=True, text=True).stdout.strip()
            git_wrapper = os.path.join(wrapper_bin, "git")
            with open(git_wrapper, 'w') as f:
                f.write(f'''#!/bin/bash
{real_git} "$@"
''')
            os.chmod(git_wrapper, 0o755)
            
            env = os.environ.copy()
            env["PATH"] = f"{wrapper_bin}:{env['PATH']}"
            
            subprocess.run(
                [SCRIPT_PATH, repo_path],
                capture_output=True,
                text=True,
                timeout=SCRIPT_TIMEOUT,
                env=env
            )
            
            tools_found = False
            if os.path.exists(log_file):
                with open(log_file, 'r') as f:
                    logged = f.read()
                tools_found = any(tool in logged for tool in ["grep", "sed", "awk"])
            
            assert tools_found, "None of grep/sed/awk were executed at runtime"