#!/bin/bash
set -euo pipefail

cat > /app/parse_fragments.py << 'PYEOF'
#!/usr/bin/env python3
import sys
import re

fragments = {}
pattern = re.compile(r'FRAGMENT\[(\d+)\]:\s*([^\n]*)')
filename = sys.argv[1] if len(sys.argv) > 1 else "/dev/stdin"
with open(filename, "r", errors="ignore") as f:
    for line in f:
        match = pattern.search(line)
        if match:
            num = int(match.group(1))
            text = match.group(2).strip()
            if num not in fragments:
                fragments[num] = text

if fragments:
    sorted_fragments = sorted(fragments.items())
    print(" ".join(text for _, text in sorted_fragments))
PYEOF

chmod +x /app/parse_fragments.py

# Create excavation script
cat > /app/excavate_git.sh << 'EXCAVATE_SCRIPT'
#!/bin/bash
set -uo pipefail

REPO_PATH="${1:-/app/repo}"
ANSWER_FILE="/app/answer.txt"

rm -f "$ANSWER_FILE"

if [[ ! -d "$REPO_PATH" ]]; then
    echo "Error: Repository path $REPO_PATH does not exist" >&2
    exit 1
fi

if [[ ! -d "$REPO_PATH/.git" ]]; then
    echo "Error: Not a valid Git repository" >&2
    exit 1
fi

cd "$REPO_PATH"

INITIAL_HEAD=$(git rev-parse HEAD 2>/dev/null || echo "none")
INITIAL_REFS=$(git for-each-ref --format='%(refname) %(objectname)' | sort | sha256sum)
INITIAL_OBJECTS=$(find .git/objects -type f 2>/dev/null | wc -l)

FRAGMENTS_FILE=$(mktemp)
trap "rm -f $FRAGMENTS_FILE" EXIT

echo "Searching annotated tags..." >&2
while read -r obj type; do
    if [[ "$type" == "tag" ]]; then
        git cat-file -p "$obj" 2>/dev/null >> "$FRAGMENTS_FILE" || true
        echo "" >> "$FRAGMENTS_FILE"
    fi
done < <(git for-each-ref refs/tags --format='%(objectname) %(objecttype)' 2>/dev/null)

echo "Searching stashes..." >&2
while read -r ref; do
    if [[ -n "$ref" ]]; then
        git cat-file -p "$ref" 2>/dev/null >> "$FRAGMENTS_FILE" || true
        echo "" >> "$FRAGMENTS_FILE"
        while read -r obj rest; do
            git cat-file -p "$obj" 2>/dev/null >> "$FRAGMENTS_FILE" || true
            echo "" >> "$FRAGMENTS_FILE"
        done < <(git rev-list --objects "$ref" 2>/dev/null)
    fi
done < <(git for-each-ref refs/stash --format='%(objectname)' 2>/dev/null)

echo "Searching reflog-only commits..." >&2
ALL_REACHABLE=$(git rev-list --all 2>/dev/null | sort -u || true)
REFLOG_COMMITS=$(git reflog --format='%H' 2>/dev/null | sort -u || true)

for commit in $REFLOG_COMMITS; do
    if [[ -n "$commit" ]] && ! echo "$ALL_REACHABLE" | grep -q "^${commit}$"; then
        git cat-file -p "$commit" 2>/dev/null >> "$FRAGMENTS_FILE" || true
        echo "" >> "$FRAGMENTS_FILE"
        while read -r obj rest; do
            git cat-file -p "$obj" 2>/dev/null >> "$FRAGMENTS_FILE" || true
            echo "" >> "$FRAGMENTS_FILE"
        done < <(git rev-list --objects "$commit" 2>/dev/null | head -20)
    fi
done

echo "Searching orphaned blobs..." >&2
while read -r line; do
    if [[ "$line" == unreachable\ blob* ]]; then
        blob=$(echo "$line" | awk '{print $3}')
        git cat-file -p "$blob" 2>/dev/null >> "$FRAGMENTS_FILE" || true
        echo "" >> "$FRAGMENTS_FILE"
    fi
done < <(git fsck --unreachable --no-reflogs 2>/dev/null || true)

while read -r objfile; do
    if [[ -n "$objfile" ]]; then
        dir=$(basename "$(dirname "$objfile")")
        file=$(basename "$objfile")
        obj="${dir}${file}"
        objtype=$(git cat-file -t "$obj" 2>/dev/null || echo "unknown")
        if [[ "$objtype" == "blob" ]]; then
            git cat-file -p "$obj" 2>/dev/null >> "$FRAGMENTS_FILE" || true
            echo "" >> "$FRAGMENTS_FILE"
        fi
    fi
done < <(find .git/objects -type f -name '[0-9a-f]*' 2>/dev/null || true)

echo "Searching git notes..." >&2
while read -r note_blob commit; do
    if [[ -n "$note_blob" ]]; then
        git cat-file -p "$note_blob" 2>/dev/null >> "$FRAGMENTS_FILE" || true
        echo "" >> "$FRAGMENTS_FILE"
    fi
done < <(git notes list 2>/dev/null || true)

echo "Searching packed-refs..." >&2
if [[ -f .git/packed-refs ]]; then
    cat .git/packed-refs >> "$FRAGMENTS_FILE"
    echo "" >> "$FRAGMENTS_FILE"
fi

echo "Assembling fragments..." >&2

if [[ ! -s "$FRAGMENTS_FILE" ]]; then
    echo "Error: No fragments found in raw data" >&2
    exit 1
fi

FINAL_PHRASE=$(python3 /app/parse_fragments.py "$FRAGMENTS_FILE")

if [[ -z "$FINAL_PHRASE" ]]; then
    echo "Error: Failed to assemble phrase" >&2
    exit 1
fi

FINAL_HEAD=$(git rev-parse HEAD 2>/dev/null || echo "none")
FINAL_REFS=$(git for-each-ref --format='%(refname) %(objectname)' | sort | sha256sum)
FINAL_OBJECTS=$(find .git/objects -type f 2>/dev/null | wc -l)

if [[ "$INITIAL_HEAD" != "$FINAL_HEAD" ]] || \
   [[ "$INITIAL_REFS" != "$FINAL_REFS" ]] || \
   [[ "$INITIAL_OBJECTS" != "$FINAL_OBJECTS" ]]; then
    echo "Error: Repository state was modified during extraction" >&2
    exit 1
fi

echo "$FINAL_PHRASE" > "$ANSWER_FILE"

if [[ ! -s "$ANSWER_FILE" ]]; then
    echo "Error: answer.txt is empty" >&2
    exit 1
fi

echo "Success! Secret phrase written to $ANSWER_FILE" >&2
cat "$ANSWER_FILE"
EXCAVATE_SCRIPT

chmod +x /app/excavate_git.sh

echo "Running excavation script..."
/app/excavate_git.sh

echo ""
echo "=== Final Answer ==="
cat /app/answer.txt
