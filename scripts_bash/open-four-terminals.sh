#!/bin/bash
# Opens 4 bash terminals in a 2x2 tmux layout:
#   +------------------+------------------+
#   |       1          |        2         |
#   +------------------+------------------+
#   |       3          |        4         |
#   +------------------+------------------+
#
# Use for: 1-2 Ruff & LLMaJ, 3-4 Oracle & Zip
#
# Switch panes: Ctrl+b, then arrow keys (or h/j/k/l)
#
# Usage: ./scripts_bash/open-four-terminals.sh

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Find next available session number so we don't clobber existing ones
N=1
while tmux has-session -t "tb-four-$N" 2>/dev/null; do
  N=$((N + 1))
done
SESSION_NAME="tb-four-$N"

# Note: we intentionally do NOT auto-activate .venv in any pane.
# The repo's local `stb` shim shadows the real `stb` from `uv tool install`,
# breaking `stb harbor`, `stb keys`, `stb submissions`, etc. If a specific
# pane needs the venv, run `source .venv/bin/activate` manually in that pane.

tmux new-session -d -s "$SESSION_NAME" -c "$REPO_ROOT" "clear; exec bash"
tmux set-option -t "$SESSION_NAME" mouse on
tmux set-option -t "$SESSION_NAME" pane-border-status top
tmux set-option -t "$SESSION_NAME" pane-border-format "#{pane_index} #{pane_title}"

tmux split-window -h -t "$SESSION_NAME" -c "$REPO_ROOT" "clear; exec bash"
tmux select-pane -t "$SESSION_NAME:0.0"
tmux split-window -v -t "$SESSION_NAME" -c "$REPO_ROOT" "clear; exec bash"
tmux select-pane -t "$SESSION_NAME:0.1"
tmux split-window -v -t "$SESSION_NAME" -c "$REPO_ROOT" "clear; exec bash"

tmux select-layout -t "$SESSION_NAME" tiled

# Set pane titles. Tmux creation order: 0=top-left, 1=top-right, 2=bottom-left, 3=bottom-right
tmux select-pane -T "Oracle" -t "$SESSION_NAME:0.0"
tmux select-pane -T "Ruff" -t "$SESSION_NAME:0.1"
tmux select-pane -T "LLMaJ" -t "$SESSION_NAME:0.2"
tmux select-pane -T "Zip" -t "$SESSION_NAME:0.3"

tmux select-pane -t "$SESSION_NAME:0.0"
tmux display-message -t "$SESSION_NAME" "Switch panes: Ctrl+b, then arrow keys"

tmux attach-session -t "$SESSION_NAME" 2>/dev/null || echo "Session '$SESSION_NAME' created. Attach with: tmux attach -t $SESSION_NAME"
