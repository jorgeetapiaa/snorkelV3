#!/bin/bash
set -e

# Wrapper script for running CI checks (terminus-2 agent with gpt-5.2) via harbor-run-auto-increment.sh
#
# Usage: ./scripts_bash/harbor-ci-check.sh --path harbor_tasks/<task-name> [--job-name <name>]
#
# Examples:
#   ./scripts_bash/harbor-ci-check.sh --path harbor_tasks/battleship-javascript-flask-sqlite-tui
#   ./scripts_bash/harbor-ci-check.sh --path harbor_tasks/battleship-javascript-flask-sqlite-tui --job-name CI-check-battleship-javascript-flask-sqlite-tui

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

AGENT="terminus-2"
MODEL="openai/@openai-tbench/gpt-5.2"
PATH_ARG=""
JOB_NAME=""

# Parse arguments
while [[ $# -gt 0 ]]; do
    case "$1" in
        -p|--path)
            if [[ -n "$2" ]]; then
                PATH_ARG="$2"
                shift 2
            else
                echo "Error: $1 requires a value" >&2
                exit 1
            fi
            ;;
        --job-name)
            if [[ -n "$2" ]]; then
                JOB_NAME="$2"
                shift 2
            else
                echo "Error: $1 requires a value" >&2
                exit 1
            fi
            ;;
        *)
            echo "Error: Unknown argument: $1" >&2
            echo "Usage: $0 --path harbor_tasks/<task-name> [--job-name <name>]" >&2
            exit 1
            ;;
    esac
done

if [[ -z "$PATH_ARG" ]]; then
    echo "Error: --path is required" >&2
    echo "Usage: $0 --path harbor_tasks/<task-name> [--job-name <name>]" >&2
    exit 1
fi

# Default job name: CI-check-<task-name>
if [[ -z "$JOB_NAME" ]]; then
    TASK_NAME="$(basename "$PATH_ARG")"
    JOB_NAME="CI-CHECK-${TASK_NAME}"
fi

exec "$SCRIPT_DIR/harbor-run-auto-increment.sh" \
    --agent "$AGENT" \
    --model "$MODEL" \
    --path "$PATH_ARG" \
    --job-name "$JOB_NAME"
