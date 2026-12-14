#!/bin/bash
# Timing benchmark (not a result, nothing is read from the output but the solver's own time lines): one finished tied window of the coverage set is run again
# from its insertion checkpoint with 1, 2 and 4 threads, one after the other, in a scratch copy outside al_v2. Same solver, plug-in and restart file as the lane run.
# The scratch copies stay in the temporary folder (session scratch space; it is cleared by the system).
# usage: core_bench.sh <run dir under human_study/al_v2, e.g. tied_cov_split/p000_gpu5> <window, e.g. LB_right> <gpu> [threads list="4 2 1"]
#        -> human_study/al_v2/gap_1208/speed_1213/core_bench_<design dir>_<window>.txt
P=/raid/jupyter-alz.ee09/projects/claude-work/biocage_simulation_test_oct2026; SRC=$P/human_study/al_v2/$1; W=$2; G=$3; TH=${4:-"4 2 1"}
OUT=$P/human_study/al_v2/gap_1208/speed_1213/core_bench_$(basename $1)_$W.txt; T=${BENCH_TMP:-${TMPDIR:-/tmp}/core_bench}/$(basename $1)_$W
[ -f $SRC/case.dmp ] && [ -f $SRC/w_$W/restart.feb ] || { echo "no checkpoint or restart file in $SRC"; exit 1; }
for n in $TH; do
  d=$T/t$n; mkdir -p $d/w_$W; cp $SRC/case.dmp $d/; cp $SRC/w_$W/restart.feb $SRC/case.xplt $d/w_$W/   # 2026-12-14: the restart reopens the plot file (as h31 does)
  bash $P/scripts/5_compute/wait_quota.sh $n
  ( cd $d/w_$W && LD_LIBRARY_PATH=$P/third_party/mkl/lib:$P/third_party/cuda/lib KMP_STACKSIZE=1G OMP_STACKSIZE=1G CUDA_VISIBLE_DEVICES=$G OMP_NUM_THREADS=$n MKL_NUM_THREADS=$n prlimit --stack=unlimited $P/third_party/FEBio/cbuild/bin/febio4 -r restart.feb -o case.log -silent -output_negative_jacobians=50 -cnf $P/febio_cudss/febio_cudss.xml > /dev/null 2>&1 )
  echo "threads $n | $(grep -a 'N O R M A L\|E R R O R' $d/w_$W/case.log | head -1 | tr -s ' ') | $(grep -a 'Total elapsed time\|time in linear solver\|evaluating stiffness\|evaluating residual\|reforming stiffness' $d/w_$W/case.log | tr -s ' \t' ' ' | tr '\n' ';')" >> $OUT
done
echo "BENCH DONE $(date '+%m-%d %H:%M')" >> $OUT
