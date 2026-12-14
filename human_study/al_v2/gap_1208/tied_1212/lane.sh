#!/bin/bash
# Tied-stage smoke run 2026-12-12 (criterion: SMOKE_TIED_CRITERION.md, written before launch). Restart-safe: a finished stage leaves
# <pid>_<stage>.done here and is skipped; h18 never reruns a finished run dir. Not a verdict source.
# usage: lane.sh <gpu> <pid>      start: tmux new -d -s biocage_tied_<pid> "bash human_study/al_v2/gap_1208/tied_1212/lane.sh <gpu> <pid>"
cd "$(dirname "$0")/../../../.." || exit 1
G=$1; p=$2; A=human_study/al_v2; L=$A/gap_1208/tied_1212; C=4
stamp() { date '+%m-%d %H:%M'; }
exec >> $L/lane_$p.log 2>&1
echo "$(stamp) lane start gpu $G $p"
run() {   # <set>
  if ! ls $1/${p}_gpu*/resources.json > /dev/null 2>&1; then
    bash scripts/5_compute/wait_quota.sh $C
    until python scripts/5_compute/h18_run_gpu_case.py $G $1/$p $C; [ $? -ne 3 ]; do sleep 600; bash scripts/5_compute/wait_quota.sh $C; done
  fi
}
if [ ! -f $L/${p}_prerun.done ]; then
  run $A/smoke_tiedP
  echo "prerun $(stamp) $(cat $A/smoke_tiedP/${p}_gpu*/resources.json 2>/dev/null | tr -d '\n ')" > $L/${p}_prerun.tmp && mv $L/${p}_prerun.tmp $L/${p}_prerun.done
  echo "$(stamp) $p prerun ended"
fi
if [ ! -f $L/${p}_split.done ]; then
  if [ ! -f $A/smoke_tiedS/$p/case.feb ]; then
    python scripts/5_compute/h63_new_design_runner.py build-tied $A/gap_1208/smoke_1211/smoke_A_$p.json --set smoke_tiedS --stage tied_split --prerun smoke_tiedP || { echo "$(stamp) $p split build REFUSED/FAILED: stop"; exit 1; }
  fi
  run $A/smoke_tiedS
  echo "split $(stamp) $(cat $A/smoke_tiedS/${p}_gpu*/resources.json 2>/dev/null | tr -d '\n ')" > $L/${p}_split.tmp && mv $L/${p}_split.tmp $L/${p}_split.done
  echo "$(stamp) $p split ended"
fi
echo "$(stamp) LANE DONE $p"
