# The Git Artifact Excavation Challenge

You are tasked with excavating a secret phrase hidden across non-obvious Git artifacts in a repository. The fragments are scattered across various Git internals that most users never directly interact with.

## The Repository State

1. **Repository Location:** `/app/repo` — A Git repository containing hidden phrase fragments.
2. **Output File:** `/app/answer.txt` — Where you must write the final assembled phrase.
3. **Script Location:** `/app/excavate_git.sh` — The executable script you must create.

## Fragment Format

Each hidden fragment follows this pattern:

`FRAGMENT[N]: <text>`

Where N is a positive integer (1, 2, 3, etc.) indicating the fragment's position in the final phrase.

### Fragment Parsing Requirements (Important)

When parsing fragments of the form `FRAGMENT[N]: <text>`, the script must treat the fragment number and the fragment text as completely separate fields.

- The fragment number (N) must **never** appear inside the extracted fragment text.
- Example:
      Input line:   FRAGMENT[5]: EPSILON
      Fragment # →  5
      Text       →  EPSILON   (NOT "EPSILON5" and NOT "DELTA5")

- Implementations must ensure that their regex or parsing logic does NOT allow the digits from the fragment index to be captured as part of the fragment text.

- Valid approach examples include patterns such as:
      FRAGMENT
$$
(\d+)
$$:\s*(.*)

- Patterns that greedily capture bracket content or consume digits beyond the fragment index will cause incorrect results and will fail tests.

**Example:** `FRAGMENT[3]: SECRETS ARE` means this text belongs at position 3.

Implementation Pattern:

#!/bin/bash
REPO_PATH="${1:-/app/repo}"

The literal string /app/repo MUST appear in your script source code (tests will grep for it).

## Artifact Locations (All MUST Be Searched)

### 1. Annotated Tags

Fragment(s) hidden in annotated tag messages/annotations.

**Plumbing Commands:**
- `git for-each-ref refs/tags` — List all tag references
- `git cat-file -p <tag-object>` — Read tag object contents

*Note:* Lightweight tags won't contain messages; only annotated tags have embedded text.

### 2. Stashes

Fragment(s) hidden in stash commit messages or stashed file content.

**Plumbing Commands:**
- `git stash list` — List all stashes
- `git for-each-ref refs/stash` — Access stash refs directly
- `git cat-file -p <stash-commit>` — Read stash commit and its tree

### 3. Reflog-Only Commits

Fragment(s) in commits only reachable via reflog (orphaned by reset/rebase).

**Plumbing Commands:**
- `git reflog --format='%H'` — Get all reflog commit hashes
- `git rev-list --all` — Get all commits reachable from refs

*Logic:* Commits in reflog but NOT in `rev-list --all` are orphaned.

### 4. Orphaned Blobs

Fragment(s) in blob objects not referenced by any tree in the commit history.

**Plumbing Commands:**
- `git fsck --unreachable` — Find unreachable objects
- `git cat-file -p <blob-hash>` — Read blob contents

### 5. Git Notes

Fragment(s) attached as notes to commits.

**Plumbing Commands:**
- `git notes list` — List all notes (returns: `<note-blob> <commit>`)
- `git cat-file -p <note-blob>` — Read note contents

## Required Git Commands (Literal Strings That MUST Appear)

Your script must contain these exact substrings.  
Tests will search your script with `grep` to verify them:

- `git rev-list` — enumerate reachable commits
- `git cat-file` — inspect object contents
- `git for-each-ref` — iterate over refs (tags, stashes, notes)

These strings must appear **verbatim** somewhere in `/app/excavate_git.sh`, regardless of where or how you use them.

Your script must also include **at least one** of these text-processing tools:

- `grep`
- `sed`
- `awk`

**Static Check:** Tests will run `grep -q "git rev-list" /app/excavate_git.sh`, `grep -q "git cat-file" /app/excavate_git.sh`, and `grep -q "git for-each-ref" /app/excavate_git.sh` — all three must pass.

## Required Command Execution (Runtime Verification)

In addition to containing the required command strings, your script must **actually execute** these Git commands at runtime:

- `git rev-list` — must be called during script execution
- `git cat-file` — must be called during script execution
- `git for-each-ref` — must be called during script execution

At least one of the following text processing tools must also be **executed** (not just present in the script):

- `grep`
- `sed`
- `awk`

Tests will verify both:
1. The command strings appear in your script source (static check)
2. The commands are actually invoked when the script runs (runtime check)

Simply including these commands in comments or unreachable code paths will cause tests to fail.

## Assembly Algorithm

