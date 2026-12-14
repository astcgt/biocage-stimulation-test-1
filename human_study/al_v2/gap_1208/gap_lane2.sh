#!/bin/bash
# Gap lane 2 of 2026-12-08: second run of the p104 extension pilot (mu 0.3, window step 0.005), after the window-length fix of h30.
# Pre-registration ../biocage-evo/results/method/fric/MU03_DT_PILOT2_PREREGISTRATION.md (first run void: DECISIONS 2026-12-08 11:1x).
# Waits for lane 1 ("GAP_LANE_DONE" in lane.log), so the account stays inside its 32 threads. One run; one more start is allowed after an
# outside interruption (file attempts). Machine-time limit 12 h (file time_limit_hit). Log: gap_1208/lane2.log ("GAP_LANE2_DONE" at the end).
# usage: gap_lane2.sh <gpu> [cores=2]
cd /raid/jupyter-alz.ee09/projects/claude-work/biocage_simulation_test_oct2026
G=$1; C=${2:-2}; A=human_study/al_v2; E=../biocage-evo; D=$A/pilot_mu03Grdt/p104; stamp() { date '+%m-%d %H:%M'; }
until grep -qF "GAP_LANE_DONE" $A/gap_1208/lane.log; do sleep 120; done
if [ ! -f $D/resources.json ] && [ ! -f $D/time_limit_hit ]; then
  n=$(cat $D/attempts 2>/dev/null || echo 0)
  if [ "$n" -ge 2 ]; then echo "$(stamp) pilot2: two starts used, no third start"
  elif ! grep -q '"ok": true' $D/preflight.json 2>/dev/null; then echo "$(stamp) pilot2: preflight not ok, not run"
  elif ! grep -q '<time_steps>100</time_steps><step_size>0.005</step_size>' $D/w_extension/restart.feb; then echo "$(stamp) pilot2: build gate failed (window is not 100 steps of 0.005), not run"
  else
    echo $((n + 1)) > $D/attempts; bash scripts/5_compute/wait_quota.sh $C; echo "$(stamp) pilot2 start $((n + 1))"
    ( sleep 43200; [ -f $D/resources.json ] || { date '+%F %T' > $D/time_limit_hit; bash scripts/5_compute/kill_febio.sh $D/w_extension; } ) & WP=$!
    python scripts/5_compute/h47_restart_pilot.py run $D $G $C extension
    kill $WP 2>/dev/null
  fi
fi
echo "$(stamp) pilot2 stage ended"
[ -f $D/w_extension/case.log ] && (cd $E && python ops/pilot_window_read.py ../biocage_simulation_test_oct2026/$D/w_extension extension results/method/fric/mu03_dt_pilot2_p104_read.json > /dev/null 2>> ../biocage_simulation_test_oct2026/$A/gap_1208/lane2.err; echo "$(stamp) pilot2 read exit $?")
echo "$(stamp) GAP_LANE2_DONE"
