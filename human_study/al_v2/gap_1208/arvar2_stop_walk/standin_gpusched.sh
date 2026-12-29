#!/bin/bash
# stand-in of the shared scheduler for the walk: state in $STANDIN/sched (one line per placeholder: <name> queued|running). Never the real one.
[ -n "$STANDIN" ] || { echo "stand-in scheduler without STANDIN"; exit 9; }
f=$STANDIN/sched; touch $f; exec 5> $f.lock; flock 5
case "$1" in
  add) n=""; while [ $# -gt 0 ]; do [ "$1" = --name ] && n=$2; shift; done; st=queued; [ -f $STANDIN/admit_all ] && st=running; echo "$n $st" >> $f; echo "stand-in scheduler: $n $st";;
  admit) sed -i "s/^$2 queued\$/$2 running/" $f;;
  status)
    # a running placeholder whose tmux session is gone ends by itself (the real one looks every 60 s; here 3 s after it is first seen gone)
    now=$(date +%s); tmp=$f.tmp; : > $tmp
    while read -r n st; do s=${n#hold_}
      if [ "$st" = running ] && ! tmux has-session -t "=$s" 2>/dev/null; then g=$STANDIN/gone_$n; [ -f $g ] || echo $now > $g; [ $((now - $(cat $g))) -ge 3 ] && [ ! -f $STANDIN/stuck ] && continue; fi
      echo "$n $st" >> $tmp
    done < $f; mv $tmp $f
    echo "=== 池 cpu_pool：**存活**（PID 1） ==="
    echo "=== 佇列 $(grep -c ' queued$' $f) 項 ==="
    grep ' queued$' $f | while read -r n st; do printf '  %-14s %-18s %-3s thr=%-3s vram=%-6s ram=%-6s %s\n' biocage $n cpu 6 None 64 "bash scripts/5_compute/gpusched_hold.sh"; done
    echo; echo "=== 執行中 $(grep -c ' running$' $f) 項（依 PID 實查）==="
    grep ' running$' $f | while read -r n st; do printf '  %-14s %-18s pid=%-8s %-3s gpu=%-4s %s  已跑 %.1f 分\n' biocage $n 1 cpu None 存活 0.1; done
    echo; echo "=== 資源（全帳號）==="; echo; echo "=== 已完成 3 項：{} ==="; echo "  ⚠ biocage  hold_biocage_arvar2_standin       rc=1    crashed  日誌 x";;
esac
