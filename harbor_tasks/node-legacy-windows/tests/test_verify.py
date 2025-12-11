import subprocess
import os

def test_npm_ci_success():
    """Verify npm ci runs successfully."""
    result = subprocess.run(["npm", "ci"], capture_output=True, text=True)
    assert result.returncode == 0, f"npm ci failed: {result.stderr}"

def test_npm_build_success():
    """Verify npm run build runs successfully."""
    result = subprocess.run(["npm", "run", "build"], capture_output=True, text=True)
    assert result.returncode == 0, f"npm run build failed: {result.stderr}"
    assert os.path.exists("dist/output.txt"), "Build did not produce output file"

def test_npm_test_success():
    """Verify npm test runs successfully."""
    result = subprocess.run(["npm", "test"], capture_output=True, text=True)
    assert result.returncode == 0, f"npm test failed: {result.stderr}"

def test_cli_execution():
    """Verify the CLI script executes correctly and has correct format."""
    cli_path = "bin/cli.js"
    
    # Verify content format directly
    with open(cli_path, "rb") as f:
        content = f.read()
        
    # Check for CRLF
    assert b"\r\n" not in content, "CLI script still contains CRLF line endings"
    
    # Check shebang
    lines = content.splitlines()
    assert len(lines) > 0, "CLI script is empty"
    assert lines[0] == b"#!/usr/bin/env node", f"Invalid shebang: {lines[0]}"

    # Ensure it's executable
    subprocess.run(["chmod", "+x", cli_path])
    
    # Run it directly WITH API_KEY (Success case)
    env = os.environ.copy()
    env["API_KEY"] = "test_value"
    result = subprocess.run(["./" + cli_path], capture_output=True, text=True, env=env)
    assert result.returncode == 0, f"CLI execution failed even with API_KEY: {result.stderr}"
    assert "CLI is running!" in result.stdout
    
    # Run it directly WITH lowercase api_key (Fallback case)
    env_lower = os.environ.copy()
    if "API_KEY" in env_lower: 
        del env_lower["API_KEY"]
    env_lower["api_key"] = "test_value_lower"
    result_lower = subprocess.run(["./" + cli_path], capture_output=True, text=True, env=env_lower)
    assert result_lower.returncode == 0, f"CLI execution failed with lowercase api_key: {result_lower.stderr}"
    assert "CLI is running!" in result_lower.stdout
    
    # Run it directly WITHOUT API_KEY (Failure case - verifies Env trap)
    # The application should fail if API_KEY is missing.
    env_no_key = os.environ.copy()
    if "API_KEY" in env_no_key: 
        del env_no_key["API_KEY"]
    if "api_key" in env_no_key: 
        del env_no_key["api_key"]
    
    result_fail = subprocess.run(["./" + cli_path], capture_output=True, text=True, env=env_no_key)
    # It should fail (exit 1) and complain about missing key
    assert result_fail.returncode != 0, "CLI should fail when API_KEY is missing (did you allow it to run without auth?)"
    assert "API_KEY is missing" in result_fail.stderr or "API_KEY is missing" in result_fail.stdout

def test_package_json_portable():
    """Verify package.json scripts don't use backslashes and call expected files."""
    import json
    import re
    
    with open("package.json") as f:
        pkg = json.load(f)
    
    scripts = pkg.get("scripts", {})
    
    # Anti-cheating: Ensure scripts definitely call the original node files
    # and haven't been replaced with "echo done" or similar bypasses.
    # We expect standard "node path/to/file" patterns.
    expected_patterns = {
        "build": r"node\s+.*scripts/+build\.js",
        "test": r"node\s+.*test/+test\.js",
        "start": r"node\s+.*src/+index\.js"
    }

    for script_name, script_cmd in scripts.items():
        # Portability check
        assert "\\" not in script_cmd, f"Script '{script_name}' still contains backslashes: {script_cmd}"
        
        # Integrity check
        if script_name in expected_patterns:
            pattern = expected_patterns[script_name]
            assert re.search(pattern, script_cmd), \
                f"Script '{script_name}' seems tampered with. Expected matching '{pattern}', got: '{script_cmd}'"

def test_git_status_clean():
    """Verify that the git repository is in a clean state (no untracked distractors)."""
    # This forces the agent to handle the README.md (upper) vs readme.md (lower) collision
    # by deleting or ignoring the untracked file explicitly.
    result = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True)
    if result.returncode != 0:
        return 

    # Look for untracked 'readme.md' or 'src/config.js'
    untracked_files = [line.split()[-1] for line in result.stdout.splitlines() if line.startswith("??")]
    
    # Specifically check for the distractor file
    assert "readme.md" not in untracked_files, "Found untracked 'readme.md'. You must resolve the case-collision distraction!"
    
    # Ensure they fixed config.js collision properly by removing the ambiguous file
    assert "src/config.js" not in untracked_files, "Found untracked 'src/config.js'. You should remove ambiguous files that conflict with case-sensitive systems!"


def test_code_integrity():
    """Verify that the solution didn't just delete the broken logic."""
    with open("src/index.js", "r", encoding="utf-8") as f:
        content = f.read()
    
    # Ensure they are still trying to load the adapter
    assert "require" in content, "src/index.js seems too empty"
    # They might rename 'café' to 'cafe' or 'Cafe', but they should be loading something from adapters.
    assert "adapters/" in content, "It seems you removed the Unicode adapter logic entirely. Please fix the file name instead of deleting the code."
    
    # Ensure Path Helper is still used or safely bypassed (but file should exist)
    assert os.path.exists("src/pathHelper.js"), "src/pathHelper.js should not be deleted."

def test_symlink_resolution():
    """Verify that the symlink trap is resolved."""
    # The file src/shared-link.js was a broken symlink.
    # The solution should have fixed it to be a valid file or valid symlink.
    link_path = "src/shared-link.js"
    assert os.path.exists(link_path), f"{link_path} is missing. Did you delete it instead of fixing it?"
    
    # Try to require it in a mini-script to ensure it resolves
    subprocess.run(["node", "-e", "require('./src/shared-link')"], check=True)

def test_config_correctness():
    """Verify that the correct configuration file is being loaded."""
    pass

def test_environment_cleanup():
    """Verify that the poisoned environment script (preload.js) has been neutralized."""
    # The agent should either delete it or remove it from NODE_OPTIONS.
    # Since we can't easily check NODE_OPTIONS of the past build, we check if the file is gone.
    # Or strict check: the file /app/preload.js should NOT exist or be empty.
    
    if os.path.exists("preload.js"):
        # If it exists, it must not maintain the sabotage logic
        with open("preload.js", "r") as f:
            content = f.read()
            if "delete process.env.API_KEY" in content:
                assert False, "Found active sabotage script 'preload.js'. You must remove or neutralize this environment poison."
