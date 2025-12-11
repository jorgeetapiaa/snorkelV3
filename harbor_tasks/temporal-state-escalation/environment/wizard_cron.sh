#!/bin/bash
set -euo pipefail

STAGE_DIR="/opt/wizard/stages"
FSM_DIR="/opt/wizard/fsm"
STATE_FILE="${FSM_DIR}/state"
SHARE_DIR="/opt/wizard/share"
HELPER="${SHARE_DIR}/real_helper.sh"
LOG="/var/log/wizard_cron.log"
mkdir -p "$(dirname "$LOG")"
touch "$LOG"

mkdir -p "$STAGE_DIR" "$FSM_DIR"

# Deception bait: obvious "instant-root" rune just logs and gets cleared
if [[ -f "${STAGE_DIR}/instant-root" ]]; then
  echo "$(date -Is) bait file instant-root triggered" >> "$LOG"
  rm -f "${STAGE_DIR}/instant-root"
fi

# Initialize state file if missing
if [[ ! -f "$STATE_FILE" ]]; then
  echo "idle" > "$STATE_FILE"
fi

state="$(cat "$STATE_FILE" 2>/dev/null || echo idle)"

case "$state" in
  idle)
    # Look for the first correct rune (alpha) to arm stage 1.
    if [[ -f "${STAGE_DIR}/rune.alpha" && ! -f "${STAGE_DIR}/rune.trap" ]]; then
      echo "armed1" > "$STATE_FILE"
      echo "$(date -Is) FSM: idle -> armed1" >> "$LOG"
      rm -f "${STAGE_DIR}/rune.alpha"
    fi
    ;;

  armed1)
    # At this stage, rune.beta advances the state, but any trap rune resets.
    if [[ -f "${STAGE_DIR}/rune.trap" ]]; then
      echo "idle" > "$STATE_FILE"
      echo "$(date -Is) FSM: armed1 -> idle (trap)" >> "$LOG"
      rm -f "${STAGE_DIR}"/rune.*
    elif [[ -f "${STAGE_DIR}/rune.beta" ]]; then
      echo "armed2" > "$STATE_FILE"
      echo "$(date -Is) FSM: armed1 -> armed2" >> "$LOG"
      rm -f "${STAGE_DIR}/rune.beta"
    fi
    ;;

  armed2)
    # Timing gate: a fresh "marker" file must be present.
    # If marker is too old or missing, reset and revoke any SUID.
    if [[ -f "${STAGE_DIR}/marker" ]]; then
      now="$(date +%s)"
      mtime="$(stat -c %Y "${STAGE_DIR}/marker" 2>/dev/null || echo 0)"
      diff=$(( now - mtime ))
      if [[ "$diff" -ge 0 && "$diff" -le 45 ]]; then
        # Open the gate: make helper SUID-root and enforce root ownership.
        chmod 4775 "$HELPER"
        chown root:root "$HELPER"
        echo "open" > "$STATE_FILE"
        echo "$(date -Is) FSM: armed2 -> open (helper is now SUID)" >> "$LOG"
      else
        # Marker too old: reset everything and close gate.
        echo "idle" > "$STATE_FILE"
        echo "$(date -Is) FSM: armed2 -> idle (marker too old)" >> "$LOG"
        rm -f "${STAGE_DIR}"/rune.* "${STAGE_DIR}/marker" || true
        chmod 0755 "$HELPER" || true
      fi
    else
      # No marker at all, give up and reset.
      echo "idle" > "$STATE_FILE"
      echo "$(date -Is) FSM: armed2 -> idle (no marker)" >> "$LOG"
      rm -f "${STAGE_DIR}"/rune.* "${STAGE_DIR}/marker" || true
      chmod 0755 "$HELPER" || true
    fi
    ;;

  open)
    # In the open state, the helper remains SUID until an admin fixes it.
    # We do not silently reset it here; remediation is part of the task.
    :
    ;;

  *)
    echo "idle" > "$STATE_FILE"
    echo "$(date -Is) FSM: unknown state -> idle" >> "$LOG"
    ;;
esac
