"""Launch decisions of the scheduler and the runners (scripts/5_compute/h19_scheduler.py, h06_run_cpu_batch.py;
scripts/4_postprocess/h27_physio_summary.py).

Fixed errors behind these properties:
  FE-103  runs were packed against the host RAM; the account has a cgroup memory cap (one OOM kill);
  FE-138  only 4 GB were kept free before a launch while runs grow as they run (4 OOM kills); now 16 GB;
  FE-152  idle HOST cores were counted (256); the account may use 32 (cgroup cpu.max);
  FE-159  the disk filled to 0 MB: no free-space check before a launch;
  FE-135  a job file that vanished during a pass aborted the whole pass;
  FE-130  an nvidia-smi call without a timeout hung and froze the launching;
  FE-116  no checkpoints / no re-queue: a service stop lost every running simulation;
  FE-137  every pinned core of every run counted as busy, although a run uses about a third of its pins;
  FE-142  eight post-processings in parallel beside the simulations ran out of memory.
h19 creates its queue directories and reads the cgroup when imported, so it is never imported: `Sched` takes its functions with
`extract()` and binds them to a temporary project tree (queue, cgroup files, tuning file). One real pass of `main()` runs with
stand-ins for everything that would act outside the test: the launcher, the GPU query, the process table and the clock.
"""
import glob, io, json, os, shutil, subprocess, tempfile, threading, time, types
import pytest
from hypothesis import given, settings, strategies as st
from _harness import P, extract, load_module, assert_catches

H19 = os.path.join(P, 'scripts', '5_compute', 'h19_scheduler.py'); H06 = os.path.join(P, 'scripts', '5_compute', 'h06_run_cpu_batch.py')
H27 = os.path.join(P, 'scripts', '4_postprocess', 'h27_physio_summary.py')
h06 = load_module(H06)
NAMES = ['IDLE_MIN', 'UTIL_MAX', 'MEM_NEED_MB', 'MAX_PER_GPU', 'SHARE_UTIL_MAX', 'MEM_HEADROOM', 'CPU_LAUNCH_MAX', 'RESERVE_H', 'CPU_OVERCOMMIT', 'DEFAULTS',
         '_last_tuning', 'tuning', 'disk_ok', 'mem_free_gb', 'cpu_quota', 'running_cores', 'log', 'gpu_state', 'resume_orphans', 'reap_adopted', 'first_fit', 'main']
PROD = extract(H19, ['CPU_OVERCOMMIT'])
# tunables as decided: 16 GB headroom (2026-10-23), up to 8 CPU launches per pass (10-23), pause below 100 GB free disk (11-02);
# the CPU over-commit factor is a foreman tunable, taken from the production default
DECIDED = dict(CPU_OVERCOMMIT=PROD.CPU_OVERCOMMIT, MEM_HEADROOM=16, CPU_LAUNCH_MAX=8, DISK_FREE_PAUSE_GB=100)
GB = 2 ** 30


class StopPass(BaseException): pass


class Clock:
    """time module whose sleep(60), the end of a scheduler pass, stops the loop after `passes` passes; other sleeps return at once."""
    def __init__(self, passes): self.left = passes
    def sleep(self, s):
        if s >= 60:
            self.left -= 1
            if self.left <= 0: raise StopPass()
    def __getattr__(self, name): return getattr(time, name)


class Disk:
    """shutil module with a chosen free-space reading."""
    def __init__(self, free_gb): self.free_gb = free_gb
    def disk_usage(self, path): return types.SimpleNamespace(total=4096 * GB, used=0, free=int(self.free_gb * GB))
    def __getattr__(self, name): return getattr(shutil, name)


class NoProcess:
    """subprocess module stand-in: the code under test must not start a process."""
    TimeoutExpired = subprocess.TimeoutExpired
    def __getattr__(self, name): raise AssertionError(f'subprocess.{name} was used by the code under test')


