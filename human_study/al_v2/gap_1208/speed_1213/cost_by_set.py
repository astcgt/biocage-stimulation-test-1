"""Run cost per set and stage from the launch records (resources*.json: wall_s, cores, core_h, gpu_h, normal). One line per (set, main run / window run).
usage: python3 human_study/al_v2/gap_1208/speed_1213/cost_by_set.py > cost_by_set_raw.txt   (takes minutes: the archive symlinks are on the storage server)"""
import glob, json, os, statistics as st, collections
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
rows = collections.defaultdict(list)
for f in glob.glob('*/*/resources*.json'):
    s, c, b = f.split('/')
    try: j = json.load(open(f))
    except Exception: continue
    if not isinstance(j, dict) or 'wall_s' not in j: continue
    rows[(s, 'main' if b == 'resources.json' else 'window')].append((j.get('wall_s'), j.get('cores'), j.get('core_h'), j.get('gpu_h'), j.get('normal')))
for k in sorted(rows):
    v = rows[k]; w = [x[0] / 3600 for x in v if x[0]]; ch = [x[2] for x in v if x[2]]
    if len(v) >= 3: print(f"{k[0]:28s} {k[1]:7s} n={len(v):4d} normal={sum(1 for x in v if x[4]):4d} wall_h med={st.median(w):6.2f} max={max(w):6.2f} cores={st.median([x[1] for x in v if x[1]] or [0])} core_h med={st.median(ch) if ch else 0:6.2f} sum_core_h={sum(ch):8.1f}")
