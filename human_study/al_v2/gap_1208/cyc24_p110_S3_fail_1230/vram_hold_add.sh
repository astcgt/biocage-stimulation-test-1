#!/bin/bash
# one attempt: register a no-compute VRAM hold for GPU <card> in the shared scheduler, for the life of tmux session <session>
# usage: vram_hold_add.sh <card> <session> <MiB>
g=$1; s=$2; need=$3; R=/raid/jupyter-alz.ee09/.local/state/gpusched
cd /raid/jupyter-alz.ee09/projects/claude-work/biocage_simulation_test_oct2026 || exit 1
tmux has-session -t "=$s" 2>/dev/null || { echo "session $s is not alive: nothing added"; exit 2; }
gpusched status 2>/dev/null | grep -q "hold_vram_$s " && { echo "hold_vram_$s is already in the scheduler: nothing added"; exit 2; }
read used util <<< "$(nvidia-smi -i $g --query-gpu=memory.used,utilization.gpu --format=csv,noheader,nounits | tr -d ',')"
echo "$(date '+%F %T') GPU $g: used $used MiB, utilisation $util %"
[ "$util" -le 25 ] && [ $((40960 - used)) -ge $need ] || { echo "GPU $g is not a candidate at this instant: nothing added"; exit 3; }
out=$(gpusched add --res gpu --vram $need --threads 1 --ram 64 --priority 5 --project biocage --name hold_vram_$s \
  --cmd "[ {GPU} = $g ] || { echo \"card {GPU} is not $g: no hold\"; exit 0; }; exec bash scripts/5_compute/gpusched_hold.sh $s") || { echo "add failed: $out"; exit 1; }
echo "$out"; id=$(echo "$out" | sed -n 's/.*id \([0-9a-f]\{8\}\).*/\1/p'); [ -n "$id" ] || { echo "no id read"; exit 1; }
for i in $(seq 1 40); do
  f=$(ls $R/reserve/ 2>/dev/null | grep "_$id.json")
  [ -n "$f" ] && break
  grep -q "\"id\": \"$id\"" $R/done.jsonl 2>/dev/null && break
  sleep 2
done
echo "reserve file: ${f:-none}"; sleep 4
ls $R/reserve/ | grep "_$id.json"; gpusched status | grep "hold_vram_$s \|可用顯存"
[ "$(ls $R/reserve/ | grep "_$id.json")" = "gpu${g}_$id.json" ] && echo "HOLD ON GPU $g id $id" || echo "NOT ON GPU $g (id $id)"