class Sched:
    """The production scheduler functions bound to a temporary project tree described by `env`."""
    def __init__(self, root, env, passes=1, replace=None):
        self.env, self.launched, self.queries = env, [], 0
        p = self.p = os.path.realpath(tempfile.mkdtemp(dir=root)); hs = os.path.join(p, 'human_study'); q = self.q = os.path.join(hs, 'queue')
        self.run_dir, self.done, cg = os.path.join(q, 'running'), os.path.join(q, 'done'), os.path.join(p, 'cgroup')
        for d in (self.run_dir, self.done, cg): os.makedirs(d)
        lim = env.get('mem_max_gb', 128)
        open(os.path.join(cg, 'memory.max'), 'w').write('max\n' if lim == 'max' else f'{int(lim * GB)}\n')
        open(os.path.join(cg, 'memory.stat'), 'w').write(f"anon {int(env.get('anon_gb', 0) * GB)}\nfile {50 * GB}\nslab {int(env.get('slab_gb', 0) * GB)}\nkernel_stack 0\n")
        qt = env.get('quota', 32); open(os.path.join(cg, 'cpu.max'), 'w').write('max 100000\n' if qt == 'max' else f'{qt * 100000} 100000\n')
        tun = env.get('tuning')
        if tun is not None: open(os.path.join(hs, 'scheduler_tuning.json'), 'w').write('{"MEM_HEADROOM": ' if tun == 'broken' else json.dumps(tun))
        self.alive = set()
        for k, r in enumerate(env.get('running', ())):               # jobs of an earlier scheduler instance
            r = dict(cores=r) if not isinstance(r, dict) else r; name = r.get('name', f'run{k}'); cd = os.path.join(p, 'cases', name); os.makedirs(cd)
            json.dump({k_: v for k_, v in dict(case_dir=cd, cores=r.get('cores')).items() if v is not None}, open(os.path.join(self.run_dir, name + '.job'), 'w'))
            state = r.get('state', 'alive')
            if state == 'alive': self.alive.add(cd + r.get('copy', ''))
            if r.get('copy'): os.makedirs(cd + r['copy'])
            if r.get('log'): open(os.path.join(cd + r.get('copy', ''), 'case.log'), 'w').write('time step 3\n' + r['log'])
        for k, j in enumerate(env.get('jobs', ())):                   # queued jobs, oldest first
            f = os.path.join(q, self.name(k) + '.job'); cd = os.path.join(p, 'cases', self.name(k))
            json.dump(dict({k_: v for k_, v in j.items() if v is not None}, case_dir=cd), open(f, 'w')); os.utime(f, (time.time() - 600 + k, time.time() - 600 + k))
        inj = dict(P=p, Q=q, RUN=self.run_dir, DONE=self.done, SAMPLES=os.path.join(hs, 'gpu_samples.csv'), LOG=os.path.join(hs, 'scheduler.log'),
                   TUNING=os.path.join(hs, 'scheduler_tuning.json'), USAGE=os.path.join(hs, 'disk_usage.json'), CG=cg,
                   cpu_busy=lambda: {c: (0.0 if c < env.get('idle_host', 256) else 0.9) for c in range(256)}, claimed_cores=lambda: set(),
                   h24_preflight=types.SimpleNamespace(valid=lambda cd: True), launch=self.launch, febio_cwds=lambda: set(self.alive))
        self.ns = ns = extract(H19, NAMES, inject=inj, allow_calls=('MEM_NEED_MB', 'DEFAULTS'))._ns
        self.real_gpu_state = ns['gpu_state']
        ns.update(inj); ns.update(time=Clock(passes), shutil=Disk(env.get('free_disk_gb', 900)), subprocess=NoProcess(), gpu_state=self.gpu_state)
        assert ns['P'] == p and ns['Q'].startswith(p) and ns['LOG'].startswith(p)
        if replace: replace(ns)

    @staticmethod
    def name(k): return f'al_v2_p{k:03d}_iso'

    def launch(self, job, gpu=None):
        """Stand-in for h19.launch: records the decision and moves the job file as the launcher does; starts nothing."""
        name = os.path.basename(job)[:-4]; self.launched.append((name, gpu)); shutil.move(job, os.path.join(self.run_dir, name + '.job'))
        return types.SimpleNamespace(poll=lambda: None, returncode=None)

    def gpu_state(self):
        """Stand-in for the nvidia-smi query. It runs between the listing of the queue and the reading of the job files, so job
        files that the preflight daemon moves away 'during the pass' vanish here."""
        self.queries += 1
        if self.queries == 1:
            for k in self.env.get('gone', ()): os.remove(os.path.join(self.q, self.name(k) + '.job'))
            for k in self.env.get('cut', ()): open(os.path.join(self.q, self.name(k) + '.job'), 'w').write('{"case_dir": "')
        if self.queries <= self.env.get('gpu_timeouts', 0): raise subprocess.TimeoutExpired('nvidia-smi', 60)
        return {g: dict(idle=True, mean_util=0.0, free_mb=60000, mine=0) for g in self.env.get('gpus', ())}

    def run(self):
        try: self.ns['main']()
        except StopPass: pass
        return self.launched

    def where(self, name):
        return ('running' if os.path.exists(os.path.join(self.run_dir, name + '.job')) else 'queued' if os.path.exists(os.path.join(self.q, name + '.job'))
                else 'done' if glob.glob(os.path.join(self.done, f'*_{name}.job')) else 'lost')


