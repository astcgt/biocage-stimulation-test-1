#!/bin/bash
# Start a program of the project only after its placeholder in the shared account scheduler (gpusched) is RUNNING.
# Why (2026-12-23, D-20261223-83): `gpusched add` may leave the placeholder in the queue when the account is full; a program started at
# once then runs over the 32-thread quota. This wrapper makes the order a property of the start, not of the person who starts.
# usage (from the repository root):
#   bash scripts/5_compute/run_after_hold.sh <tmux session> <threads> <log file> '<command line>'
# What it does: (1) refuses when the tmux session exists; (2) starts the tmux session, which WAITS; (3) registers the placeholder
# hold_<session> (gpusched_hold.sh: it lives as long as the tmux session); (4) the session starts the command when `gpusched status`
# shows the placeholder as running, with the thread variables set to <threads>; (5) the last log line is
#   RUN_AFTER_HOLD DONE rc <n> <time>     -> the done-marker; a session that restarts reads it instead of running the step again.
# The command line is kept in <log file>.cmd (what ran is on record). The command is run ONCE; there is no retry.
set -u
if [ "${1:-}" = "--inner" ]; then
  s=$2; n=$3; L=$4
  echo "$(date '+%F %T') waiting for the placeholder hold_$s ($n threads)" >> "$L"
  until gpusched status 2>/dev/null | grep "hold_$s " | grep -q "存活"; do sleep 20; done
  echo "$(date '+%F %T') placeholder running: start: $(cat "$L.cmd")" >> "$L"
  OMP_NUM_THREADS=$n OPENBLAS_NUM_THREADS=$n MKL_NUM_THREADS=$n bash "$L.cmd" >> "$L" 2>&1
  echo "RUN_AFTER_HOLD DONE rc $? $(date '+%F %T')" >> "$L"
  exit 0
fi
[ $# -eq 4 ] || { echo "usage: run_after_hold.sh <tmux session> <threads> <log file> '<command line>'"; exit 2; }
s=$1; n=$2; L=$3; cmd=$4
case "$n" in ''|*[!0-9]*) echo "threads must be a whole number"; exit 2;; esac
[ -f scripts/5_compute/gpusched_hold.sh ] || { echo "run from the repository root"; exit 2; }
tmux has-session -t "=$s" 2>/dev/null && { echo "tmux session $s exists: refused"; exit 3; }
[ -f "$L" ] && grep -q "RUN_AFTER_HOLD DONE" "$L" && { echo "$L already carries a done-marker: refused (a finished step is not run again; use a new log name for a new step)"; exit 3; }
printf '%s\n' "$cmd" > "$L.cmd"
tmux new-session -d -s "$s" "bash scripts/5_compute/run_after_hold.sh --inner '$s' '$n' '$L'"
gpusched add --res cpu --threads "$n" --ram 64 --project biocage --name "hold_$s" --cmd "bash scripts/5_compute/gpusched_hold.sh $s" | tail -1
