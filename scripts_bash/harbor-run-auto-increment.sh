#!/bin/bash
set -e

# Wrapper script for 'harbor run' that automatically increments job names
# to avoid overwriting existing output files.
#
# Usage: ./scripts_bash/harbor-run-auto-increment.sh [harbor run arguments...]
# Example: ./scripts_bash/harbor-run-auto-increment.sh --agent oracle --path harbor_tasks/escape-room --job-name oracle-escape-room
#
# If --job-name is provided, this script will:
# 1. Check for existing job directories with that name (or with numeric suffixes)
# 2. Find the highest numeric suffix
# 3. Increment it and use the new job name
# 4. Pass all arguments to 'uv run harbor run' with the updated job name

JOBS_DIR="${JOBS_DIR:-jobs}"

# Parse arguments to find --job-name
# We need to preserve all arguments but extract and modify --job-name
JOB_NAME=""
ARGS=("$@")

# Find --job-name in arguments
for i in "${!ARGS[@]}"; do
    if [[ "${ARGS[i]}" == "--job-name" ]]; then
        if [[ $((i + 1)) -lt ${#ARGS[@]} ]]; then
            JOB_NAME="${ARGS[i+1]}"
        else
            echo "Error: --job-name requires a value" >&2
            exit 1
        fi
        break
    fi
done

# If no --job-name was provided, just pass through all arguments
if [[ -z "$JOB_NAME" ]]; then
    exec uv run harbor run "${ARGS[@]}"
fi

# Find the next available job name with incrementing ID
find_next_job_name() {
    local base_name="$1"
    local max_num=-1
    
    # Check if base name exists (no suffix) - treat as 0
    if [[ -d "$JOBS_DIR/$base_name" ]]; then
        max_num=0
    fi
    
    # Find all directories matching the pattern base_name + number
    # Use nullglob to handle case where no matches exist
    shopt -s nullglob
    for dir in "$JOBS_DIR"/"$base_name"[0-9]*; do
        if [[ -d "$dir" ]]; then
            # Extract the numeric suffix
            local dirname=$(basename "$dir")
            local suffix="${dirname#$base_name}"
            # Extract only the leading digits
            local num="${suffix%%[^0-9]*}"
            if [[ -n "$num" ]] && [[ "$num" =~ ^[0-9]+$ ]]; then
                if [[ "$num" -gt "$max_num" ]]; then
                    max_num="$num"
                fi
            fi
        fi
    done
    shopt -u nullglob
    
    # Return the next number (if max_num is -1, no matches found, return 1)
    # If max_num is 0 or higher, return max_num + 1
    if [[ $max_num -eq -1 ]]; then
        echo 1
    else
        echo $((max_num + 1))
    fi
}

# Get the next job number
NEXT_NUM=$(find_next_job_name "$JOB_NAME")

# Construct the new job name (always append the number)
NEW_JOB_NAME="${JOB_NAME}${NEXT_NUM}"

echo "Using job name: $NEW_JOB_NAME (next available after checking existing jobs)"

# Reconstruct arguments with the new job name
FINAL_ARGS=()
i=0
while [[ $i -lt ${#ARGS[@]} ]]; do
    if [[ "${ARGS[i]}" == "--job-name" ]]; then
        FINAL_ARGS+=("--job-name" "$NEW_JOB_NAME")
        i=$((i + 2))  # Skip both --job-name and its value
    else
        FINAL_ARGS+=("${ARGS[i]}")
        i=$((i + 1))
    fi
done

# Execute the harbor run command
exec uv run harbor run "${FINAL_ARGS[@]}"

