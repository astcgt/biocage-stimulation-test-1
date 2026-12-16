#!/bin/bash
# Sequential timed runs for BENCH_P062 (one at a time, so they do not compete for the 32-core account quota).
# Each step leaves a .done marker and is skipped on a rerun (a stopped job resumes without repeating a finished step).
# Scheduled by gpusched (GPU job, 4 threads); the scheduler sets the visible GPU.
set -u; D=$(cd "$(dirname "$0")" && pwd); P=$(cd "$D/../.." && pwd); cd "$D"; mkdir -p runs
PY=/opt/tljh/user/bin/python3
step() { local n=$1; shift; [ -f runs/$n.done ] && { echo "skip $n"; return 0; }; bash "$P/scripts/5_compute/wait_quota.sh" 4
         echo "== $n $(date '+%F %T')"; "$@" > runs/$n.log 2>&1; local rc=$?; echo "exit $rc $(date '+%F %T')" > runs/$n.done; tail -2 runs/$n.log; }
step F1_cudss   $PY febio_run.py cudss   runs/F1_cudss 4
step G1_gpufe   env OMP_NUM_THREADS=2 $PY gpufe_run.py runs/G1_gpufe.json 0
step G2_profile env OMP_NUM_THREADS=2 $PY gpufe_run.py runs/G2_profile.json 1
step F2_pardiso $PY febio_run.py pardiso runs/F2_pardiso 4
echo ALL_DONE > runs/ALL.done
