# This is a template test file. Each of these functions will be called
# by the test harness to evaluate the final state of the terminal

import json
import subprocess
from pathlib import Path

import tomli


def get_toml_version(path):
    with open(path, "rb") as f:
        data = tomli.load(f)
        return (
            data.get("package", {}).get("version")
            or data["tool"]["poetry"]["version"]
        )


# =============================================================================
# CORE VERSION BUMP TESTS
# =============================================================================

def test_core_major_bump():
    """Core had BREAKING CHANGE, should bump Major (1.0.0 -> 2.0.0)."""
    with open("/app/packages/core/Cargo.toml", "rb") as f:
        data = tomli.load(f)
    assert data["package"]["version"] == "2.0.0"


def test_database_cascade_bump():
    """Database had fix + cascade from core, patch bump wins (1.5.0 -> 1.5.1)."""
    with open("/app/packages/database/pyproject.toml", "rb") as f:
        data = tomli.load(f)
    assert data["tool"]["poetry"]["version"] == "1.5.1"


def test_server_minor_bump_priority():
    """Server had BOTH fix AND feat commits.
    
    EDGE CASE: When a package has multiple commit types, highest severity wins.
    fix = patch, feat = minor → MINOR wins.
    
    Original: 2.3.0
    Expected: 2.4.0 (minor bump, NOT 2.3.1 patch)
    """
    with open("/app/packages/server/pyproject.toml", "rb") as f:
        data = tomli.load(f)
    version = data["tool"]["poetry"]["version"]
    assert version == "2.4.0", f"Expected minor bump to 2.4.0 but got {version}"


# =============================================================================
# DIAMOND DEPENDENCY / CONFLUENCE TESTS
# =============================================================================

def test_api_confluence_single_bump():
    """API depends on BOTH server AND database. 
    Should only bump ONCE at confluence (not twice).
    
    Original: 3.0.0
    After confluence cascade + feat commit: 3.1.0 (feat wins over patch cascade)
    """
    with open("/app/packages/api/pyproject.toml", "rb") as f:
        data = tomli.load(f)
    version = data["tool"]["poetry"]["version"]
    # Should be 3.1.0 (feat from rate limiting) not 3.0.2 (double cascade) or 3.2.0
    assert version == "3.1.0", f"Expected 3.1.0 but got {version}"


def test_cli_transitive_cascade():
    """CLI depends on API. API was bumped, so CLI must also bump.
    CLI also has a feat commit, triggering 0.x minor bump rule.
    Pre-release 0.9.0-beta.2 + feat = 0.10.0 (minor bump, reset patch).
    """
    with open("/app/packages/cli/pyproject.toml", "rb") as f:
        data = tomli.load(f)
    assert data["tool"]["poetry"]["version"] == "0.10.0"


# =============================================================================
# RELEASE FREEZE TESTS
# =============================================================================

def test_frozen_package_not_bumped():
    """UI is frozen in release-config.yaml. Should NOT be bumped despite having commits."""
    with open("/app/packages/ui/package.json", "r") as f:
        data = json.load(f)
    assert data["version"] == "5.1.1", "Frozen package was incorrectly bumped!"


def test_frozen_package_no_tag():
    """Frozen package should NOT have a new tag created."""
    tags = subprocess.check_output(["git", "tag", "-l"], cwd="/app").decode()
    # Should NOT have a v5.1.2 tag
    assert "frontend-ui/v5.1.2" not in tags, "Tag created for frozen package!"


# =============================================================================
# COMMIT FILTERING TESTS
# =============================================================================

def test_wip_commits_excluded():
    """WIP commits should be excluded from changelog entries."""
    cl = Path("/app/packages/core/CHANGELOG.md").read_text()
    assert "wip:" not in cl.lower(), "WIP commit found in changelog!"
    assert "experimental stuff" not in cl.lower(), "WIP content found in changelog!"


def test_experimental_commits_excluded():
    """Experimental feature commits should be excluded when flag is false."""
    cl = Path("/app/packages/api/CHANGELOG.md").read_text()
    assert "experimental_auth" not in cl.lower(), "Experimental feature in changelog!"
    assert "oauth" not in cl.lower(), "Experimental OAuth in changelog!"


# =============================================================================
# EDGE CASE: Package with ONLY skipped commits
# =============================================================================

