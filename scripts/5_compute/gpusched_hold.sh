#!/bin/bash
# Placeholder for the shared account scheduler (gpusched): holds the declared threads in its ledger while a BIOCAGE lane (a tmux session) is alive.
# Why (PI 2026-12-23): the lanes start FEBio through h18 / h47 with wait_quota.sh, outside gpusched, so its ledger showed 0 of 32 threads reserved
# while 28 ran; another project could then be admitted and put the account over the 32-core quota. This job does no computing: it sleeps until the
# tmux session is gone. One hold per lane, threads = the lane's FEBio threads, started when the lane starts:
#   gpusched add --res cpu --threads <N> --ram 64 --project biocage --name hold_<session> --cmd 'bash scripts/5_compute/gpusched_hold.sh <session>'
# Temporary bridge until the lanes themselves are queued through gpusched (account rules, section "biocage 的過渡").
s=$1; [ -n "$s" ] || { echo "usage: gpusched_hold.sh <tmux session>"; exit 2; }
echo "$(date '+%F %T') hold for tmux session $s"
while tmux has-session -t "=$s" 2>/dev/null; do sleep 60; done
echo "$(date '+%F %T') session $s is gone: hold released"