def one_pass(root, env, replace=None, passes=1): return Sched(root, env, passes, replace).run()


# ---- what one pass may launch (the decided rule, stated independently of the code) ---------------------------------------------------
def tunables(env): return dict(DECIDED, **(env.get('tuning') if isinstance(env.get('tuning'), dict) else {}))


def cgroup_free_gb(env):
    lim = env.get('mem_max_gb', 128)
    return 1e9 if lim == 'max' else (int(lim * GB) - int(env.get('anon_gb', 0) * GB) - int(env.get('slab_gb', 0) * GB)) / GB


def core_cap(env): return int((os.cpu_count() if env.get('quota', 32) == 'max' else env.get('quota', 32)) * tunables(env)['CPU_OVERCOMMIT'])


def model(env):
    """Oldest job that fits first, later jobs may pass one that does not fit; an idle GPU takes a job that is not cpu_only; a job fits
    when its cores fit under min(idle host cores, quota x over-commit - cores of running jobs) and the cgroup memory headroom covers
    its estimate + MEM_HEADROOM; nothing starts while the free disk is below the pause limit; unreadable job files are skipped."""
    t = tunables(env)
    if not env.get('jobs') or env.get('free_disk_gb', 900) < t['DISK_FREE_PAUSE_GB']: return []
    skip = set(env.get('gone', ())) | set(env.get('cut', ())); jobs = [(Sched.name(k), j) for k, j in enumerate(env['jobs']) if k not in skip]
    mem = cgroup_free_gb(env); free = min(env.get('idle_host', 256), core_cap(env) - sum(c or 16 for c in env.get('running', ()))); out = []
    cores = lambda j: j.get('cores') or 16
    def take(fits, gpu):
        nonlocal free
        hit = next((x for x in jobs if fits(x[1])), None)
        if hit: jobs.remove(hit); free -= cores(hit[1]); out.append((hit[0], gpu))
        return hit
    for g in sorted(env.get('gpus', ())):
        if not take(lambda j: not j.get('cpu_only') and free >= cores(j) and mem >= (j.get('host_mem_gb_gpu') or 4) + t['MEM_HEADROOM'], g): break
    for _ in range(t['CPU_LAUNCH_MAX']):
        if not take(lambda j: free >= cores(j) and mem >= (j.get('mem_gb') or 8) + t['MEM_HEADROOM'], None): break
    return out


