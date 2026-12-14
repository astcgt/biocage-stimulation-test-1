#!/bin/bash
# Gap lane 3 of 2026-12-08: the 8 other process-G extension windows that are not computable at mu 0.3, with window step 0.005 (as p104).
# Pre-registration ../biocage-evo/results/method/fric/MU03_DT_EXT_PREREGISTRATION.md. Pilot directories only: the verdict chain does not read them.
# One run per window; machine-time limit 3 h per window (file time_limit_hit). 2 threads behind wait_quota.sh.
# usage: gap_lane3.sh build            (build the 8 cases, h24 check; no FEBio run)
#        gap_lane3.sh run <gpu> [cores=2]   (log gap_1208/lane3.log, "GAP_LANE3_DONE" at the end)
cd /raid/jupyter-alz.ee09/projects/claude-work/biocage_simulation_test_oct2026
A=human_study/al_v2; E=../biocage-evo; stamp() { date '+%m-%d %H:%M'; }
ORDER="p064 p082 p121 p071 p095 p116 p127 p128"      # pass-list designs first
if [ "$1" = build ]; then
  for p in $ORDER; do
    D=$A/pilot_mu03Grdt/$p; src=$(ls -d $A/pilot_mu03G/${p}_gpu* | head -1)
    [ -d $D ] || OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python scripts/5_compute/h47_restart_pilot.py build $D $src 'window_drive_mode="rigid_relative"' 'window_dt=0.005' || echo "$(stamp) $p build failed"
    grep -q '<time_steps>100</time_steps><step_size>0.005</step_size>' $D/w_extension/restart.feb 2>/dev/null && echo "$(stamp) $p build gate ok ($src)" || echo "$(stamp) $p build gate FAILED"
  done; echo "$(stamp) GAP_LANE3_BUILD_DONE"; exit 0
fi
G=$2; C=${3:-2}; mkdir -p $E/results/method/fric/mu03_dt_ext
for p in $ORDER; do
  D=$A/pilot_mu03Grdt/$p
  if [ ! -f $D/resources.json ] && [ ! -f $D/time_limit_hit ]; then
    if [ -f $D/attempts ]; then echo "$(stamp) $p: one start used, no second start"
    elif ! grep -q '"ok": true' $D/preflight.json 2>/dev/null; then echo "$(stamp) $p: preflight not ok, not run"
    elif ! grep -q '<time_steps>100</time_steps><step_size>0.005</step_size>' $D/w_extension/restart.feb; then echo "$(stamp) $p: build gate failed, not run"
    else
      echo 1 > $D/attempts; bash scripts/5_compute/wait_quota.sh $C; echo "$(stamp) $p start"
      ( sleep 10800; [ -f $D/resources.json ] || { date '+%F %T' > $D/time_limit_hit; bash scripts/5_compute/kill_febio.sh $D/w_extension; } ) & WP=$!
      python scripts/5_compute/h47_restart_pilot.py run $D $G $C extension
      kill $WP 2>/dev/null
    fi
  fi
  [ -f $D/w_extension/case.log ] && (cd $E && python ops/pilot_window_read.py ../biocage_simulation_test_oct2026/$D/w_extension extension results/method/fric/mu03_dt_ext/${p}_read.json > /dev/null 2>> ../biocage_simulation_test_oct2026/$A/gap_1208/lane3.err; echo "$(stamp) $p read exit $?")
done
(cd $E && python ops/mu03_dt_ext_summary.py > results/method/fric/mu03_dt_ext/summary.log 2>&1; echo "$(stamp) summary exit $?")
echo "$(stamp) GAP_LANE3_DONE"
