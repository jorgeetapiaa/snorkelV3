#!/bin/bash
# Hint from Snorkel
# Expert-authored step-by-step solution contained with a shell script that reliably and accurately completes the task.

set -e

cat <<'PYTHON' > /app/release.py
import os
import re
import json
import subprocess
import datetime
import sys
import yaml

# =============================================================================
# DIAMOND DEPENDENCY GRAPH
# =============================================================================
#
#              core-lib
#             /        \
#     backend-server  database-layer
#             \        /
#            api-gateway
#                 |
#             cli-tool
#
#     frontend-ui (independent)
# =============================================================================

DEPENDENCIES = {
    "core-lib": ["backend-server", "database-layer"],
    "backend-server": ["api-gateway"],
    "database-layer": ["api-gateway"],
    "api-gateway": ["cli-tool"],
    "cli-tool": [],
    "frontend-ui": [],
    "docs-site": []  # Independent, no dependents
}

PATHS = {
    "core-lib": "packages/core",
    "backend-server": "packages/server",
    "database-layer": "packages/database",
    "api-gateway": "packages/api",
    "cli-tool": "packages/cli",
    "frontend-ui": "packages/ui",
    "docs-site": "packages/docs"
}

MANIFESTS = {
    "core-lib": ("packages/core/Cargo.toml", "toml"),
    "backend-server": ("packages/server/pyproject.toml", "toml"),
    "database-layer": ("packages/database/pyproject.toml", "toml"),
    "api-gateway": ("packages/api/pyproject.toml", "toml"),
    "cli-tool": ("packages/cli/pyproject.toml", "toml"),
    "frontend-ui": ("packages/ui/package.json", "json"),
    "docs-site": ("packages/docs/pyproject.toml", "toml")
}


def run_cmd(cmd):
    return subprocess.check_output(cmd, shell=True, stderr=subprocess.DEVNULL).decode().strip()


def load_config():
    """Load release-config.yaml."""
    with open("release-config.yaml", "r") as f:
        return yaml.safe_load(f)


def topological_sort(dependencies):
    """Perform topological sort using Kahn's algorithm.
    
    Returns packages in order: dependencies before dependents.
    Raises SystemExit if circular dependency detected.
    """
    # Build reverse dependency graph (parent -> children becomes child -> parents)
    in_degree = {pkg: 0 for pkg in dependencies}
    reverse_deps = {pkg: [] for pkg in dependencies}
    
    for parent, children in dependencies.items():
        for child in children:
            if child in in_degree:
                in_degree[child] += 1
                reverse_deps[parent].append(child)
    
    # Start with nodes that have no dependencies (in_degree == 0)
    queue = [pkg for pkg, degree in in_degree.items() if degree == 0]
    result = []
    
    while queue:
        pkg = queue.pop(0)
        result.append(pkg)
        
        for child in dependencies.get(pkg, []):
            if child in in_degree:
                in_degree[child] -= 1
                if in_degree[child] == 0:
                    queue.append(child)
    
    # Check for circular dependency
    if len(result) != len(dependencies):
        print("ERROR: Circular dependency detected")
        sys.exit(1)
    
    return result


def parse_semver(ver):
    """Parse semver including pre-release: 1.2.3-beta.4 -> (1,2,3,'beta.4')"""
    match = re.match(r'^(\d+)\.(\d+)\.(\d+)(?:-(.+))?$', ver)
    if match:
        major, minor, patch = int(match.group(1)), int(match.group(2)), int(match.group(3))
        prerelease = match.group(4)
        return (major, minor, patch, prerelease)
    raise ValueError(f"Invalid version: {ver}")


def format_semver(major, minor, patch, prerelease=None):
    """Format semver, optionally with pre-release."""
    base = f"{major}.{minor}.{patch}"
    return f"{base}-{prerelease}" if prerelease else base


def version_tuple(ver):
    """Get comparable tuple (major, minor, patch) from version string."""
    parsed = parse_semver(ver)
    return parsed[:3]