# ---- the properties, written once -------------------------------------------------------------------------------------------------
def prop_pass_respects_the_account_limits(run_pass, root, env):
    launched = run_pass(root, env); t = tunables(env); by = {Sched.name(k): j for k, j in enumerate(env.get('jobs', ()))}; free = cgroup_free_gb(env)
    for name, gpu in launched:
        need = (by[name].get('host_mem_gb_gpu') or 4) if gpu is not None else (by[name].get('mem_gb') or 8)
        assert free - need >= t['MEM_HEADROOM'], f'{name} launched with {free:.1f} GB free under the cgroup cap: {need} GB + {t["MEM_HEADROOM"]} GB headroom do not fit'
    used = sum(c or 16 for c in env.get('running', ())) + sum(by[n].get('cores') or 16 for n, _ in launched)
    assert not launched or used <= core_cap(env), f'{used} cores claimed, the cgroup CPU quota allows {core_cap(env)}'
    assert not launched or env.get('free_disk_gb', 900) >= t['DISK_FREE_PAUSE_GB'], f'launched with {env.get("free_disk_gb")} GB free disk'
    assert launched == model(env), f'launched {launched}, the rule gives {model(env)}'


def prop_gpu_query_cannot_hang(query, smi):
    """Every nvidia-smi call carries a timeout: an answer comes back, or a hung call ends in TimeoutExpired."""
    smi.mode = 'ok'; query(smi)
    assert smi.calls and all(t is not None and 0 < t <= 120 for _, t in smi.calls), f'nvidia-smi called without a timeout: {smi.calls}'
    smi.mode = 'hang'
    try: query(smi)
    except subprocess.TimeoutExpired: return
    raise AssertionError('a hung nvidia-smi call did not end in a timeout')


def prop_interrupted_jobs_requeued(resume, root, jobs):
    """jobs: [dict(name, state)] in queue/running. alive -> stays; ended (termination line in a log) -> archived; else -> queue again."""
    got = resume(root, jobs)
    for j in jobs:
        want = dict(alive='running', ended='done', interrupted='queued')[j['state']]
        assert got[j['name']] == want, f'{j["name"]} ({j["state"]}) is {got[j["name"]]} after the scheduler start, must be {want}'


def prop_restart_only_unfinished_checkpoints(args_of, d, dmp, log, split):
    """A case dir with a checkpoint and a log without a termination line is resumed (-r); any other case starts from its input file;
    a terminated run is never restarted; both ways write checkpoints."""
    open(os.path.join(d, 'case.feb'), 'w').write('<febio_spec/>')
    if dmp: open(os.path.join(d, 'case.dmp'), 'w').write('x')
    if split: open(os.path.join(d, 'split.json'), 'w').write('{}')
    if log != 'none': open(os.path.join(d, 'case.log'), 'w').write('x' * 5000 + {'running': '', 'normal': '\n N O R M A L   T E R M I N A T I O N\n', 'error': '\n E R R O R   T E R M I N A T I O N\n'}[log])
    args, resumed = args_of(d, 'case.feb'); want = dmp and log in ('none', 'running')
    assert resumed == want and args[:2] == (['-r', 'case.dmp'] if want else ['-i', 'case.feb']), f'dmp {dmp}, log {log}: arguments {args[:2]}'
    assert any(a.startswith('-dump=') for a in args), 'the run writes no checkpoint'


def prop_only_young_runs_claim_their_pins(claimed, procs):
    """procs: generated process table. A FEBio run of this user younger than 5 min claims all its pinned cores; an older run claims none."""
    got = claimed(procs); mine = [p for p in procs if p['mine'] and p['febio'] and not p['gone'] and len(p['aff']) < 64]
    young = set().union(*[p['aff'] for p in mine if p['age'] < 300]) if mine else set()
    assert young <= got, f'cores {sorted(young - got)} of a run younger than 5 min are not claimed'
    assert got <= young, f'cores {sorted(got - young)} are claimed although no young FEBio run of this user is pinned to them'


