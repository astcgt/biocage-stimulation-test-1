#!/bin/bash
# Event watcher of the project lanes. It runs in its own tmux session, so it survives the end of a work session (2026-12-23: four watchers
# that lived in a work session's shell ended with it and 4 hours went unwatched).
# usage (from the repository root):   tmux new-session -d -s biocage_events 'bash scripts/5_compute/lane_events.sh'
# Spec file  human_study/al_v2/gap_1208/events_spec.tsv , read again every cycle (add a line while it runs):
#   <event name><TAB><bash test: exit 0 = the event has happened>
# Each event is written ONCE to human_study/al_v2/gap_1208/events.log ("<time> EVENT <name>"), with the marker events/<name>.done.
# Built in: every placeholder of project biocage that the shared scheduler records as ended with a status other than ok
#   -> "<time> EVENT gpusched_not_ok <name> <status>" (once per scheduler id).
# The watcher starts nothing and stops nothing. A work session waits on events.log; after a restart it reads the file.
G=human_study/al_v2/gap_1208; SPEC=$G/events_spec.tsv; LOG=$G/events.log; M=$G/events; mkdir -p $M
[ -d "$G" ] || { echo "run from the repository root"; exit 2; }
DONE=$HOME/.local/state/gpusched/done.jsonl; T0=$(date +%s)
echo "$(date '+%F %T') WATCHER START" >> $LOG
while true; do
  if [ -f $SPEC ]; then
    while IFS=$'\t' read -r name test; do
      case "$name" in ''|\#*) continue;; esac
      [ -f "$M/$name.done" ] && continue
      if bash -c "$test" > /dev/null 2>&1; then echo "$(date '+%F %T') EVENT $name" >> $LOG; touch "$M/$name.done"; fi
    done < $SPEC
  fi
  if [ -f "$DONE" ]; then
    python3 - "$DONE" "$T0" "$M" <<'PY' >> $LOG 2>/dev/null
import json, sys, os, time
done, t0, m = sys.argv[1], float(sys.argv[2]), sys.argv[3]
for line in open(done, errors='ignore'):
    try: r = json.loads(line)
    except ValueError: continue
    if r.get('project') != 'biocage' or r.get('status') == 'ok': continue
    try: fin = float(r.get('finished') or 0)
    except (TypeError, ValueError): fin = time.time()
    mark = os.path.join(m, 'gpusched_' + str(r.get('id')) + '.done')
    if fin >= t0 and not os.path.exists(mark):
        print(time.strftime('%Y-%m-%d %H:%M:%S'), 'EVENT gpusched_not_ok', r.get('name'), r.get('status')); open(mark, 'w').close()
PY
  fi
  sleep 60
done