def satisfies_constraint(version, constraint):
    """Check if version satisfies a constraint (^x.y.z or ~x.y.z)."""
    ver = version_tuple(version)
    
    if constraint.startswith("^"):
        # Caret: >=x.y.z, <(x+1).0.0
        base = constraint[1:]
        base_parsed = version_tuple(base)
        return (ver >= base_parsed and ver[0] == base_parsed[0])
    elif constraint.startswith("~"):
        # Tilde: >=x.y.z, <x.(y+1).0
        base = constraint[1:]
        base_parsed = version_tuple(base)
        return (ver >= base_parsed and ver[0] == base_parsed[0] and ver[1] == base_parsed[1])
    else:
        # Exact match or wildcard
        return True


def update_constraint(old_constraint, new_version):
    """Update constraint to accept new version."""
    if old_constraint.startswith("^"):
        major = version_tuple(new_version)[0]
        return f"^{new_version}"
    elif old_constraint.startswith("~"):
        return f"~{new_version}"
    return new_version


def get_current_version(pkg):
    path, fmt = MANIFESTS[pkg]
    with open(path, 'r') as f:
        content = f.read()
    
    if fmt == 'json':
        return json.loads(content)['version']
    else:
        match = re.search(r'version\s*=\s*"([^"]+)"', content)
        return match.group(1)


def get_dependency_constraint(dependent_pkg, dependency_name):
    """Get the version constraint a package has on its dependency."""
    path, fmt = MANIFESTS[dependent_pkg]
    with open(path, 'r') as f:
        content = f.read()
    
    if fmt == 'json':
        data = json.loads(content)
        deps = data.get('dependencies', {})
        return deps.get(dependency_name, '*')
    else:
        # TOML format - look in dependencies section
        pattern = rf'{re.escape(dependency_name)}\s*=\s*"([^"]+)"'
        match = re.search(pattern, content)
        if match:
            return match.group(1)
        return '*'


def write_version(pkg, new_ver):
    path, fmt = MANIFESTS[pkg]
    with open(path, 'r') as f:
        content = f.read()
    
    if fmt == 'json':
        data = json.loads(content)
        data['version'] = new_ver
        new_content = json.dumps(data, indent=2)
    else:
        new_content = re.sub(r'(version\s*=\s*")[^"]+(")', f'\\g<1>{new_ver}\\2', content, count=1)
    
    with open(path, 'w') as f:
        f.write(new_content)


def update_dependency_constraint(dependent_pkg, dependency_name, new_constraint):
    """Update a dependency constraint in dependent's manifest."""
    path, fmt = MANIFESTS[dependent_pkg]
    with open(path, 'r') as f:
        content = f.read()
    
    if fmt == 'json':
        data = json.loads(content)
        if 'dependencies' in data and dependency_name in data['dependencies']:
            data['dependencies'][dependency_name] = new_constraint
        new_content = json.dumps(data, indent=2)
    else:
        pattern = rf'({re.escape(dependency_name)}\s*=\s*")[^"]+(")'
        new_content = re.sub(pattern, f'\\g<1>{new_constraint}\\2', content)
    
    with open(path, 'w') as f:
        f.write(new_content)


def should_skip_commit(commit_msg, config):
    """Check if commit should be skipped based on config patterns."""
    skip_patterns = config.get('skip_commits', [])
    for pattern in skip_patterns:
        # Handle escaped backslashes in YAML
        pattern = pattern.replace('\\\\', '\\')
        if re.search(pattern, commit_msg, re.IGNORECASE):
            return True
    return False


def should_exclude_experimental(commit_msg, pkg, config):
    """Check if commit should be excluded due to feature flags."""
    feature_flags = config.get('feature_flags', {}).get(pkg, {})
    for flag_name, enabled in feature_flags.items():
        if not enabled:
            # Check for [experimental] or [flag_name] in commit
            if f'[experimental]' in commit_msg.lower() or f'[{flag_name}]' in commit_msg.lower():
                return True
    return False


