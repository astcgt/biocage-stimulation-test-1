#!/bin/bash
# Gap lane of 2026-12-08 (capability rows DIV-03 and NUM-16; DECISIONS 2026-12-08 09:5x and 10:4x). Two threads, behind wait_quota.sh,
# so it does not take a slot of the 8-cycle campaign. Restart-safe: a finished stage is skipped.
#   1 pilot  p104 extension window, mu 0.3, window step 0.005   pre-registration ../biocage-evo/results/method/fric/MU03_DT_PILOT_PREREGISTRATION.md
#   2 mesh   p052, p060 fine through-thickness mesh, printed layer kept   pre-registration ../biocage-evo/results/method/numconv/NUM16_LAYERFIX_PREREGISTRATION.md
# Log: human_study/al_v2/gap_1208/lane.log ("GAP_LANE_DONE" at the end).   usage: gap_lane.sh <gpu> [cores=2]
cd /raid/jupyter-alz.ee09/projects/claude-work/biocage_simulation_test_oct2026
G=$1; C=${2:-2}; A=human_study/al_v2; E=../biocage-evo; stamp() { date '+%m-%d %H:%M'; }
# ---- 1 pilot
D=$A/pilot_mu03Grdt/p104
if [ ! -f $D/resources.json ]; then
  [ -d $D ] || python scripts/5_compute/h47_restart_pilot.py build $D $A/pilot_mu03G/p104_gpu3 'window_drive_mode="rigid_relative"' 'window_dt=0.005' || { echo "$(stamp) pilot build failed"; }
  if grep -q '"ok": true' $D/preflight.json 2>/dev/null; then
    for i in 1 2 3 4 5 6; do bash scripts/5_compute/wait_quota.sh $C; python scripts/5_compute/h47_restart_pilot.py run $D $G $C extension; [ -f $D/resources.json ] && break; sleep 300; done
  fi
fi
echo "$(stamp) pilot stage ended"
[ -f $D/w_extension/case.log ] && (cd $E && python ops/pilot_window_read.py ../biocage_simulation_test_oct2026/$D/w_extension extension results/method/fric/mu03_dt_pilot_p104_read.json > /dev/null 2>> ../biocage_simulation_test_oct2026/$A/gap_1208/lane.err; echo "$(stamp) pilot read exit $?")
# ---- 2 mesh check
[ -d $A/numconv_hz01/layerfix/p060 ] || python $A/numconv_hz01/build16c.py z p052 p060
for p in p052 p060; do
  d=$A/numconv_hz01/layerfix/$p
  [ -f $d/preflight.json ] || { echo "$(stamp) $p no preflight, skipped"; continue; }
  ls ${d}_gpu*/case.log >/dev/null 2>&1 && grep -q "T E R M I N A T I O N" ${d}_gpu*/case.log && { echo "$(stamp) $p already ended"; continue; }
  bash scripts/5_compute/wait_quota.sh $C
  until python scripts/5_compute/h18_run_gpu_case.py $G $d $C; [ $? -ne 3 ]; do sleep 600; bash scripts/5_compute/wait_quota.sh $C; done
  echo "$(stamp) $p fine-mesh run ended"
done
(cd $E && python ops/num16_multi.py > results/method/numconv/num16_multi_1208.log 2>&1; echo "$(stamp) num16_multi exit $?")
echo "$(stamp) GAP_LANE_DONE"
