"""One timed FEBio run of the frozen tied p062 deck (the deck of the V22 FEBio + cuDSS record), for the report's speed figure.
usage: python febio_run.py <cudss|pardiso> <out_dir> [cores=4]
cudss  : production launch (same arguments as h18_run_gpu_case.py, -cnf febio_cudss.xml) on the GPU that the scheduler gives (device 0)
pardiso: the same launch without -cnf, so FEBio uses its default sparse direct solver (Pardiso, MKL) on the CPU cores only
Writes <out_dir>/resources.json (wall time, exit, normal end, solver named in the log, binary hashes)."""
import sys, os, time, json, glob, shutil, subprocess, hashlib, fcntl
P = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path[:0] = [os.path.join(P, 'scripts', '5_compute'), os.path.join(P, 'scripts', 'common')]
from h06_run_cpu_batch import cpu_busy, claimed_cores, FEBIO, febio_args
if __name__ != '__main__': raise SystemExit(0)                        # imported (load check): no run
mode, out = sys.argv[1], sys.argv[2]; ncores = int(sys.argv[3]) if len(sys.argv) > 3 else 4
assert mode in ('cudss', 'pardiso')
SRC = os.path.join(P, 'human_study/al_v2/physio_fix/p062'); DECK_SHA = 'e6dfada165076bd0c41d581401d0ad5edeca20ce54afcf94e6c9c9dd4ae77cd0'
sha = lambda f: hashlib.sha256(open(f, 'rb').read()).hexdigest() if os.path.exists(f) else None
if os.path.exists(os.path.join(out, 'resources.json')): print('already done', out); sys.exit(0)
if os.path.exists(os.path.join(out, 'case.log')): print('REFUSED: a run was started in', out, '(one run per folder)'); sys.exit(3)
os.makedirs(out, exist_ok=True)
for f in glob.glob(os.path.join(SRC, '*')):
    if f.endswith(('.feb', '.json', '.npz')) and os.path.isfile(f): shutil.copy2(f, out)
assert sha(os.path.join(out, 'case.feb')) == DECK_SHA, 'deck differs from the V22 deck'
lock = open(os.path.join(P, 'human_study', '.cpu_launch.lock'), 'w'); fcntl.flock(lock, fcntl.LOCK_EX)
busy = cpu_busy(); idle = sorted(busy, key=busy.get)
usable = [c for c in idle if busy[c] < 0.10 and c not in claimed_cores()]
cores = sorted(usable[:ncores]); assert len(cores) == ncores, 'not enough idle cores'
libs = ':'.join([os.path.join(P, 'third_party/mkl/lib'), os.path.join(P, 'third_party/cuda/lib')])
env = dict(os.environ, OMP_NUM_THREADS=str(ncores), MKL_NUM_THREADS=str(ncores), LD_LIBRARY_PATH=libs, KMP_STACKSIZE='1G', OMP_STACKSIZE='1G')
fargs, _ = febio_args(out, 'case.feb')
CNF = os.path.join(P, 'febio_cudss/febio_cudss.xml')
cmd = ['prlimit', '--stack=unlimited', 'taskset', '-c', ','.join(map(str, cores)), FEBIO] + fargs + (['-cnf', CNF] if mode == 'cudss' else [])
json.dump(dict(mode=mode, cmd=cmd, cores=cores, febio_sha256=sha(FEBIO), lib_sha256=sha(os.path.join(os.path.dirname(os.path.dirname(FEBIO)), 'lib', 'libfebiomech.so')),
               cnf_plugin_sha256=sha(os.path.join(P, 'febio_cudss/libfebio_cudss.so')) if mode == 'cudss' else None, deck_sha256=DECK_SHA,
               CUDA_VISIBLE_DEVICES=os.environ.get('CUDA_VISIBLE_DEVICES'), started=time.strftime('%F %T')), open(os.path.join(out, 'launch.json'), 'w'), indent=1)
t0 = time.time(); p = subprocess.Popen(cmd, cwd=out, env=env, stdout=subprocess.DEVNULL, stderr=open(os.path.join(out, 'stderr.log'), 'w'))
time.sleep(2); fcntl.flock(lock, fcntl.LOCK_UN); p.wait(); wall = time.time() - t0
txt = open(os.path.join(out, 'case.log'), errors='ignore').read()
solver = sorted(set(l.split('linear solver')[-1].strip(' *') for l in txt.splitlines() if 'Selecting linear solver' in l))
res = dict(exit=p.returncode, normal='N O R M A L' in txt, wall_s=round(wall, 1), cores=ncores, solver_in_log=solver, ended=time.strftime('%F %T'))
for f in glob.glob(os.path.join(out, '*.xplt')) + glob.glob(os.path.join(out, '*.dmp')): os.remove(f)   # 2 GB plot file / restart file not kept
json.dump(res, open(os.path.join(out, 'resources.json'), 'w'), indent=1); print(res, flush=True)
