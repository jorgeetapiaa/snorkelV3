# Polyglot Monorepo Release Tool

Build a Python script at `/app/release.py` that automates semantic versioning for a polyglot monorepo with complex dependency relationships.

## The Repository

You're working with a monorepo containing seven packages with a **diamond dependency graph**:

Each package has versioning tracked in its manifest file. The diamond structure means `api-gateway` has TWO parent dependencies that both trace back to `core-lib`.

Note: `docs-site` has only WIP commits which are filtered by skip patterns—it should NOT be bumped.

## What Your Script Must Do

When invoked with `python3 release.py`, the script should handle all of the following:

### 1. Parse Conventional Commits

Look at git log since each package's last tag and determine bump type:

- Commits starting with `fix` → Patch bump (0.0.x)
- Commits starting with `feat` → Minor bump (0.x.0)  
- Commits containing `BREAKING CHANGE` anywhere OR using `!:` syntax → Major bump (x.0.0)

The highest severity wins per package.

**Tag format (MANDATORY)**: Tags MUST follow the format `{package-name}/v{version}`. Examples:
- `core-lib/v2.0.0`
- `backend-server/v2.4.0`
- `cli-tool/v0.10.0`

**Expected final versions for this repo** (after running release.py):
| Package | Original | Final | Reason |
|---------|----------|-------|--------|
| core-lib | 1.0.0 | 2.0.0 | BREAKING CHANGE commit → major |
| backend-server | 2.3.0 | 2.4.0 | feat + fix + cascade → minor wins (max level) |
| database-layer | 1.5.0 | 1.5.1 | fix + cascade → patch (same level) |
| api-gateway | 3.0.0 | 3.1.0 | feat + cascade → minor wins (max level) |
| cli-tool | 0.9.0-beta.2 | 0.10.0 | feat (minor) > cascade (patch), strip pre-release, 0.x minor bump |
| frontend-ui | 5.1.1 | 5.1.1 | FROZEN - no changes at all |
| docs-site | 1.0.0 | 1.0.0 | Only WIP commits which are filtered → no bump |


### 2. Handle Commit Filtering

Read `/app/release-config.yaml` at the repo root. It contains:

```yaml
skip_commits:
  - "^wip:"
  - "^WIP:"
  - "^chore\\(deps\\):"
```

Commits matching ANY of these regex patterns MUST be excluded from version calculation AND changelog entries. A package with only skipped commits should not be bumped.

### 2a. Handle Revert Commits

**IMPORTANT EDGE CASE**: When a commit starts with `Revert "` (case-insensitive), it indicates that a previous commit is being undone. The release tool must:

1. Skip the revert commit itself from version calculation
2. Also exclude the **original commit being reverted** if both happened after the last release tag

**Example**: If commit history shows:
```
feat(database): add problematic feature  ← should be excluded
Revert "feat(database): add problematic feature"  ← marks the above as reverted
```

Both commits should be ignored, resulting in NO bump for database from this pair.

**Implementation hint**: Extract the original commit message from inside the `Revert "..."` quotes and mark it for exclusion.

### 2b. Handle Test-Scope Commits

Commits with the scope `tests` or `test` (e.g., `fix(tests): ...` or `feat(test): ...`) are internal testing changes and should be **completely ignored** for version bumping purposes. Add this pattern to your filtering:

- `fix(tests):` → Skip (doesn't affect package API)
- `feat(test):` → Skip (doesn't affect package API)
- `fix(api):` → NOT skipped (affects package API)

### 2c. Handle Empty Commit Bodies

Commits that follow conventional format but have empty bodies (e.g., `fix(api):` with nothing after the colon) should:
- Still be recognized as valid commits
- Trigger the appropriate version bump based on the type (`fix`, `feat`, etc.)
- NOT cause parsing errors or crashes



### 3. Handle Feature Flags

The config also contains feature flags:

```yaml
feature_flags:
  api-gateway:
    experimental_auth: false
```

When a feature flag is `false`, commits containing that flag name in brackets MUST be excluded from version bumps and changelogs for that package.

**Exact matching logic**: Search the commit message for `[experimental]` OR `[{flag_name}]` (case-insensitive). For example, if `experimental_auth: false`, exclude commits containing `[experimental]` or `[experimental_auth]` in the message.

### 4. Handle Release Freeze

The config specifies frozen packages:

```yaml
freeze:
  - frontend-ui
```

Frozen packages MUST be completely skipped. No version bump, no changelog update, no tag creation—even if they have valid commits.

### 5. Handle Diamond Dependency Cascading

This is the critical complexity. When a parent bumps, children must cascade. But at **confluence points** (where multiple parents meet), you must handle it correctly:

- `core-lib` bumps → both `backend-server` AND `database-layer` cascade (patch minimum)
- Both of those bump → `api-gateway` should receive only ONE cascade bump (the maximum level)
- `api-gateway` bumps → `cli-tool` cascades

**CRITICAL: Bump Level Precedence**

Bump levels are **NOT additive**. When a package has multiple bump sources (direct commits + cascade), take the **MAXIMUM** level:

| Source 1 | Source 2 | Result | Reason |
|----------|----------|--------|--------|
| feat (minor) | cascade (patch) | minor | Minor > Patch |
| fix (patch) | cascade (patch) | patch | Same level |
| BREAKING (major) | feat (minor) | major | Major > Minor |

**Example**: `cli-tool` has:
- Direct `feat` commit → minor bump
- Cascade from `api-gateway` → patch bump

Result: **minor bump** (0.10.0), NOT 0.11.0 (that would be additive, which is wrong).

**Important**: If `api-gateway` receives cascade from both `backend-server` (patch) AND `database-layer` (patch), it should NOT bump twice. It gets ONE patch bump total. You may use a visited/processed set to track this, or any other method that ensures idempotency within the run.


### 5a. Processing Order (Topological Sort)

Packages MUST be processed in **topological order** - all dependencies must be processed before their dependents. This ensures parent versions are finalized before children cascade.

**Algorithm**:
1. Build a dependency graph from manifest files
2. Perform topological sort using Kahn's algorithm or DFS
3. Process packages in sorted order (roots first, leaves last)
4. If a circular dependency is detected, print `ERROR: Circular dependency detected` and exit with code 1

**Verification Requirement**:
You MUST write the processing order to a file at `/app/release_order.txt`.
Format: One package name per line, in the order they were processed.
Example:
```text
core-lib
backend-server
database-layer
api-gateway
cli-tool
```

**Why this matters**: If you process `cli-tool` before `api-gateway`, you won't know `api-gateway`'s final version to cascade from.

### 6. Handle Version Constraints

Dependencies declare version constraints using semver ranges:

- Caret `^1.0.0` means `>=1.0.0, <2.0.0` (compatible with given version)
- Tilde `~2.3.0` means `>=2.3.0, <2.4.0` (patch-level changes only)

When a dependency is bumped:
1. Check if the new version still satisfies constraints in dependent packages
2. If the new version violates the constraint, UPDATE the constraint in the dependent's manifest

**Constraint update algorithm**:
- For **caret** constraints (`^X.Y.Z`): Update to `^{new_version}` (e.g., `^1.0.0` → `^2.0.0` when dep bumps to 2.0.0)
- For **tilde** constraints (`~X.Y.Z`): Update to `~{new_version}` (e.g., `~2.3.0` → `~2.4.0` when dep bumps to 2.4.0)

A tilde constraint `~2.3.0` does NOT accept `2.4.0` (minor bump), so you MUST update it to `~2.4.0`.

### 7. Handle Pre-Release Versions

The `cli-tool` package has version `0.9.0-beta.2`. When bumping pre-release versions:

- Parse base version (`0.9.0`) and pre-release identifier (`beta.2`) separately
- Strip the pre-release suffix when bumping
- Example: `0.9.0-beta.2` + patch = `0.9.1` (NOT `0.9.0-beta.3`)

### 7a. Handle 0.x Unstable Versions

For versions where major = 0 (unstable/development versions), semver has a special rule:

- **0.x versions**: The minor version acts like major for breaking changes
- When a 0.x package gets a **minor bump**, reset patch to 0
- Example: `0.9.1` + minor = `0.10.0` (NOT `0.9.2`)

This affects `cli-tool` if it receives a feat commit (minor bump).

### 8. Update Manifest Files

Update version strings in:
- `/app/packages/*/Cargo.toml` for Rust packages (`version = "x.y.z"`)
- `/app/packages/*/pyproject.toml` for Python packages (under `[tool.poetry]`)
- `/app/packages/*/package.json` for Node packages (`"version"` field)

Also update dependency constraint strings when needed (see section 6).

### 9. Resolve Changelog Conflicts

Some CHANGELOG.md files may contain **git merge conflict markers**:
```
<<<<<<< HEAD
## [3.0.0] - 2024-03-01
- API v3 release
=======
## [3.0.0] - 2024-03-01
- Major API overhaul
>>>>>>> feature-branch
```

Before adding new entries, you MUST:
1. Detect conflict markers (`<<<<<<<`, `=======`, `>>>>>>>`)
2. Resolve by keeping the content from the HEAD side (before `=======`)
3. Remove all conflict markers
4. Then prepend the new version entry

### 10. Generate Changelogs

For each bumped package, prepend an entry to its `CHANGELOG.md`:

```markdown
## [2.0.0] - 2024-12-04

### core
- feat(core)!: redesign hashing API - BREAKING CHANGE

### Dependencies
- Dependency update from core-lib
```

**Entry ordering (CRITICAL)**: Within each version block, entries MUST be ordered by severity:
1. BREAKING CHANGE commits first
2. `security:` commits second (under `### Security` subsection)
3. `feat` commits third
4. `fix` commits fourth
5. Dependency cascade notes last (under `### Dependencies`)

**Scope grouping**: Group entries by their commit scope. If a commit has `feat(api):`, create a `### api` subsection. Commits without scopes go under `### General`.

**Security commits**: Commits starting with `security:` MUST appear under a `### Security` subsection with `[SECURITY]` prefix. Example:
```markdown
### Security
- [SECURITY] fix authentication bypass vulnerability CVE-2024-1234
```

**Dependencies section (MANDATORY)**: ANY package that receives a cascade bump (bumped because a dependency was bumped) MUST include a `### Dependencies` subsection with an entry like `- Dependency update from {parent-package}`. This applies even if the package also has its own direct commits.

Format: `## [VERSION] - YYYY-MM-DD` followed by scope subsections with bullet points.

### 10a. Handle Deprecation Commits

**IMPORTANT**: Commits starting with `deprecate(scope):` are special:

1. They do **NOT** trigger version bumps by themselves (they're purely informational)
2. They MUST be tracked in a deprecation registry file

**Output file**: Create/update `/app/deprecations.json` with the following format:

```json
{
  "deprecations": [
    {
      "package": "core-lib",
      "message": "hash() function will be removed in v3.0.0 - use hash_v2() instead",
      "deprecated_in": "2.0.0",
      "removal_version": "3.0.0"
    }
  ]
}
```

**Parsing**: Extract the removal version from the message if it contains "removed in vX.Y.Z". If no removal version is specified, use the next major version.

**Changelog**: Deprecation commits should also appear in the changelog under a `### Deprecated` subsection.

### 10b. Handle Security Commits

Commits starting with `security:` (e.g., `security: fix authentication bypass`) must:

1. Trigger a **patch** bump (same as `fix:`)
2. Appear in changelog under `### Security` section (NOT under `### General` or any other scope)
3. Include `[SECURITY]` prefix in the changelog entry

Example commit: `security: fix authentication bypass vulnerability CVE-2024-1234`

Should appear as:
```markdown
### Security
- [SECURITY] fix authentication bypass vulnerability CVE-2024-1234
```


### 11. Generate Migration Scripts

For any package with a **BREAKING CHANGE** commit, generate a migration script:

**Path**: `packages/{pkg}/migrations/v{new_version}.py`

**Content Template**:
```python
"""
Migration script for {package_name} v{version}

Breaking changes:
{extracted_breaking_change_description}

Migration steps:
1. Update all calls to the deprecated API
2. See CHANGELOG.md for details
"""

def migrate():
    print("Migration required for {package_name} v{version}")
    print("Please review the breaking changes above.")
```

Parse the BREAKING CHANGE description from the commit message (the text after `BREAKING CHANGE:` or after `!:`).

### 12. Update Workspace Lockfile

Update `/app/workspace.lock` with all current versions:

```toml
[versions]
api-gateway = "3.0.1"
backend-server = "2.3.1"
cli-tool = "0.9.1"
core-lib = "2.0.0"
database-layer = "1.5.1"
frontend-ui = "5.1.1"
```

Note: Include ALL packages (even frozen ones with their unchanged versions).

### 13. Create Git Tags

Create git tags for each bumped package:
- Format: `{package-name}/v{new-version}`
- Example: `core-lib/v2.0.0`

Do NOT create tags for frozen or unbumped packages.

### 14. Be Idempotent

If run twice on the same HEAD commit, the second run should produce no changes.

**Implementation Strategy:**
1. **Use git tags for detection**: After bumping each package, create a tag `{pkg-name}/v{new-version}`. On subsequent runs, `git describe --tags --match '{pkg-name}/v*'` will return the new tag, so no new commits will appear in the range.
2. **Compare versions before writing**: Before writing a new version, check if the current version already equals or exceeds the target version. Skip the bump if so.
3. **Check changelog headers**: Before prepending a new entry, check if `## [{new-version}]` already exists in the changelog file.

**Expected behavior on second run:**
- No version files modified
- No duplicate changelog entries
- No new tags created (tags already exist)
- Exit code 0 (success, not error)

## Constraints

**Pre-installed libraries** (already available in the environment):
```python
import tomli     
import tomli_w    
import yaml       
import json       
import subprocess 
import re         
```

You may use regex instead of tomli_w for updating TOML files if preferred.

**Don't rely on**: cargo, npm, or poetry CLIs (parse files directly)

## Running the Tool

Execute with: `python3 /app/release.py`