def prop_two_post_processings_at_most(summary, root, n):
    """n ended runs to post-process: every run is processed once, never more than 2 at the same time (decision 2026-10-23)."""
    seen, peak = summary(root, n)
    assert sorted(seen) == sorted(set(seen)) and len(seen) == n, f'{n} runs, post-processed: {len(seen)} calls'
    assert peak <= 2, f'{peak} post-processings ran at the same time'


# ---- harnesses for the single functions --------------------------------------------------------------------------------------------
class Smi:
    """subprocess stand-in for the three nvidia-smi queries: answers ('ok') or hangs ('hang': TimeoutExpired if the call has a timeout)."""
    TimeoutExpired = subprocess.TimeoutExpired
    def __init__(self): self.mode, self.calls = 'ok', []
    def run(self, cmd, **kw):
        assert cmd[0] == 'nvidia-smi', f'unexpected command {cmd}'
        self.calls.append((cmd[1], kw.get('timeout')))
        if self.mode == 'hang':
            if kw.get('timeout') is None: raise AssertionError('nvidia-smi hangs and the call has no timeout: the scheduler loop is frozen')
            raise subprocess.TimeoutExpired(cmd, kw['timeout'])
        out = '0, 3, 900, 81559\n1, 97, 70000, 81559\n' if 'utilization' in cmd[1] else 'GPU-aa, 0\nGPU-bb, 1\n' if 'uuid,index' in cmd[1] else ''
        return types.SimpleNamespace(stdout=out, returncode=0)


def production_gpu_query(root):
    s = Sched(root, {}); open(s.ns['SAMPLES'], 'w').write(''.join(f'2026-10-23 05:{m:02d}:00,{g},{3 + 90 * g}\n' for m in range(20) for g in (0, 1)))
    def query(smi): s.ns['subprocess'] = smi; return s.real_gpu_state()
    return query


def resume(root, jobs, replace=None):
    env = dict(running=[dict(j, log={'ended': j.get('line', ' N O R M A L   T E R M I N A T I O N\n')}.get(j['state'], j.get('partial', ''))) for j in jobs])
    s = Sched(root, env, replace=replace); s.ns['resume_orphans']()
    return {j['name']: s.where(j['name']) for j in jobs}


class Proc:
    """os module stand-in that shows a generated process table under /proc (uid 1000 is 'this user', 64 cores, 100 ticks per second)."""
    UP = 500000.0
    def __init__(self, procs): self.by = {str(p['pid']): p for p in procs}
    def listdir(self, path): return ['self', 'uptime', 'meminfo'] + list(self.by)
    def stat(self, path):
        p = self.by[path.rsplit('/', 1)[1]]
        if p['gone']: raise FileNotFoundError(path)
        return types.SimpleNamespace(st_uid=1000 if p['mine'] else 0)
    def getuid(self): return 1000
    def sysconf(self, name): return 100
    def cpu_count(self): return 64
    def sched_getaffinity(self, pid): return set(self.by[str(pid)]['aff'])
    def open(self, path, mode='r'):
        if path == '/proc/uptime': return io.StringIO(f'{self.UP:.2f} 1234.5\n')
        pid, what = path.split('/')[2:4]; p = self.by[pid]
        if what == 'cmdline': return io.BytesIO(b'/opt/FEBio/bin/febio4\0-i\0case.feb\0' if p['febio'] else b'python\0post (febio4 summary).py\0'[:8])
        return io.StringIO(f"{pid} ({'febio4' if p['febio'] else 'py) x'}) S " + ' '.join(['0'] * 18) + f" {int(round((self.UP - p['age']) * 100))} 0 0\n")


