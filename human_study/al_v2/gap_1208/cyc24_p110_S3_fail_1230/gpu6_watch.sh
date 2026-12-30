#!/bin/bash
# Evidence only, no prevention: while the lane of p094 (tmux biocage_cyc24_p094) is alive, write one line whenever the set of compute
# processes on a card that are NOT this account's FEBio changes, and whenever the card passes 34000 MiB. It computes nothing and stops nothing.
# usage: tmux new-session -d -s biocage_gpu6_watch 'bash <this file> [card] [tmux session of the lane]'      log: gpu6_watch.log beside this file
g=${1:-6}; s=${2:-biocage_cyc24_p094}; LOG="$(dirname "$(readlink -f "$0")")/gpu${g}_watch.log"; prev="start"; hi=0
echo "$(date '+%F %T') watch of GPU $g while tmux $s is alive (pid $$)" >> "$LOG"
while tmux has-session -t "=$s" 2>/dev/null; do
  cur=""
  while IFS=, read -r pid mem name; do
    pid=${pid// /}; [ -n "$pid" ] || continue
    [ "$(stat -c %u /proc/$pid 2>/dev/null)" = "$(id -u)" ] && [ "$(cat /proc/$pid/comm 2>/dev/null)" = febio4 ] && continue
    cur="$cur $pid:${mem// /}:$(stat -c %U /proc/$pid 2>/dev/null):$(basename "${name// /}")"
  done <<< "$(nvidia-smi -i $g --query-compute-apps=pid,used_memory,process_name --format=csv,noheader 2>/dev/null)"
  tot=$(nvidia-smi -i $g --query-gpu=memory.used --format=csv,noheader,nounits 2>/dev/null | tr -d ' ')
  [ "$cur" != "$prev" ] && { echo "$(date '+%F %T') other compute processes on GPU $g:${cur:- none} | card total ${tot:-?} MiB" >> "$LOG"; prev="$cur"; }
  if [ "${tot:-0}" -ge 34000 ]; then [ $hi -eq 0 ] && { echo "$(date '+%F %T') GPU $g at ${tot} MiB (34000 or more)" >> "$LOG"; hi=1; }; else hi=0; fi
  sleep 20
done
echo "$(date '+%F %T') tmux $s is gone: watch ended" >> "$LOG"
