#!/bin/bash
set -e

# Wrapper script for 'harbor run' that automatically generates and increments job names
# to avoid overwriting existing output files.
#
# Usage: ./scripts_bash/harbor-run-auto-increment.sh [harbor run arguments...]
# Example: ./scripts_bash/harbor-run-auto-increment.sh -a terminus-2 -m openai/@openai-tbench/gpt-5 -p harbor_tasks/escape-room-undersea-lab
# Example: ./scripts_bash/harbor-run-auto-increment.sh --agent terminus-2 --model openai/@openai-tbench/gpt-5 --path harbor_tasks/escape-room-undersea-lab
#
# The script will:
# 1. Extract agent, model, and path from arguments
# 2. Generate a job name like: {agent}-{model-short}-{task-name}
# 3. Check for existing job directories and find the next available number
# 4. Add --job-name to the command with the incremented name
# 5. Pass all arguments to 'uv run harbor run'

JOBS_DIR="${JOBS_DIR:-jobs}"

# Parse arguments to extract agent, model, path, and job-name
AGENT=""
MODEL=""
PATH_ARG=""
JOB_NAME=""
ARGS=("$@")

# Helper function to get model short name
get_model_short() {
    local model="$1"
    # Extract the last meaningful part of the model name
    # e.g., "openai/@openai-tbench/gpt-5" -> "gpt-5"
    # e.g., "openai/@anthropic-tbench/claude-sonnet-4-5-20250929" -> "claude-sonnet-4-5"
    if [[ "$model" =~ /([^/]+)$ ]]; then
        local last_part="${BASH_REMATCH[1]}"
        # Remove version/date suffixes like "-20250929" or "-20250514"
        # Pattern: dash followed by 8 digits at the end
        if [[ "$last_part" =~ ^(.+)-[0-9]{8}$ ]]; then
            echo "${BASH_REMATCH[1]}"
        else
            echo "$last_part"
        fi
    else
        # Fallback: use the model name as-is, but sanitize
        echo "$model" | sed 's/[^a-zA-Z0-9-]/-/g' | tr '[:upper:]' '[:lower:]'
    fi
}

# Helper function to get task name from path
get_task_name() {
    local path="$1"
    # Extract task name from path like "harbor_tasks/escape-room-undersea-lab" -> "escape-room-undersea-lab"
    if [[ "$path" =~ /([^/]+)$ ]]; then
        echo "${BASH_REMATCH[1]}"
    else
        echo "$path"
    fi
}

# Parse arguments
i=0
while [[ $i -lt ${#ARGS[@]} ]]; do
    arg="${ARGS[i]}"
    case "$arg" in
        -a|--agent)
            if [[ $((i + 1)) -lt ${#ARGS[@]} ]]; then
                AGENT="${ARGS[i+1]}"
                i=$((i + 2))
            else
                echo "Error: $arg requires a value" >&2
                exit 1
            fi
            ;;
        -m|--model)
            if [[ $((i + 1)) -lt ${#ARGS[@]} ]]; then
                MODEL="${ARGS[i+1]}"
                i=$((i + 2))
            else
                echo "Error: $arg requires a value" >&2
                exit 1
            fi
            ;;
        -p|--path)
            if [[ $((i + 1)) -lt ${#ARGS[@]} ]]; then
                PATH_ARG="${ARGS[i+1]}"
                i=$((i + 2))
            else
                echo "Error: $arg requires a value" >&2
                exit 1
            fi
            ;;
        --job-name)
            if [[ $((i + 1)) -lt ${#ARGS[@]} ]]; then
                JOB_NAME="${ARGS[i+1]}"
                i=$((i + 2))
            else
                echo "Error: $arg requires a value" >&2
                exit 1
            fi
            ;;
        *)
            i=$((i + 1))
            ;;
    esac
done

# If --job-name was explicitly provided, use it (with incrementing)
# Otherwise, generate one from agent, model, and path
if [[ -z "$JOB_NAME" ]]; then
    if [[ -z "$AGENT" ]] || [[ -z "$PATH_ARG" ]]; then
        echo "Error: Either --job-name must be provided, or both --agent/-a and --path/-p are required" >&2
        exit 1
    fi
    
    # Generate job name: {agent}-{model-short}-{task-name}
    TASK_NAME=$(get_task_name "$PATH_ARG")
    
    if [[ -n "$MODEL" ]]; then
        MODEL_SHORT=$(get_model_short "$MODEL")
        JOB_NAME="${AGENT}-${MODEL_SHORT}-${TASK_NAME}"
    else
        JOB_NAME="${AGENT}-${TASK_NAME}"
    fi
    
    # Sanitize job name (replace invalid characters)
    JOB_NAME=$(echo "$JOB_NAME" | sed 's/[^a-zA-Z0-9-]/-/g' | sed 's/--*/-/g' | sed 's/^-\|-$//g')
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
# If --job-name was already in args, replace it; otherwise add it
FINAL_ARGS=()
i=0
JOB_NAME_ADDED=false

while [[ $i -lt ${#ARGS[@]} ]]; do
    arg="${ARGS[i]}"
    case "$arg" in
        --job-name)
            FINAL_ARGS+=("--job-name" "$NEW_JOB_NAME")
            i=$((i + 2))  # Skip both --job-name and its value
            JOB_NAME_ADDED=true
            ;;
        *)
            FINAL_ARGS+=("$arg")
            i=$((i + 1))
            ;;
    esac
done

# If --job-name wasn't in the original args, add it at the end
if [[ "$JOB_NAME_ADDED" == "false" ]]; then
    FINAL_ARGS+=("--job-name" "$NEW_JOB_NAME")
fi

# Execute the harbor run command
exec uv run harbor run "${FINAL_ARGS[@]}"