CLAIMS = extract(H06, ['claimed_cores', 'CLAIM_S'])._ns


def production_claims(procs):
    fake = Proc(procs); CLAIMS['os'] = fake; CLAIMS['open'] = fake.open
    return CLAIMS['claimed_cores']()


def summary(root, n, workers=None):
    """h27.main() with n ended runs; the post-processing of one run is a stand-in that records how many run at the same time."""
    out = tempfile.mkdtemp(dir=root); lock = threading.Lock(); seen = []; state = dict(now=0, peak=0)
    def post(d):
        with lock: state['now'] += 1; state['peak'] = max(state['peak'], state['now']); seen.append(d)
        time.sleep(0.02)
        with lock: state['now'] -= 1
        return None
    al = types.SimpleNamespace(AL=os.path.join(out, 'al'), load=lambda: dict(points=[dict(id=k, x={}) for k in range(n)]), ended_dir=lambda rel: rel)
    inj = dict(al=al, P=out, OUT=os.path.join(out, 'physio_analysis'), post=post, print=lambda *a, **k: None)
    ns = extract(H27, ['main'], inject=inj)._ns; real = ns['ThreadPoolExecutor']; ns.update(inj)
    if workers: ns['ThreadPoolExecutor'] = lambda k: real(workers)
    ns['main'](); return seen, state['peak']


# ---- buggy twins: the original mistakes --------------------------------------------------------------------------------------------
def host_memory(ns): ns['mem_free_gb'] = lambda: 1000.0                                   # 2026-10-20: host RAM (1 TB), cgroup cap not read
def headroom_4(ns): ns['DEFAULTS'] = dict(ns['DEFAULTS'], MEM_HEADROOM=4)                 # 2026-10-23: 4 GB kept free
def host_cores(ns): ns.update(cpu_quota=lambda: 10 ** 6, running_cores=lambda: 0)         # 2026-10-29: only idle host cores counted
def no_disk_check(ns): ns['disk_ok'] = lambda t: None                                     # 2026-10-31: no free-space check


def reads_every_job_file(ns):
    """2026-10-23: first_fit read every listed job file; a vanished file raised and the pass ended."""
    def first_fit(jobs, fits):
        for j in jobs:
            sp = json.load(open(j))
            if fits(sp): return j
        return None
    ns['first_fit'] = first_fit


def twin_query_without_timeouts(smi):
    for q in ('--query-gpu=index,utilization.gpu,memory.used,memory.total', '--query-gpu=uuid,index', '--query-compute-apps=gpu_uuid,pid'):
        smi.run(['nvidia-smi', q, '--format=csv,noheader'], capture_output=True, text=True)


def twin_no_restart(d, feb): return ['-i', feb, '-silent', '-dump=1'], False                        # before 2026-10-21
def twin_restart_any_checkpoint(d, feb):
    r = os.path.exists(os.path.join(d, feb[:-4] + '.dmp')); return (['-r', feb[:-4] + '.dmp', '-dump=1'] if r else ['-i', feb, '-dump=1']), r


def twin_all_pins_claimed(procs):                                                                    # before 2026-10-23 12:55
    return set().union(*[p['aff'] for p in procs if p['mine'] and p['febio'] and not p['gone'] and len(p['aff']) < 64] or [set()])


# ---- strategies ---------------------------------------------------------------------------------------------------------------------
flag = st.booleans()
job = st.fixed_dictionaries(dict(cores=st.sampled_from([None, 4, 8, 16, 32]), mem_gb=st.sampled_from([None, 4, 8, 16, 60]),
                                 host_mem_gb_gpu=st.sampled_from([None, 4, 6]), cpu_only=flag))