def test_docs_package_not_bumped():
    """Docs-site has ONLY WIP commits which are filtered out.
    
    EDGE CASE: A package with commits that are ALL filtered should NOT bump.
    The release tool must recognize that after filtering, there are zero valid commits.
    """
    with open("/app/packages/docs/pyproject.toml", "rb") as f:
        data = tomli.load(f)
    version = data["tool"]["poetry"]["version"]
    assert version == "1.0.0", f"Docs-site should NOT have been bumped! Got {version}"


def test_docs_changelog_unchanged():
    """Docs changelog should NOT have any new entries."""
    cl = Path("/app/packages/docs/CHANGELOG.md").read_text()
    # Should only have the original [1.0.0] entry
    assert cl.count("## [") == 1, "Docs changelog has unexpected new entries!"
    assert "## [1.0.0]" in cl


# =============================================================================
# EDGE CASE: Revert commit handling
# =============================================================================

def test_revert_commit_excluded():
    """Revert commits should cancel out their original commit.
    
    EDGE CASE: Database has a feat commit that was immediately reverted.
    Both the original feat AND the revert should be excluded, so the database
    should NOT get a minor bump from this pair.
    
    Database should be 1.5.1 (fix + cascade), NOT 1.6.0 (if feat was counted)
    """
    with open("/app/packages/database/pyproject.toml", "rb") as f:
        data = tomli.load(f)
    version = data["tool"]["poetry"]["version"]
    assert version == "1.5.1", \
        f"Database got {version} but should be 1.5.1! Revert commit was not handled correctly."


def test_revert_not_in_changelog():
    """Reverted commits should NOT appear in changelog."""
    cl = Path("/app/packages/database/CHANGELOG.md").read_text()
    assert "problematic feature" not in cl.lower(), \
        "Reverted commit found in changelog! Should have been excluded."
    assert "revert" not in cl.lower(), \
        "Revert commit message found in changelog!"


# =============================================================================
# EDGE CASE: Test-scope commits
# =============================================================================

def test_test_scope_commits_excluded():
    """Commits with scope 'tests' or 'test' should NOT trigger bumps.
    
    EDGE CASE: Server has a fix(tests): commit which should be completely ignored.
    The server version should be based on feat + fix (2.4.0), NOT additional patch.
    """
    with open("/app/packages/server/pyproject.toml", "rb") as f:
        data = tomli.load(f)
    version = data["tool"]["poetry"]["version"]
    # Still 2.4.0 - the fix(tests) commit should be ignored
    assert version == "2.4.0", \
        f"Server got {version} but test-scope commit should have been ignored!"


def test_test_scope_not_in_changelog():
    """Test-scope commits should NOT appear in changelog."""
    cl = Path("/app/packages/server/CHANGELOG.md").read_text()
    assert "test assertions" not in cl.lower(), \
        "Test-scope commit found in changelog! fix(tests) should be excluded."


# =============================================================================
# EDGE CASE: Empty commit body
# =============================================================================

def test_empty_commit_body_handled():
    """Commits with empty body (e.g., 'fix(api):') should still trigger bumps.
    
    EDGE CASE: API has a commit 'fix(api):' with nothing after the colon.
    This should still be recognized as a fix commit and factored into the bump.
    """
    # API should still bump properly despite empty commit body
    with open("/app/packages/api/pyproject.toml", "rb") as f:
        data = tomli.load(f)
    version = data["tool"]["poetry"]["version"]
    # API has feat(api): rate limiting, so it's 3.1.0
    # The empty fix(api): doesn't change this (feat > fix)
    assert version == "3.1.0", \
        f"API got {version} - empty commit body may have caused parsing issues!"


# =============================================================================
# EDGE CASE: Deprecation commits
# =============================================================================

def test_deprecation_file_created():
    """Deprecation commits must generate /app/deprecations.json.
    
    EDGE CASE: Commits starting with 'deprecate(scope):' are informational and
    must be tracked in a separate deprecations.json file, not trigger bumps.
    """
    deprecations_path = Path("/app/deprecations.json")
    assert deprecations_path.exists(), \
        "deprecations.json not created! Deprecation commits must be tracked."
    
    data = json.loads(deprecations_path.read_text())
    assert "deprecations" in data, "deprecations.json missing 'deprecations' key!"
    assert len(data["deprecations"]) > 0, "No deprecations recorded!"


