#!/bin/bash
# Close-out checks of the gap closure (2026-12-08 / 12-09), in order. Start in tmux:  tmux new -d -s biocage_closeout "bash human_study/al_v2/gap_1208/closeout_checks.sh"
# Each check writes closeout/<name>.log and, when it ends, closeout/<name>.done (one line: name, exit code, end time).
# A check with a .done file is skipped, so the script can be started again after an interruption and continues where it stopped.
# To repeat one check on purpose: delete its .done file. To repeat all: delete closeout/*.done and closeout/ALL_DONE.
P=$(cd "$(dirname "$0")/../../.." && pwd); E=$(dirname "$P")/biocage-evo   # project root from the script location
C=$P/human_study/al_v2/gap_1208/closeout; mkdir -p $C; cd $P || exit 1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
step() {  # step <name> <command ...>
  local n=$1; shift
  if [ -f $C/$n.done ]; then echo "$(date '+%m-%d %H:%M') skip $n ($(cat $C/$n.done))" >> $C/closeout.log; return; fi
  echo "$(date '+%m-%d %H:%M') start $n" >> $C/closeout.log
  "$@" > $C/$n.log 2>&1; local rc=$?
  echo "$n exit $rc $(date '+%m-%d %H:%M')" > $C/$n.tmp && mv $C/$n.tmp $C/$n.done
  echo "$(date '+%m-%d %H:%M') end $n exit $rc" >> $C/closeout.log
}
step stale        python3 human_study/al_v2/gap_1208/stale_list.py
step scorecard1   python3 scripts/8_audit/h33_capability_audit.py
step property     python3 -u tests/property/run.py
step ledger       python3 tests/property/ledger.py check
step qa_full      python3 scripts/8_audit/h37_qa_check.py
step status       python3 scripts/8_audit/h38_project_status.py
step scorecard2   python3 scripts/8_audit/h33_capability_audit.py
step stale_after  python3 human_study/al_v2/gap_1208/stale_list.py
step pairing_evo  bash -c "cd $E && /raid/jupyter-alz.ee09/bin/postflight --pairing; echo pairing_exit \$?"
step pairing_plat bash -c "cd $P && /raid/jupyter-alz.ee09/bin/postflight --pairing; echo pairing_exit \$?"
# ALL_DONE means "every check has run", NOT "every check passed": read the exit code in each .done file and the tail of each log.
echo "ALL_DONE $(date '+%m-%d %H:%M') $(cat $C/*.done | awk '{printf "%s=%s ", $1, $3}')" > $C/ALL_DONE
echo "$(date '+%m-%d %H:%M') ALL_DONE" >> $C/closeout.log
