#!/bin/bash
# SPD-03, third archive batch: the sets that finished on 2026-12-08 and the old small test sets still on /raid.
# Safe to start again: h36 skips a set that is already a link; the end marker is written once.
P=$(cd "$(dirname "$0")/../../.." && pwd)
cd $P || exit 1
grep -q ARCHIVE_BATCH3_DONE human_study/nas_archive.log && { echo "already done"; exit 0; }
bash scripts/5_compute/h36_nas_archive.sh pilot_mu03Grdt facet_test lb_test physio_rot_r2_p001try physio_test diag >> human_study/al_v2/gap_1208/closeout/archive_batch3.log 2>&1
echo "ARCHIVE_BATCH3_DONE $(date '+%m-%d %H:%M')" >> human_study/nas_archive.log