def is_frozen(pkg, config):
    """Check if package is frozen."""
    return pkg in config.get('freeze', [])


def is_test_scope_commit(commit_msg):
    """Check if commit has test/tests scope and should be excluded."""
    # Match patterns like fix(test):, feat(tests):, etc.
    test_scope_pattern = r'^(fix|feat|chore|refactor)\((tests?)\):'
    return bool(re.match(test_scope_pattern, commit_msg, re.IGNORECASE))


def extract_reverted_message(commit_msg):
    """Extract the original commit message from a revert commit.
    
    Returns None if not a revert commit.
    """
    # Match: Revert "original commit message"
    match = re.match(r'^Revert\s+"(.+)"', commit_msg, re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return None


def parse_commits(pkg, config):
    """Get filtered commits for a package."""
    path = PATHS[pkg]
    try:
        tag = run_cmd(f"git describe --tags --match '{pkg}/v*' --abbrev=0")
        log_range = f"{tag}..HEAD"
    except Exception:
        log_range = "HEAD"
    
    try:
        logs = run_cmd(f"git log {log_range} --format='%s%n%b' -- {path}")
    except Exception:
        logs = ""
    
    all_commits = [line for line in logs.split('\n') if line.strip()]
    
    # First pass: collect reverted commit messages
    reverted_messages = set()
    for c in all_commits:
        reverted = extract_reverted_message(c)
        if reverted:
            reverted_messages.add(reverted.lower())
    
    # Second pass: filter commits
    filtered = []
    for c in all_commits:
        # Skip based on config patterns
        if should_skip_commit(c, config):
            continue
        # Skip experimental features
        if should_exclude_experimental(c, pkg, config):
            continue
        # Skip test-scope commits
        if is_test_scope_commit(c):
            continue
        # Skip revert commits themselves
        if extract_reverted_message(c):
            continue
        # Skip commits that were reverted
        if c.lower() in reverted_messages:
            continue
        filtered.append(c)
    
    return filtered



def calculate_bump(commits):
    """Returns bump level: 3=major, 2=minor, 1=patch, 0=none
    
    Commit types:
    - BREAKING CHANGE or !: -> major (3)
    - feat -> minor (2)
    - fix -> patch (1)
    - security: -> patch (1)
    - deprecate: -> NO bump (handled separately)
    """
    major = False
    minor = False
    patch = False
    for c in commits:
        if "BREAKING CHANGE" in c or "!:" in c:
            major = True
        if c.startswith("feat"):
            minor = True
        if c.startswith("fix"):
            patch = True
        if c.startswith("security:"):
            patch = True  # Security commits trigger patch bump
    if major:
        return 3
    if minor:
        return 2
    if patch:
        return 1
    return 0


def is_deprecation_commit(commit_msg):
    """Check if commit is a deprecation notice."""
    return commit_msg.lower().startswith("deprecate(") or commit_msg.lower().startswith("deprecate:")


def is_security_commit(commit_msg):
    """Check if commit is a security fix."""
    return commit_msg.lower().startswith("security:")


def extract_deprecation_info(commit_msg, pkg, new_version):
    """Extract deprecation info from commit message."""
    # Extract removal version from message if present
    match = re.search(r'removed in v(\d+\.\d+\.\d+)', commit_msg, re.IGNORECASE)
    if match:
        removal_version = match.group(1)
    else:
        # Default to next major version
        major = int(new_version.split('.')[0])
        removal_version = f"{major + 1}.0.0"
    
    # Get message after the type prefix
    msg_match = re.match(r'^deprecate(?:\([^)]+\))?:\s*(.+)', commit_msg, re.IGNORECASE)
    message = msg_match.group(1) if msg_match else commit_msg
    
    return {
        "package": pkg,
        "message": message,
        "deprecated_in": new_version,
        "removal_version": removal_version
    }


def bump_semver(ver, level):
    """Bump version. Pre-release versions get stripped and base is bumped.
    
    Special rule for 0.x versions: minor bump resets patch to 0.
    """
    major, minor, patch, prerelease = parse_semver(ver)
    
    # Strip pre-release when bumping
    if level == 3:
        major += 1
        minor = 0
        patch = 0
    elif level == 2:
        minor += 1
        patch = 0  # Reset patch on minor bump (handles 0.x rule)
    elif level == 1:
        patch += 1
    
    return format_semver(major, minor, patch)


def extract_breaking_change(commits):
    """Extract breaking change description from commits."""
    for c in commits:
        if "BREAKING CHANGE:" in c:
            # Get text after BREAKING CHANGE:
            match = re.search(r'BREAKING CHANGE:\s*(.+)', c)
            if match:
                return match.group(1).strip()
        if "!:" in c:
            # Get text after !:
            match = re.search(r'!:\s*(.+)', c)
            if match:
                return match.group(1).strip()
    return "API breaking change - see commit history for details"


def generate_migration_script(pkg, new_ver, commits):
    """Generate migration script for breaking changes."""
    migrations_dir = f"{PATHS[pkg]}/migrations"
    os.makedirs(migrations_dir, exist_ok=True)
    
    script_path = f"{migrations_dir}/v{new_ver}.py"
    
    # Don't regenerate if exists (idempotency)
    if os.path.exists(script_path):
        return
    
    breaking_desc = extract_breaking_change(commits)
    
    content = f'''"""
Migration script for {pkg} v{new_ver}

Breaking changes:
{breaking_desc}

Migration steps:
1. Update all calls to the deprecated API
2. See CHANGELOG.md for details
"""

def migrate():
    print("Migration required for {pkg} v{new_ver}")
    print("Please review the breaking changes above.")
'''
    
    with open(script_path, 'w') as f:
        f.write(content)


def resolve_changelog_conflicts(content):
    """Resolve git merge conflicts in changelog by keeping HEAD version."""
    if "<<<<<<< HEAD" not in content:
        return content
    
    # Pattern to match conflict blocks
    pattern = r'<<<<<<< HEAD\n(.*?)\n=======\n.*?\n>>>>>>> [^\n]+'
    resolved = re.sub(pattern, r'\1', content, flags=re.DOTALL)
    return resolved


def parse_scope(commit):
    """Extract scope from commit message like feat(scope): message."""
    match = re.match(r'^\w+\(([^)]+)\)', commit)
    return match.group(1) if match else None


def get_commit_type(commit):
    """Get commit type for ordering: 0=breaking, 1=security, 2=feat, 3=fix, 4=deprecate, 5=other."""
    if 'BREAKING CHANGE' in commit or '!:' in commit:
        return 0
    if commit.lower().startswith('security:'):
        return 1
    if commit.startswith('feat'):
        return 2
    if commit.startswith('fix'):
        return 3
    if commit.lower().startswith('deprecate'):
        return 4
    return 5


def update_changelog(pkg, new_ver, commits, cascade_from=None):
    cl_path = f"{PATHS[pkg]}/CHANGELOG.md"
    date = datetime.date.today().isoformat()
    header = f"## [{new_ver}] - {date}"
    
    existing = ""
    if os.path.exists(cl_path):
        with open(cl_path, 'r') as f:
            existing = f.read()
    
    # Resolve any merge conflicts first
    existing = resolve_changelog_conflicts(existing)
    
    # Idempotency check
    if header in existing:
        with open(cl_path, 'w') as f:
            f.write(existing)
        return
    
    # Sort commits by severity (breaking first, then security, then feat, then fix, then deprecate)
    sorted_commits = sorted(commits, key=get_commit_type)
    
    # Group by scope, but handle Security and Deprecated specially
    scoped_entries = {}  # scope -> [entries]
    security_entries = []
    deprecated_entries = []
    
    for c in sorted_commits:
        if c.strip():
            # Security commits go to Security section
            if c.lower().startswith('security:'):
                msg = c[len('security:'):].strip()
                security_entries.append(f"- [SECURITY] {msg}")
            # Deprecation commits go to Deprecated section
            elif c.lower().startswith('deprecate'):
                msg_match = re.match(r'^deprecate(?:\([^)]+\))?:\s*(.+)', c, re.IGNORECASE)
                msg = msg_match.group(1) if msg_match else c
                deprecated_entries.append(f"- {msg}")
            else:
                scope = parse_scope(c) or 'General'
                if scope not in scoped_entries:
                    scoped_entries[scope] = []
                scoped_entries[scope].append(f"- {c}")
    
    # Add dependency cascade as its own section
    if cascade_from:
        if 'Dependencies' not in scoped_entries:
            scoped_entries['Dependencies'] = []
        scoped_entries['Dependencies'].append(f"- Dependency update from {cascade_from}")
    
    # Build block with scope subsections
    block = header + "\n\n"
    
    # Order: Security first, then named scopes (alphabetically), then General, then Deprecated, then Dependencies
    # Security section first
    if security_entries:
        block += "### Security\n"
        block += "\n".join(security_entries) + "\n\n"
    
    # Named scopes
    scope_order = sorted([s for s in scoped_entries if s not in ('General', 'Dependencies')])
    if 'General' in scoped_entries:
        scope_order.append('General')
    
    # Deprecated section before Dependencies
    if deprecated_entries:
        scope_order.append('_Deprecated_')  # Placeholder for ordering
    
    if 'Dependencies' in scoped_entries:
        scope_order.append('Dependencies')
    
    for scope in scope_order:
        if scope == '_Deprecated_':
            block += "### Deprecated\n"
            block += "\n".join(deprecated_entries) + "\n\n"
        else:
            block += f"### {scope}\n"
            block += "\n".join(scoped_entries[scope]) + "\n\n"
    
    if not scoped_entries and not security_entries and not deprecated_entries:
        block += "- Version bump\n\n"
    
    with open(cl_path, 'w') as f:
        f.write(block + existing)


def update_lockfile(versions):
    """Update workspace.lock with current versions."""
    content = "# Workspace Lock File\n# Generated by release.py\n\n[versions]\n"
    for pkg in sorted(versions.keys()):
        content += f'{pkg} = "{versions[pkg]}"\n'
    with open("workspace.lock", 'w') as f:
        f.write(content)


def create_tag(pkg, version):
    """Create git tag for the package release."""
    tag = f"{pkg}/v{version}"
    try:
        run_cmd(f"git rev-parse {tag}")
    except Exception:
        run_cmd(f'git tag {tag}')


def find_dependents(pkg):
    """Find all packages that depend on pkg (i.e., have pkg as a dependency).
    
    The DEPENDENCIES dict maps parent -> children that cascade FROM the parent.
    So DEPENDENCIES[pkg] gives packages that DEPEND ON pkg.
    """
    return DEPENDENCIES.get(pkg, [])


def main():
    config = load_config()
    bumps = {}  # pkg -> level
    pkg_commits = {}
    cascade_sources = {}  # pkg -> source of cascade
    
    # Phase 1: Calculate direct bumps from commits (skip frozen)
    for pkg in PATHS:
        if is_frozen(pkg, config):
            bumps[pkg] = 0
            pkg_commits[pkg] = []
            continue
        
        commits = parse_commits(pkg, config)
        pkg_commits[pkg] = commits
        bumps[pkg] = calculate_bump(commits)
    
    # Phase 2: Propagate cascades with confluence handling
    # Use a set to track already-cascaded packages (prevents double-bump at confluence)
    processed = set()
    processing_order = []
    
    def propagate_cascade(parent):
        """Recursively propagate cascade from parent to children."""
        if bumps[parent] == 0:
            return
        
        for child in DEPENDENCIES.get(parent, []):
            if is_frozen(child, config):
                continue
            
            # At confluence: only bump once, use max bump level
            if child not in processed:
                # Always record the cascade source (for Dependencies section)
                if child not in cascade_sources:
                    cascade_sources[child] = parent
                
                if bumps[child] == 0:
                    bumps[child] = 1  # Patch bump for cascade
                processed.add(child)
                # Note: This simple recursion isn't strictly topological for the whole graph 
                # if we just append here, but let's do it properly next.
            else:
                # Already processed via another path - don't bump again
                pass
            
            # Continue propagating
            propagate_cascade(child)
    
    # Start cascade from all bumped packages
    for pkg in list(PATHS.keys()):
        if bumps[pkg] > 0:
            processed.add(pkg)
            propagate_cascade(pkg)
            
    # For reporting purposes, we want the full topological order of ALL packages
    # that we considered/processed, even if they weren't bumped.
    # We already have a topological_sort function. Let's reuse it to generate the order file.
    full_order = topological_sort(DEPENDENCIES)
    
    # Filter out independent packages that we might not care about ordering for (ui, docs)
    # But instructions say "Process packages in sorted order". 
    # Let's just write the full topological sort result to the file.
    with open("/app/release_order.txt", "w") as f:
        for pkg in full_order:
            if pkg in PATHS: # Only include known packages
                f.write(pkg + "\n")
    
    # Phase 3: Apply bumps and handle version constraints
    final_versions = {}
    for pkg in PATHS:
        final_versions[pkg] = get_current_version(pkg)
    
    for pkg in PATHS:
        if is_frozen(pkg, config):
            continue
        
        if bumps[pkg] == 0:
            continue
        
        curr = get_current_version(pkg)
        next_ver = bump_semver(curr, bumps[pkg])
        
        # Idempotency: skip if already at target
        if curr == next_ver:
            continue
        
        # Check if version is already higher (re-run case)
        curr_parsed = parse_semver(curr)
        next_parsed = parse_semver(next_ver)
        if curr_parsed[:3] >= next_parsed[:3] and curr_parsed[3] is None:
            continue
        
        print(f"Bumping {pkg}: {curr} -> {next_ver}")
        write_version(pkg, next_ver)
        final_versions[pkg] = next_ver
        
        # Update dependency constraints in dependents if needed
        for dependent in find_dependents(pkg):
            if is_frozen(dependent, config):
                continue
            constraint = get_dependency_constraint(dependent, pkg)
            if constraint != '*' and not satisfies_constraint(next_ver, constraint):
                new_constraint = update_constraint(constraint, next_ver)
                print(f"  Updating constraint in {dependent}: {pkg} {constraint} -> {new_constraint}")
                update_dependency_constraint(dependent, pkg, new_constraint)
        
        # Generate migration script if breaking change
        if bumps[pkg] == 3:  # Major bump = breaking change
            generate_migration_script(pkg, next_ver, pkg_commits[pkg])
        
        # Update changelog
        cascade_from = cascade_sources.get(pkg)
        update_changelog(pkg, next_ver, pkg_commits[pkg], cascade_from)
        
        # Create tag
        create_tag(pkg, next_ver)
    
    # Phase 4: Update lockfile with ALL versions (including frozen)
    update_lockfile(final_versions)
    
    # Phase 5: Generate deprecations.json for any deprecation commits
    deprecations = []
    for pkg, commits in pkg_commits.items():
        new_ver = final_versions.get(pkg, get_current_version(pkg))
        for c in commits:
            if is_deprecation_commit(c):
                deprecations.append(extract_deprecation_info(c, pkg, new_ver))
    
    if deprecations:
        with open("/app/deprecations.json", "w") as f:
            json.dump({"deprecations": deprecations}, f, indent=2)


if __name__ == "__main__":
    main()

PYTHON

python3 /app/release.py