envs = st.fixed_dictionaries(dict(
    mem_max_gb=st.sampled_from([64, 128, 128, 'max']), anon_gb=st.sampled_from([0, 30, 40, 44, 44.5, 96, 100, 104, 104.5, 108, 120]), slab_gb=st.sampled_from([0, 1]),
    quota=st.sampled_from([8, 32, 32, 64, 'max']), running=st.lists(st.sampled_from([4, 8, 16]), max_size=4), jobs=st.lists(job, max_size=7),
    idle_host=st.sampled_from([0, 12, 40, 200]), gpus=st.lists(st.integers(0, 6), max_size=3, unique=True),
    free_disk_gb=st.sampled_from([0, 5, 99.5, 100, 100.5, 240, 900]),
    tuning=st.sampled_from([None, None, 'broken', dict(CPU_OVERCOMMIT=1.0), dict(MEM_HEADROOM=32), dict(DISK_FREE_PAUSE_GB=50), dict(CPU_LAUNCH_MAX=2)]),
    gone=st.lists(st.integers(0, 6), max_size=2, unique=True), cut=st.lists(st.integers(0, 6), max_size=1)))
proc = st.fixed_dictionaries(dict(mine=flag, febio=flag, gone=st.sampled_from([False, False, False, True]), age=st.sampled_from([1, 60, 298, 302, 600, 86400]),
                                  aff=st.one_of(st.sets(st.integers(0, 63), min_size=1, max_size=8), st.just(set(range(64))))))


def fix(env):
    n = len(env['jobs']); return dict(env, gone=[k for k in env['gone'] if k < n], cut=[k for k in env['cut'] if k < n and k not in env['gone']])


# ---- production code must satisfy the properties -----------------------------------------------------------------------------------
@pytest.mark.fe('FE-103')
@pytest.mark.fe('FE-138')
@pytest.mark.fe('FE-152')
@pytest.mark.fe('FE-159')
@pytest.mark.fe('FE-135')
@settings(max_examples=150)
@given(env=envs)
def test_one_pass_launches_only_what_fits_the_account(tmp_path, env):
    """Memory exactly on and half a GB past the headroom, quota smaller than one job, no idle host core, disk exactly on the pause
    limit, broken or partial tuning file, job files that vanish or are cut short during the pass, idle GPUs and cpu_only jobs."""
    prop_pass_respects_the_account_limits(one_pass, tmp_path, fix(env))


@pytest.mark.fe('FE-130')
def test_gpu_query_carries_timeouts_and_a_timeout_does_not_end_the_loop(tmp_path):
    prop_gpu_query_cannot_hang(production_gpu_query(tmp_path), Smi())
    env = dict(jobs=[dict(cores=4, mem_gb=8, cpu_only=True)], gpu_timeouts=1)
    s = Sched(tmp_path, env, passes=2)
    assert s.run() == model(env) == [(Sched.name(0), None)], 'after one timed-out GPU query the next pass must launch again'
    assert 'TimeoutExpired' in open(s.ns['LOG']).read(), 'the timed-out query left no trace in the scheduler log'


@pytest.mark.fe('FE-130')
def test_cpu_job_is_launched_while_the_gpu_query_keeps_timing_out(tmp_path):
    env = dict(jobs=[dict(cores=4, mem_gb=8, cpu_only=True)], gpu_timeouts=99)
    assert one_pass(tmp_path, env, passes=3) == [(Sched.name(0), None)], 'no CPU launch in three passes with a hung nvidia-smi'


@pytest.mark.fe('FE-116')
@settings(max_examples=40)
@given(jobs=st.lists(st.fixed_dictionaries(dict(state=st.sampled_from(['alive', 'ended', 'interrupted']), copy=st.sampled_from(['', '', '_gpu2']),
                                                line=st.sampled_from([' N O R M A L   T E R M I N A T I O N\n', ' E R R O R   T E R M I N A T I O N\n']),
                                                partial=st.sampled_from(['', 'beginning time step 7 : 0.35\n']))), max_size=5))