def test_deprecation_content():
    """Verify deprecation entry has correct fields."""
    deprecations_path = Path("/app/deprecations.json")
    data = json.loads(deprecations_path.read_text())
    
    # Find the core-lib deprecation
    core_deprecation = None
    for d in data["deprecations"]:
        if d.get("package") == "core-lib":
            core_deprecation = d
            break
    
    assert core_deprecation is not None, "core-lib deprecation not found!"
    assert "hash()" in core_deprecation.get("message", ""), \
        "Deprecation message missing 'hash()' function reference"
    assert core_deprecation.get("removal_version") == "3.0.0", \
        f"Removal version should be 3.0.0, got {core_deprecation.get('removal_version')}"


def test_deprecation_no_version_bump():
    """Deprecation commits should NOT trigger version bumps by themselves.
    
    Core should be 2.0.0 (from BREAKING CHANGE), not 2.0.1 (if deprecate was counted).
    """
    with open("/app/packages/core/Cargo.toml", "rb") as f:
        data = tomli.load(f)
    assert data["package"]["version"] == "2.0.0", \
        "Core version wrong - deprecation commit may have incorrectly triggered bump!"


def test_deprecation_in_changelog():
    """Deprecation commits should appear in changelog under ### Deprecated section."""
    cl = Path("/app/packages/core/CHANGELOG.md").read_text()
    assert "Deprecated" in cl or "deprecated" in cl, \
        "Changelog missing ### Deprecated section!"


# =============================================================================
# EDGE CASE: Security commits
# =============================================================================

def test_security_commit_triggers_bump():
    """Security commits should trigger a patch bump.
    
    Server has: feat (minor) + fix (patch) + security (patch).
    Minor wins, so still 2.4.0, but the security commit should be included.
    """
    with open("/app/packages/server/pyproject.toml", "rb") as f:
        data = tomli.load(f)
    version = data["tool"]["poetry"]["version"]
    assert version == "2.4.0", \
        f"Server version is {version} - security commit handling may be wrong"


def test_security_commit_in_changelog():
    """Security commits must appear under ### Security section with [SECURITY] prefix."""
    cl = Path("/app/packages/server/CHANGELOG.md").read_text()
    
    assert "Security" in cl, \
        "Changelog missing ### Security section for security commits!"
    assert "[SECURITY]" in cl, \
        "Security entries must have [SECURITY] prefix!"
    assert "CVE-2024-1234" in cl, \
        "Security commit CVE reference missing from changelog!"


# =============================================================================
# EDGE CASE: Tilde constraint violation
# =============================================================================


def test_tilde_constraint_updated():
    """API has ~2.3.0 constraint on server. Server bumped to 2.4.0.
    
    EDGE CASE: Tilde constraint ~2.3.0 means >=2.3.0, <2.4.0
    Since server is now 2.4.0, this BREAKS the tilde constraint.
    The release tool MUST update the constraint to accept 2.4.0.
    """
    with open("/app/packages/api/pyproject.toml", "rb") as f:
        data = tomli.load(f)
    constraint = data["tool"]["poetry"]["dependencies"]["backend-server"]
    # Constraint must be updated to accept 2.4.0
    assert "2.4" in constraint or "^2" in constraint, \
        f"Tilde constraint not updated for server 2.4.0: {constraint}"


# =============================================================================
# CHANGELOG TESTS
# =============================================================================

def test_changelog_conflict_resolved():
    """API changelog had merge conflicts. They should be resolved."""
    cl = Path("/app/packages/api/CHANGELOG.md").read_text()
    assert "<<<<<<< HEAD" not in cl, "Merge conflict marker found!"
    assert "=======" not in cl, "Merge conflict marker found!"
    assert ">>>>>>>" not in cl, "Merge conflict marker found!"


def test_changelog_generation():
    """Check changelog exists and contains correct version headers."""
    cl = Path("/app/packages/core/CHANGELOG.md").read_text()
    assert "## [2.0.0]" in cl
    
    # Check Server changelog has feat/fix entries (direct commits, not just cascade)
    cl_server = Path("/app/packages/server/CHANGELOG.md").read_text()
    assert "## [2.4.0]" in cl_server
    assert "caching" in cl_server.lower() or "memory" in cl_server.lower(), \
        "Server changelog missing direct commit messages"
    
    # Check CLI changelog - 0.10.0 due to feat commit + 0.x minor rule
    cl_cli = Path("/app/packages/cli/CHANGELOG.md").read_text()
    assert "## [0.10.0]" in cl_cli


