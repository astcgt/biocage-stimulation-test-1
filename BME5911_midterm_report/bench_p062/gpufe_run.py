"""One timed gpufe run of the frozen tied p062 deck, same logic as biocage-evo gpufe/verify/v22_speed.py (V22), with an option for
GPU-synchronised stage timers (opts profile=True: torch / cupy synchronise at every timer tick, so a stage's GPU work is charged to it).
usage: python gpufe_run.py <out_json> <profile 0|1>"""
# preflight-env: /opt/tljh/user/bin/python3
import os, sys, time, json, subprocess, hashlib
EVO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'biocage-evo'))
sys.path[:0] = [os.path.join(EVO, 'gpufe'), os.path.join(EVO, 'gpufe', 'verify')]
if __name__ != '__main__': raise SystemExit(0)
import numpy as np, feb, model as mdl, newton
out, prof = sys.argv[1], bool(int(sys.argv[2]))
if os.path.exists(out): print('already done', out); sys.exit(0)
P = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
path = os.path.join(P, 'human_study/al_v2/physio_fix/p062_gpu2/case.feb')       # the V22 input; C3pot.txt beside it is the FEBio record
assert hashlib.sha256(open(path, 'rb').read()).hexdigest().startswith('e6dfada165076bd0')
OPT = dict(verbose=False, log_every=0, profile=prof)
git = subprocess.run(['git', '-C', EVO, 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip()
dirty = subprocess.run(['git', '-C', EVO, 'status', '--short', 'gpufe'], capture_output=True, text=True).stdout.split('\n')
t_all = time.time(); m = feb.read(path); M = mdl.build(m); s = newton.NewtonSolver(M, OPT); setup = time.time() - t_all
rows = []
def body(sl):
    k = [k for k, rb in sl.rb.items() if rb['name'] != 'Fixed'][0]; rb = sl.rb[k]
    return (rb['c'] - rb['com0']).tolist() + newton.S.R_to_rotvec(rb['R']).tolist()
def on(sl, row): rows.append(dict(t=sl.t, iters=row['iters'], fac=row['factorizations'], cuts=row['cuts'], c3=body(sl)))
t_run = time.time()
try: s.run(on_increment=on); stop = 'finished'
except Exception as ex: stop = repr(ex)[:400]
total = time.time() - t_all
R, t = [], None
for line in open(os.path.join(os.path.dirname(path), 'C3pot.txt')):
    if line.startswith('*Time'): t = float(line.split('=')[1])
    elif line[:1].isdigit() and t is not None: R.append([t] + [float(v) for v in line.split(',')[1:7]])
R = np.array(R); tg = np.array([r['t'] for r in rows]); G = np.array([r['c3'] for r in rows]); R = R[(R[:, 0] > 0) & (R[:, 0] <= tg[-1] + 1e-9)]
agr = {nm: float(np.abs(np.interp(R[:, 0], tg, G[:, j]) - R[:, 1 + j]).max() / np.abs(R[:, 1 + j]).max()) for j, nm in enumerate(('x', 'y', 'z', 'thx', 'thy', 'thz'))}
rep = dict(git=git, gpufe_dirty=[d for d in dirty if d], opts=OPT, CUDA_VISIBLE_DEVICES=os.environ.get('CUDA_VISIBLE_DEVICES'), time=time.strftime('%F %T'),
           stop=stop, t_end=float(s.t), setup_s=setup, run_s=time.time() - t_run, total_wall_s=total, solver_timers=dict(s.tm), solver_calls=dict(s.tn),
           iterations=sum(r['iters'] for r in rows), factorizations=sum(r['fac'] for r in rows), cuts=sum(r['cuts'] for r in rows), increments=len(rows),
           agreement_c3_rel=agr, agreement_c3_max_rel=max(agr.values()))
json.dump(rep, open(out, 'w'), indent=1); print(json.dumps({k: v for k, v in rep.items() if k not in ('solver_timers', 'solver_calls')}), flush=True)
