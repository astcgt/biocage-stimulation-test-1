#!/bin/bash
# fourth walk (2026-12-30): the stop program ops/arvar2_stop.sh on stand-ins, every phase. Nothing here may reach the real study or the real scheduler.
S0=<scratch>; W0=$S0/arvar_walk; W=$S0/arvar2_walk; D=/raid/jupyter-alz.ee09/projects/claude-work/biocage-evo/ops
P=/raid/jupyter-alz.ee09/projects/claude-work/biocage_simulation_test_oct2026; B=$W/bin9
export PATH=$B:$PATH
ST=biocage_arvar2_start_standin; SL=biocage_arvar2_standin; SR=biocage_arvar2_read_standin
mk() { rm -rf $W/$1 $W/st_$1; cp -r $W0/root11 $W/$1; mkdir -p $W/st_$1; R=$W/$1; export STANDIN=$W/st_$1 ARVAR_PLATFORM=$R ARVAR_STANDIN_DIV=100 ARVAR_STANDIN_SOLVER=febio4sb
  A=$R/human_study/al_v2; M=$A/gap_1208/arvar2; mkdir -p $M; for c in 1 4 6; do touch $STANDIN/busy_$c; done; for p in p094 p110; do echo "CYC24 LANE DONE $p: x" > $A/gap_1208/lane_cyc24_$p.log; done
  C=$R/scripts/5_compute
  # the REAL launcher with the scheduler calls pointed at the stand-in scheduler, the walk's environment handed to tmux, and a short look
  sed -e "s#gpusched status#$B/gpusched status#" -e "s#^gpusched add#$B/gpusched add#" -e 's#sleep 20#sleep 1#' \
      -e "s#tmux new-session -d -s \"\$s\" \"bash scripts#tmux new-session -d -s \"\$s\" \"env PATH='\$PATH' STANDIN='\$STANDIN' ARVAR_PLATFORM='\$ARVAR_PLATFORM' ARVAR_STANDIN_DIV='\$ARVAR_STANDIN_DIV' bash scripts#" $P/scripts/5_compute/run_after_hold.sh > $C/run_after_hold.sh
  n=$(grep -c "gpusched \(add\|status\)" $C/run_after_hold.sh); m=$(grep -c "$B/gpusched \(add\|status\)" $C/run_after_hold.sh)
  [ "$(grep -v '^#' $C/run_after_hold.sh | grep -c 'gpusched \(add\|status\)')" = 2 ] && [ "$(grep -v '^#' $C/run_after_hold.sh | grep -c "$B/gpusched")" = 2 ] && grep -q "env PATH=" $C/run_after_hold.sh || { echo "STAND-IN LAUNCHER NOT SAFE: walk stopped"; exit 9; }
  touch $C/gpusched_hold.sh
  sed 's/-x febio4)/-x febio4sb)/' $P/scripts/5_compute/kill_febio.sh > $C/kill_febio.sh; [ "$(diff $P/scripts/5_compute/kill_febio.sh $C/kill_febio.sh | grep -c '^>')" = 1 ] || { echo "kill_febio copy differs by more than one line: walk stopped"; exit 9; }
  python3 - $C $B <<'PY'
import sys
C, B = sys.argv[1:3]
f = C + '/standin_solver.py'; s = open(f).read(); a = "['sleep', str(life)]"; assert s.count(a) == 1
# 'deaf': a stand-in solver that does not end on SIGTERM (a copy of bash under the stand-in solver name, busy for at most 60 s)
open(f, 'w').write(s.replace(a, "(['%s/deaf/febio4sb', '-c', 'trap \"\" TERM; while [ $SECONDS -lt 60 ]; do :; done'] if os.path.exists(S + '/deaf') else ['%s/febio4sb', str(life)])" % (B, B)))
f = C + '/h47_restart_pilot.py'; s = open(f).read()
a = "if beh == 'refuse': sys.exit('no valid preflight')\n"; assert s.count(a) == 1; s = s.replace(a, a + "if beh == 'lockwait': time.sleep(8)       # the launcher waits (launch lock) before the start mark and the solver\n")
a = "os.environ.get('LANE_TAG', 'x') + '_win_' + p + '_' + w)"; assert s.count(a) == 1; s = s.replace(a, a[:-1] + ", life=(60 if beh in ('slow', 'lockwait') else 1.0))")
open(f, 'w').write(s)
PY
  cat > $R/standin_read.py <<'PY'
import os, sys, time
d = os.path.dirname(os.path.abspath(__file__)); f = d + '/arvar2.json'; S = os.environ.get('STANDIN', ''); b = open(S + '/read_beh').read().strip() if os.path.exists(S + '/read_beh') else ''
if os.path.exists(f) or os.path.exists(f + '.read_started'): sys.exit('read refused: exists')
if b == 'slow_before': time.sleep(12)
open(f + '.read_started', 'w').write('x'); open(d + '/read_calls', 'a').write('x')
if b == 'slow_after': time.sleep(30)
open(f, 'w').write('{}'); print('study verdict: stand-in')
PY
}
kills() { for s in $ST $SL $SR biocage_cyc24_p094_standin biocage_cyc24_p110_standin; do tmux kill-session -t "=$s" 2>/dev/null; done; for q in $(pgrep -u "$(id -u)" -x febio4sb); do kill $q; done; }
start() { tmux new-session -d -s $ST "env PATH='$PATH' STANDIN='$STANDIN' ARVAR_PLATFORM='$ARVAR_PLATFORM' ARVAR_STANDIN_DIV=100 bash $D/arvar2_start.sh"; }
stop() { bash $D/arvar2_stop.sh stop "$1" > $STANDIN/stop.out 2>&1; echo "   stop exit $?"; sed 's/^/     | /' $STANDIN/stop.out | cut -c1-250; }
list() { bash $D/arvar2_stop.sh list | sed 's/^/     list: /' | cut -c1-200; }
waitfor() { for _ in $(seq $(( $2 * 5 ))); do eval "$1" && return 0; sleep 0.2; done; echo "   WAITFOR TIMED OUT: $1"; return 1; }
left() { echo "   processes with the stand-in root as folder: $(for q in $(ps -u "$(id -u)" -o pid=); do c=$(readlink /proc/$q/cwd 2>/dev/null); case "$c" in "$R"|"$R"/*) echo $q;; esac; done | wc -l); sessions: $(for s in $ST $SL $SR; do tmux has-session -t "=$s" 2>/dev/null && echo $s; done | tr '\n' ' ')"; }
state() { echo "   lane log $([ -f $A/pilot_arvar2_lane.log ] && echo THERE || echo absent); ledger $([ -f $M/gpu_seconds.tsv ] && echo THERE || echo absent); start marks $(ls $A/pilot_arvarr/*/started_at_flexion $A/pilot_arvarr/*/started_at_LB_left 2>/dev/null | wc -l); end records $(ls $A/pilot_arvarr/p110/resources_flexion.json $A/pilot_arvarr/p036/resources_LB_left.json 2>/dev/null | wc -l); read calls $(cat $R/read_calls 2>/dev/null | wc -c); all.done $([ -f $M/all.done ] && echo yes || echo no); alert $([ -f $M/alert ] && echo "yes: $(head -1 $M/alert | cut -c1-90)" || echo absent)"; }
rel() { echo "2026-12-30 stand-in sentence" > $M/release_item101; }
kills; echo "WALK4 START $(date '+%F %T')"
echo "== N the starter waits (no release file): stop"
mk rN; start; sleep 3; list; stop "walk N: stop while the starter waits"; left; state
env ARVAR_PLATFORM=$R ARVAR_STANDIN_DIV=100 bash $D/arvar2_start.sh; echo "   start command after the stop: exit $? (3 = refused)"
echo "== T a second stop: the alert that is there is kept"
h=$(md5sum < $M/alert); stop "walk T: a second stop with another reason"; [ "$h" = "$(md5sum < $M/alert)" ] && echo "   alert file unchanged" || echo "   ALERT FILE CHANGED"
echo "== U the study has ended (all.done): refused"
touch $M/all.done; stop "walk U: stop after the end"; rm $M/all.done
kills
echo "== S a session of the three appears after the first look: two looks in a row are wanted"
mk rS; start; sleep 3; ( sleep 0.6; tmux new-session -d -s $SL 'sleep 30' ) & stop "walk S: a session appears during the stop"; left
kills
echo "== O the lane session waits for its placeholder (queued): stop"
mk rO; rel; start; waitfor 'tmux has-session -t "=$SL" 2>/dev/null' 30; sleep 2; list; stop "walk O: stop while the lane waits for its placeholder"; left; state
$B/gpusched admit hold_$SL; sleep 5; $B/gpusched status > /dev/null; echo "   after the scheduler admits the placeholder:"; list | grep -i "placeholder"; state
kills
echo "== P a window runs: stop"
mk rP; rel; touch $STANDIN/admit_all; echo slow > $STANDIN/win_p110_flexion; start; waitfor '[ -e $A/pilot_arvarr/p110/started_at_flexion ]' 40; sleep 2; list; stop "walk P: stop while the first window runs"; left; state
echo "== V after P the alert is removed and the starter started again: what the study does"
rm $M/alert; start; waitfor '[ -f $M/all.done ] || [ -f $M/alert ]' 60; state; echo "   lane log:"; cut -c1-170 $A/pilot_arvar2_lane.log | sed 's/^/     /'; echo "   ledger: $(tr '\n' ';' < $M/gpu_seconds.tsv)"
kills
echo "== Z a solver that does not end on SIGTERM: SIGKILL after the limit (6 s here, 600 s in the real program)"
mk rZ; rel; touch $STANDIN/admit_all $STANDIN/deaf; echo slow > $STANDIN/win_p110_flexion; start; waitfor '[ -e $A/pilot_arvarr/p110/started_at_flexion ]' 40; sleep 2; stop "walk Z: stop of a solver that does not end on SIGTERM"; left; state
kills
echo "== W a viewer holds the read program's file open (tail -f): not taken for the read"
mk rW; ( cd $R && exec tail -f $R/standin_read.py > /dev/null ) & TP=$!; sleep 1; list | grep "process"; stop "walk W: stop beside a viewer of the read program"; kill $TP
kills
echo "== Q the launcher waits before the solver (launch lock): stop in that stretch"
mk rQ; rel; touch $STANDIN/admit_all; echo lockwait > $STANDIN/win_p110_flexion; start; waitfor 'grep -q "p110 flexion start on GPU" $A/pilot_arvar2_lane.log 2>/dev/null' 40; sleep 1; echo "   start mark at the stop: $([ -e $A/pilot_arvarr/p110/started_at_flexion ] && echo there || echo absent)"; list; stop "walk Q: stop while the launcher waits before the solver"; left; state
kills
echo "== R1 the read runs, before its read marker: stop"
mk rR1; rel; touch $STANDIN/admit_all; echo slow_before > $STANDIN/read_beh; start; waitfor 'tmux has-session -t "=$SR" 2>/dev/null' 60; sleep 2; list; stop "walk R1: stop before the read marker"; left; state
rm $M/alert; start; waitfor '[ -f $M/all.done ] || [ -f $M/alert ]' 30; echo "   V1 after R1 the alert is removed and the starter started again:"; state
kills
echo "== R2 the read runs, after its read marker: stop"
mk rR2; rel; touch $STANDIN/admit_all; echo slow_after > $STANDIN/read_beh; start; waitfor '[ -f $R/arvar2.json.read_started ]' 60; sleep 1; stop "walk R2: stop after the read marker"; left; state
rm $M/alert; start; waitfor '[ -f $M/all.done ] || [ -f $M/alert ]' 30; echo "   V2 after R2 the alert is removed and the starter started again:"; state
kills
echo "== X a placeholder that does not end (stand-in scheduler keeps it running): exit 4"
mk rX; touch $STANDIN/stuck; echo "hold_$SL running" > $STANDIN/sched; start; sleep 2; stop "walk X: a placeholder that stays running" 
kills
echo "== R0 the read session waits for its placeholder (queued): stop"
mk rR0; rel; touch $STANDIN/admit_all; start; waitfor 'grep -q "ARVAR2 ALL DONE" $A/pilot_arvar2_lane.log 2>/dev/null' 60; rm $STANDIN/admit_all; waitfor 'tmux has-session -t "=$SR" 2>/dev/null' 30; sleep 1; stop "walk R0: stop while the read waits for its placeholder"; left; state
kills
echo "== isolation: the real study after the walks"
echo "   real starter process 67426: $([ -d /proc/67426 ] && echo alive || echo GONE); real session: $(tmux has-session -t '=biocage_arvar2_start' 2>/dev/null && echo alive || echo GONE); real alert: $([ -f $P/human_study/al_v2/gap_1208/arvar2/alert ] && echo THERE || echo absent); real folder: $(ls $P/human_study/al_v2/gap_1208/arvar2 | tr '\n' ' ')"
echo "   real scheduler lines with arvar2: $(/raid/jupyter-alz.ee09/bin/gpusched status 2>/dev/null | grep -c arvar2)"
echo "WALK4 ARVAR2 END $(date '+%F %T')"