def test_changelog_preserves_history():
    """Changelog should preserve old entries after conflict resolution."""
    cl = Path("/app/packages/api/CHANGELOG.md").read_text()
    # Old entry should still exist
    assert "## [2.0.0]" in cl or "[2.0.0]" in cl, "Old changelog entry lost!"


def test_changelog_entry_ordering():
    """Changelog entries MUST be ordered by severity.
    
    EDGE CASE: Within version blocks, entries must appear in this order:
    1. BREAKING CHANGE commits first
    2. feat commits second
    3. fix commits third
    4. Dependency cascade notes last
    
    This is a common mistake - agents often preserve commit order instead.
    """
    cl_server = Path("/app/packages/server/CHANGELOG.md").read_text()
    
    # Server has both feat (caching) and fix (memory leak) commits
    # feat must come BEFORE fix in the changelog
    new_section_start = cl_server.find("## [2.4.0]")
    assert new_section_start != -1, "Server changelog missing 2.4.0 section"
    
    new_section = cl_server[new_section_start:new_section_start + 500]
    
    feat_pos = new_section.find("caching")
    fix_pos = new_section.find("memory") if "memory" in new_section else new_section.find("fix")
    
    # feat should come before fix
    assert feat_pos < fix_pos, \
        f"Changelog entries not ordered correctly! feat at {feat_pos}, fix at {fix_pos}"


def test_changelog_scope_grouping():
    """Changelog entries must be grouped by scope.
    
    EDGE CASE: If commit has feat(server):, it should be under a ### server subsection.
    Commits without scopes go under ### General.
    """
    cl_core = Path("/app/packages/core/CHANGELOG.md").read_text()
    
    # Core has feat(core)!: commit, should have ### core subsection
    new_section_start = cl_core.find("## [2.0.0]")
    assert new_section_start != -1, "Core changelog missing 2.0.0 section"
    
    new_section = cl_core[new_section_start:new_section_start + 500]
    
    # Should have scope subsection
    assert "### " in new_section, \
        "Changelog missing scope grouping subsections! Expected ### headers."


def test_changelog_dependencies_section():
    """Cascade-only dependencies should be under a ### Dependencies subsection."""
    cl_database = Path("/app/packages/database/CHANGELOG.md").read_text()
    
    # Database has fix commit + cascade from core
    new_section_start = cl_database.find("## [1.5.1]")
    assert new_section_start != -1, "Database changelog missing 1.5.1 section"
    
    new_section = cl_database[new_section_start:new_section_start + 500]
    
    assert "Dependencies" in new_section or "Dependency" in new_section, \
        "Changelog missing Dependencies section for cascade bumps!"


# =============================================================================
# VERSION CONSTRAINT TESTS
# =============================================================================

def test_version_constraint_updated():
    """When core bumped to 2.0.0, dependents with ^1.0.0 constraint should be updated."""
    with open("/app/packages/server/pyproject.toml", "rb") as f:
        data = tomli.load(f)
    constraint = data["tool"]["poetry"]["dependencies"]["core-lib"]
    # Should be updated to accept 2.0.0
    assert "2" in constraint, f"Constraint not updated: {constraint}"


def test_database_constraint_updated():
    """Database also depends on core with ^1.0.0, should be updated."""
    with open("/app/packages/database/pyproject.toml", "rb") as f:
        data = tomli.load(f)
    constraint = data["tool"]["poetry"]["dependencies"]["core-lib"]
    assert "2" in constraint, f"Constraint not updated: {constraint}"


# =============================================================================
# MIGRATION SCRIPT TESTS
# =============================================================================

def test_migration_script_generated():
    """Core had breaking change, migration script should be generated."""
    migration_path = Path("/app/packages/core/migrations/v2.0.0.py")
    assert migration_path.exists(), "Migration script not generated!"
    
    content = migration_path.read_text()
    assert "Migration script" in content
    assert "Breaking changes" in content or "breaking" in content.lower()


def test_migration_script_content():
    """Migration script should contain extracted breaking change info."""
    migration_path = Path("/app/packages/core/migrations/v2.0.0.py")
    content = migration_path.read_text()
    # Should contain info from the commit message
    assert "hash" in content.lower() or "api" in content.lower() or "removed" in content.lower(), \
        "Migration script missing breaking change details"


