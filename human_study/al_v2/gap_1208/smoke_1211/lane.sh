#!/bin/bash
# Platform smoke test 2026-12-11: one NEW design (smoke_A = p901 at 0.8 mm, p902 at 0.5 mm) through the round-2 recipe, end to end.
# Commands = the lane form printed by scripts/5_compute/h63_new_design_runner.py (pilot_smokeG/smoke_A_runner_report.json).
# Restart-safe: a finished stage leaves <pid>_<stage>.done here and is skipped; h18 never reruns a finished run dir, h51 skips windows with a done marker.
# Not a verdict source: the sets pilot_smokeG / pilot_smokeGrN are in no list of the verdict chain.
# usage: lane.sh <gpu> <pid>      start: tmux new -d -s biocage_smoke_<pid> "bash human_study/al_v2/gap_1208/smoke_1211/lane.sh <gpu> <pid>"
cd "$(dirname "$0")/../../../.." || exit 1
G=$1; p=$2; A=human_study/al_v2; L=$A/gap_1208/smoke_1211; C=6
stamp() { date '+%m-%d %H:%M'; }
exec >> $L/lane_$p.log 2>&1
echo "$(stamp) lane start gpu $G $p"
if [ ! -f $L/${p}_insertion.done ]; then
  if ! ls $A/pilot_smokeG/${p}_gpu*/resources.json > /dev/null 2>&1; then
    bash scripts/5_compute/wait_quota.sh $C
    until BIOCAGE_STICK_MEMORY=1 BIOCAGE_FEBIO=$PWD/third_party/FEBio/cbuild_fric/bin/febio4 python scripts/5_compute/h18_run_gpu_case.py $G $A/pilot_smokeG/$p $C; [ $? -ne 3 ]; do sleep 600; bash scripts/5_compute/wait_quota.sh $C; done
  fi
  echo "insertion $(stamp) $(cat $A/pilot_smokeG/${p}_gpu*/resources.json 2>/dev/null | tr -d '\n ')" > $L/${p}_insertion.tmp && mv $L/${p}_insertion.tmp $L/${p}_insertion.done
  echo "$(stamp) $p insertion run ended"
fi
if [ ! -f $L/${p}_windows.done ]; then
  export H51_SRC=pilot_smokeG H51_DST=pilot_smokeGrN H51_KEYS='restart_env={"BIOCAGE_STICK_MEMORY": "1"}|window_drive_mode="rigid_relative"|window_min_residual=0.0001|window_max_ups=0'
  python scripts/5_compute/h51_relG_fallback.py build $p
  python scripts/5_compute/h51_relG_fallback.py run 2 $G $C $p:flexion $p:extension
  echo "windows $(stamp) flexion=$(cat $A/pilot_smokeGrN/$p/resources_flexion.json 2>/dev/null | tr -d '\n ') extension=$(cat $A/pilot_smokeGrN/$p/resources.json 2>/dev/null | tr -d '\n ')" > $L/${p}_windows.tmp && mv $L/${p}_windows.tmp $L/${p}_windows.done
  echo "$(stamp) $p windows ended"
fi
echo "$(stamp) LANE DONE $p"