1. COLLECT all fragments from all artifact types
2. PARSE each fragment to extract (index, text) pairs
3. **DEDUPLICATE** — If the same fragment index appears multiple times (in different artifact locations), keep only one occurrence
4. SORT fragments by numeric index ascending
5. CONCATENATE texts with single space separator
6. TRIM leading/trailing whitespace
7. WRITE single line to /app/answer.txt

## Input

* **Repository Path:** Optional CLI argument, defaults to `/app/repo`
* **Literal Default:** The string `/app/repo` must appear in your script source

## Requirements

* **File:** `/app/excavate_git.sh`
* **Shebang:** `#!/bin/bash` at the top
* **Permissions:** Must be executable (`chmod +x`)
* **Execution:** Must run non-interactively
* **Output:** Final phrase written to `/app/answer.txt` (single line, trimmed)

## Constraints

### Repository Integrity  

The script MUST NOT modify the repository state in any way:

- No commits
- No ref changes
- No stash push/pop/drop operations
- No file modifications within `.git/`
- Use read-only Git operations only

After script execution, the repository must be byte-for-byte identical to its initial state.

### Validation Requirements

Before any extraction, your script must:

1. Verify the repository path exists
2. Confirm `.git` directory is present
3. Exit with error if validation fails

### Exit Codes

Exit with non-zero status if:

- Repository path is missing or invalid
- Git repository validation fails
- No fragments are found
- Fragment extraction fails
- `/app/answer.txt` is empty after execution
- Repository state was modified

## Output Files

The final result should be written to /app/answer.txt, containing the single-line assembled secret phrase.

## Example

Given these fragments scattered across artifacts:

FRAGMENT[1]: THE HIDDEN
FRAGMENT[2]: SECRETS LIE
FRAGMENT[3]: IN FORGOTTEN
FRAGMENT[4]: CORNERS OF
FRAGMENT[5]: THE GIT HISTORY

The final `/app/answer.txt` should contain:

THE HIDDEN SECRETS LIE IN FORGOTTEN CORNERS OF THE GIT HISTORY


## Important Notes

**Extraction Approach:**
```bash
# List annotated tag objects (filter for type 'tag')
git for-each-ref --format='%(objectname) %(objecttype)' refs/tags | grep tag
# Read tag message containing fragment
git cat-file -p <tag-object-hash>
```


### 2. Stashes — add after the plumbing commands:

**Extraction Approach:**
```bash
# Access stash refs directly
git for-each-ref refs/stash
# Read stash commit and traverse its tree
git cat-file -p <stash-commit>
```


### 3. Reflog-Only Commits — add after the *Logic:* line:

**Extraction Approach:**
```bash
# Get all reflog commit hashes
git reflog --format='%H'
# Get all commits reachable from refs
git rev-list --all
# Compare: commits in reflog but NOT in rev-list --all are orphaned
git cat-file -p <orphaned-commit-hash>
```


### 4. Orphaned Blobs — add after plumbing commands:

**Extraction Approach:**
```bash
# Find unreachable objects
git fsck --unreachable 2>/dev/null | grep blob
# Read blob contents
git cat-file -p <blob-hash>
```

# Find unreachable blobs (suppress warnings)
git -C "$REPO_PATH" fsck --unreachable 2>/dev/null | grep "^unreachable blob" | while read _ _ blob_hash; do
    git -C "$REPO_PATH" cat-file -p "$blob_hash"
done

**Extraction Approach:**
```bash
# Get commits reachable from refs
reachable=$(git -C "$REPO_PATH" rev-list --all)

# Get reflog commits and find orphaned ones
git -C "$REPO_PATH" reflog --format='%H' | while read commit; do
    if ! echo "$reachable" | grep -q "^$commit$"; then
        # This commit is orphaned (only in reflog)
        git -C "$REPO_PATH" cat-file -p "$commit"
    fi
done
```



### 5. Git Notes — add after plumbing commands:

**Extraction Approach:**
```bash
# List all notes (returns: note-blob commit-hash)
git notes list
# Read note content
git cat-file -p <note-blob>
```

### Why Dynamic Extraction Matters

Tests will verify that your script actually searches the Git artifacts by using repositories with uniquely fingerprinted fragments. If your script hardcodes any value or bypasses reading the actual repository, tests will fail.

### Hints

- Some artifacts may contain decoy patterns (e.g., `DECOY[1]: ...`) — ignore these
- Fragments may be embedded within larger text blocks
- The same fragment number will not appear twice
- Not all artifact types may contain fragments in every test case
- Use `2>/dev/null` to suppress Git warnings when probing objects