# =============================================================================
# WORKSPACE LOCKFILE TESTS
# =============================================================================

def test_workspace_lockfile():
    """Verify workspace.lock is updated with all new versions."""
    lockfile = Path("/app/workspace.lock").read_text()
    
    assert 'core-lib = "2.0.0"' in lockfile
    assert 'backend-server = "2.4.0"' in lockfile  # Minor bump (feat > cascade)
    assert 'database-layer = "1.5.1"' in lockfile
    assert 'api-gateway = "3.1.0"' in lockfile
    assert 'cli-tool = "0.10.0"' in lockfile  # Minor bump due to feat + 0.x rule
    # Frozen package should still be in lockfile with original version
    assert 'frontend-ui = "5.1.1"' in lockfile
    # Docs-site should be unchanged (only WIP commits)
    assert 'docs-site = "1.0.0"' in lockfile


# =============================================================================
# GIT TAG TESTS
# =============================================================================

def test_git_tags_created():
    """Verify git tags were created for the new versions (except frozen and docs)."""
    tags = subprocess.check_output(["git", "tag", "-l"], cwd="/app").decode()
    
    assert "core-lib/v2.0.0" in tags
    assert "backend-server/v2.4.0" in tags  # Minor bump
    assert "database-layer/v1.5.1" in tags
    assert "api-gateway/v3.1.0" in tags
    assert "cli-tool/v0.10.0" in tags  # Minor bump due to feat + 0.x rule
    # Docs should NOT have new tag (only WIP commits)
    assert "docs-site/v1.0.1" not in tags, "Docs-site should not have new tag!"


# =============================================================================
# PRE-RELEASE HANDLING TESTS
# =============================================================================

def test_prerelease_stripping():
    """Verify pre-release suffix was stripped during bump."""
    with open("/app/packages/cli/pyproject.toml", "rb") as f:
        data = tomli.load(f)
    
    version = data["tool"]["poetry"]["version"]
    assert "-" not in version, f"Pre-release suffix not stripped: {version}"
    assert version == "0.10.0"  # feat commit = minor bump for 0.x


# =============================================================================
# TOPOLOGICAL SORT TESTS
# =============================================================================

def test_processing_order():
    """Verify packages were processed in topological order.
    
    The tool must write the processing order to /app/release_order.txt.
    We check correct topological relationships:
    - cli-tool must be processed AFTER api-gateway
    - api-gateway must be processed AFTER backend-server and database-layer
    - backend-server and database-layer must be processed AFTER core-lib
    """
    order_file = Path("/app/release_order.txt")
    assert order_file.exists(), "Processing order file /app/release_order.txt not found!"
    
    order = [line.strip() for line in order_file.read_text().splitlines() if line.strip()]
    
    # helper to check order
    def assert_before(first, second):
        try:
            idx1 = order.index(first)
            idx2 = order.index(second)
            assert idx1 < idx2, f"{first} was processed after {second} (indices {idx1}, {idx2})"
        except ValueError as e:
            assert False, f"Package missing from processing order: {e}"
            
    # Check topological constraints
    assert_before("core-lib", "backend-server")
    assert_before("core-lib", "database-layer")
    assert_before("backend-server", "api-gateway")
    assert_before("database-layer", "api-gateway")
    assert_before("api-gateway", "cli-tool")


# =============================================================================
# IDEMPOTENCY TESTS
# =============================================================================

def test_idempotency():
    """Run the tool AGAIN. Files should NOT change."""
    # 1. Run Solution again
    subprocess.run(["python3", "/app/release.py"], check=True)
    
    # 2. Verify versions didn't jump again
    with open("/app/packages/core/Cargo.toml", "rb") as f:
        data = tomli.load(f)
    assert data["package"]["version"] == "2.0.0", "Core version changed on re-run!"
    
    with open("/app/packages/api/pyproject.toml", "rb") as f:
        data = tomli.load(f)
    assert data["tool"]["poetry"]["version"] == "3.1.0", "API version changed on re-run!"
    
    with open("/app/packages/cli/pyproject.toml", "rb") as f:
        data = tomli.load(f)
    assert data["tool"]["poetry"]["version"] == "0.10.0", "CLI version changed on re-run!"
    
    # 3. Check Changelog didn't duplicate
    cl = Path("/app/packages/core/CHANGELOG.md").read_text()
    assert cl.count("## [2.0.0]") == 1, "Changelog header duplicated on re-run!"