def test_scheduler_start_requeues_interrupted_jobs(tmp_path, jobs):
    prop_interrupted_jobs_requeued(resume, tmp_path, [dict(j, name=f'physrot2_p{k:03d}') for k, j in enumerate(jobs)])


@pytest.mark.fe('FE-116')
@given(dmp=flag, log=st.sampled_from(['none', 'running', 'normal', 'error']), split=flag)
def test_runner_resumes_only_unfinished_checkpoints(tmp_path, dmp, log, split):
    prop_restart_only_unfinished_checkpoints(h06.febio_args, tempfile.mkdtemp(dir=tmp_path), dmp, log, split)


@pytest.mark.fe('FE-137')
@given(procs=st.lists(proc, max_size=8))
def test_only_young_runs_claim_their_pinned_cores(procs):
    prop_only_young_runs_claim_their_pins(production_claims, [dict(p, pid=4000 + k) for k, p in enumerate(procs)])


@pytest.mark.fe('FE-142')
@settings(max_examples=8)
@given(n=st.integers(0, 12))
def test_summary_post_processes_two_runs_at_a_time(tmp_path, n):
    prop_two_post_processings_at_most(summary, tmp_path, n)


# ---- the properties must catch the original bugs -----------------------------------------------------------------------------------
@pytest.mark.fe('FE-103')
@pytest.mark.fe('FE-138')
@pytest.mark.fe('FE-152')
@pytest.mark.fe('FE-159')
@pytest.mark.fe('FE-135')
@pytest.mark.fe('FE-130')
@pytest.mark.fe('FE-116')
@pytest.mark.fe('FE-137')
@pytest.mark.fe('FE-142')
def test_properties_catch_the_original_bugs(tmp_path):
    bug = lambda replace: (lambda root, env: one_pass(root, env, replace))
    job8 = dict(cores=4, mem_gb=8, cpu_only=True)
    assert_catches(prop_pass_respects_the_account_limits, bug(host_memory), tmp_path, dict(mem_max_gb=64, anon_gb=60, jobs=[job8]))      # 4 GB left of 64
    assert_catches(prop_pass_respects_the_account_limits, bug(headroom_4), tmp_path, dict(mem_max_gb=128, anon_gb=108, jobs=[job8]))      # 20 GB free: 8 + 4 fit, 8 + 16 do not
    assert_catches(prop_pass_respects_the_account_limits, bug(host_cores), tmp_path, dict(quota=32, running=[16, 16], jobs=[dict(job8, cores=8)]))   # quota used
    assert_catches(prop_pass_respects_the_account_limits, bug(no_disk_check), tmp_path, dict(free_disk_gb=0, jobs=[job8]))
    assert_catches(prop_pass_respects_the_account_limits, bug(reads_every_job_file), tmp_path, dict(jobs=[job8, job8], gone=[0]))         # the second job must still start
    assert_catches(prop_gpu_query_cannot_hang, twin_query_without_timeouts, Smi())
    job = [dict(name='physrot2_p001', state='interrupted', copy='', partial='beginning time step 7 : 0.35\n')]
    assert_catches(prop_interrupted_jobs_requeued, lambda root, jobs: resume(root, jobs, replace=lambda ns: ns.update(resume_orphans=lambda: None)), tmp_path, job)
    assert_catches(prop_restart_only_unfinished_checkpoints, twin_no_restart, tempfile.mkdtemp(dir=tmp_path), True, 'running', False)
    assert_catches(prop_restart_only_unfinished_checkpoints, twin_restart_any_checkpoint, tempfile.mkdtemp(dir=tmp_path), True, 'normal', False)
    old_run = [dict(pid=4000, mine=True, febio=True, gone=False, age=3600, aff=set(range(8)))]
    assert_catches(prop_only_young_runs_claim_their_pins, twin_all_pins_claimed, old_run)
    assert_catches(prop_two_post_processings_at_most, lambda root, n: summary(root, n, workers=8), tmp_path, 8)
