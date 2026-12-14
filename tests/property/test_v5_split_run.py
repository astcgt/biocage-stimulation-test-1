"""Run-directory scans and the launch path of split runs: h48 sources, h50 stopped, h31 (window_check, static retry, restart_env
guard), h18 (stale-preflight re-check, launch record).

Fixed errors behind these properties:
  FE-315  the physio_fric5 rerun scope counted one t 3.5 checkpoint per design; a run dir is a restart source only when its dump
          exists AND its log reached t 3.5 (19 dumps were written at the death time t 2.6-3.34, 6 dirs had none);
  FE-319  h48 sources() globbed pNNN_gpuK only and missed 13 production runs that ran in place in bare pNNN dirs;
  FE-429  the stopped-insertion inventory listed one directory naming pattern only (same family; related code h50 stopped());
  FE-158  a dynamic window that failed before its first converged step had no retry (h31: one static retry);
  FE-174  windows without valid states were not rejected (h31 window_check.json: rows, shortest step, moment reached);
  FE-443  classes that declare restart_env (route E) got their windows from h18 -> h31 on the production binary with no BIOCAGE_* env;
  FE-329  a pilot could be launched with the production binary and no launch record said which binary / library / switches ran;
  FE-448  lane drivers call h18 directly: a case whose preflight went stale was launched without a new h24 check.

How the production code is reached (nothing is written outside pytest's temporary directory, no solver is started)
  h48 / h50 / h31 execute at import: sources(), stopped() and window_check() are taken with extract() and their path constants set to a
  generated tree. The h31 script body (restart_env guard, retry) is run as a subprocess from a byte-identical copy placed in a
  generated tree, beside a stand-in h06 module whose FEBIO is a small stand-in solver that writes the log its plan file asks for.
  h18 is executed in-process from its source with stand-in modules for h06 / h24, a stand-in process launch and no sleep.
"""
import glob, hashlib, json, os, shutil, stat, subprocess, sys, tempfile, time, types
import pytest
from hypothesis import given, settings, strategies as st
from _harness import P, extract, extract_source, assert_catches

S5 = os.path.join(P, 'scripts', '5_compute')
H31, H18, H48, H50 = (os.path.join(S5, f) for f in ('h31_split_run.py', 'h18_run_gpu_case.py', 'h48_fric5_batch.py', 'h50_relG_batch.py'))
read = lambda p: open(p, encoding='utf-8').read()
H31_SRC, H18_SRC, H48_SRC, H50_SRC = map(read, (H31, H18, H48, H50))
ENVK = ('BIOCAGE_STICK_MEMORY', 'BIOCAGE_CAGE_LAUGON')


class Box:
    def __init__(self, base): self.base = str(base)
    def __enter__(self): self.d = tempfile.mkdtemp(dir=self.base); return self.d
    def __exit__(self, *a): shutil.rmtree(self.d, ignore_errors=True)


def mutant(src, old, new):
    assert src.count(old) == 1, f'the production source no longer contains {old!r}: rewrite this buggy twin'
    return src.replace(old, new)


# ==================================================================================================================================
# FE-315 / FE-319: restart sources = dump + log at t >= 3.5, bare and _gpu dirs alike, one per design
# ==================================================================================================================================
def write_runs(src, runs):
    """runs {dirname: (dump, t_end or None = no log)}; params files beside them as in the production set."""
    os.makedirs(src, exist_ok=True)
    for name, (dump, t_end) in runs.items():
        d = os.path.join(src, name); os.makedirs(d)
        open(os.path.join(src, name[:4] + '_params.json'), 'w').write('{}')
        if dump: open(os.path.join(d, 'case.dmp'), 'w').write('dump')
        if t_end is not None:
            ts = [x for x in (0.5, 1.0, 2.0, 2.6, 3.0, 3.34, 3.499, 3.5, 4.0) if x < t_end] + [t_end]
            open(os.path.join(d, 'case.log'), 'w').write(''.join(f' Nonlinear solution status: time= {t}\n ------- converged at time : {t}\n' for t in ts))


def h48_sources(src_text, root):
    f = extract_source(src_text, ['sources'], filename=H48); f._ns['SRC'] = os.path.join(root, 'physio_fric3'); return f.sources


def prop_sources(sources_of, root, runs):
    write_runs(os.path.join(root, 'physio_fric3'), runs)
    usable = {}
    for name, (dump, t) in sorted(runs.items()):
        if dump and t is not None and t >= 3.499: usable.setdefault(name[:4], []).append(os.path.join(root, 'physio_fric3', name))
    try: got = sources_of(root)()
    except SystemExit as e: got = 'exit'
    if any(len(v) > 1 for v in usable.values()): assert got == 'exit', f'two usable run dirs for one design were not refused: {got}'
    else: assert got == {p: v[0] for p, v in usable.items()}, f'restart sources {got}, usable (dump + t >= 3.5) {usable}'


run_names = st.sampled_from(['p002', 'p014', 'p062', 'p002_gpu1', 'p014_gpu3', 'p062_gpu0', 'p062_gpu4', 'p100_gpu2'])
run_state = st.tuples(st.booleans(), st.sampled_from([None, 2.6, 3.34, 3.499, 3.5, 4.0]))


@pytest.mark.fe('FE-315')
@pytest.mark.fe('FE-319')
@settings(max_examples=60)
@given(runs=st.dictionaries(run_names, run_state, min_size=1, max_size=6))
def test_restart_sources_are_the_usable_checkpoints_whatever_the_dir_name(tmp_path, runs):
    with Box(tmp_path) as root: prop_sources(lambda r: h48_sources(H48_SRC, r), root, runs)


@pytest.mark.fe('FE-315')
@pytest.mark.fe('FE-319')
def test_restart_source_property_catches_the_original_scans(tmp_path):
    gpu_only = mutant(H48_SRC, "glob.glob(SRC + '/p[0-9][0-9][0-9]*')", "glob.glob(SRC + '/p[0-9][0-9][0-9]_gpu*')")          # FE-319
    with Box(tmp_path) as root: assert_catches(prop_sources, lambda r: h48_sources(gpu_only, r), root, {'p062': (True, 3.5), 'p014_gpu3': (True, 4.0)})
    every_dump = mutant(H48_SRC, "        if not m or float(m[-1]) < 3.499: continue\n", "")                                         # FE-315: dump = checkpoint
    with Box(tmp_path) as root: assert_catches(prop_sources, lambda r: h48_sources(every_dump, r), root, {'p039_gpu1': (True, 2.6), 'p014_gpu3': (True, 4.0)})


# ==================================================================================================================================
# FE-429: the stopped-insertion inventory sees bare and _gpu dirs
# ==================================================================================================================================
def h50_stopped(src_text, root):
    f = extract_source(src_text, ['stopped'], filename=H50); f._ns['SRC'] = os.path.join(root, 'physio_fric3'); return f.stopped


def prop_stopped(stopped_of, root, runs, extra_designs):
    write_runs(os.path.join(root, 'physio_fric3'), runs)
    for p in extra_designs: open(os.path.join(root, 'physio_fric3', p + '_params.json'), 'w').write('{}')     # designs that never ran
    best = {p: 0.0 for p in extra_designs}
    for name, (_, t) in runs.items(): best[name[:4]] = max(best.get(name[:4], 0.0), t or 0.0)
    want = {p: b for p, b in best.items() if b < 3.499}
    assert stopped_of(root)() == want, f'stopped designs {stopped_of(root)()}, expected {want} (one entry per design)'


@pytest.mark.fe('FE-429')
@settings(max_examples=40)
@given(runs=st.dictionaries(run_names, run_state, min_size=1, max_size=6), extra=st.lists(st.sampled_from(['p071', 'p149']), unique=True))
def test_stopped_inventory_counts_every_design_whatever_the_dir_name(tmp_path, runs, extra):
    with Box(tmp_path) as root: prop_stopped(lambda r: h50_stopped(H50_SRC, r), root, runs, extra)


@pytest.mark.fe('FE-429')
def test_stopped_property_catches_the_one_pattern_scan(tmp_path):
    gpu_only = mutant(H50_SRC, "glob.glob(f'{SRC}/{p}*')", "glob.glob(f'{SRC}/{p}_gpu*')")
    with Box(tmp_path) as root: assert_catches(prop_stopped, lambda r: h50_stopped(gpu_only, r), root, {'p071': (True, 2.93), 'p149_gpu4': (False, 3.05)}, [])


# ==================================================================================================================================
# FE-174: window_check - a window without valid states is not reached and carries no moment
# ==================================================================================================================================
h31 = extract(H31, ['window_check'])
TGT = 1500.0


def write_window(wd, rows, rb_bad=()):
    """rows [(t, M)] of joint 1; rb_bad: times whose rigid-body moment residual is above 2 % of the target."""
    os.makedirs(wd, exist_ok=True)
    json.dump(dict(target_moment_Nmm=TGT, windows=[dict(name='extension', dof='Ry', t0=3.5, t_peak=4.0)]), open(os.path.join(wd, 'physio_schedule.json'), 'w'))
    with open(os.path.join(wd, 'drive.txt'), 'w') as f:
        for t, m in rows: f.write(f'*Time = {t}\n1,0.1,0.2,0.3,1.0,{m},1.0\n')
    with open(os.path.join(wd, 'C3pot.txt'), 'w') as f:
        for t, _ in rows: f.write(f'*Time = {t}\n2,0,0,0,0,0,0,0.5,0.2,-100.0,0.0,{200.0 if t in rb_bad else 5.0},0.0\n')
    open(os.path.join(wd, 'case.log'), 'w').write(''.join(f' ------- converged at time : {t}\n' for t, _ in rows) + ' N O R M A L   T E R M I N A T I O N\n')


def prop_window_check(impl, wd, rows, rb_bad):
    write_window(wd, rows, rb_bad); c = impl(wd, 0)
    inwin, tp, valid = [], 3.5, []
    for t, m in rows:
        if 3.5 < t <= 4.0 + 1e-9: inwin.append((t, t - tp, m)); tp = t
    valid = [(t, m) for t, dt, m in inwin if dt >= 1e-4 and t not in rb_bad]
    assert json.load(open(os.path.join(wd, 'window_check.json'))) == c, 'window_check.json differs from the returned facts'
    if not inwin:
        assert c['drive_rows'] == 0 and c['M_max_Nmm'] is None and not c['target_reached'], f'a window without states in the window: {c}'
    else:
        assert c['drive_rows'] == len(inwin)
        assert c['target_reached'] == any(abs(m) >= TGT for _, m in valid), f'valid states {valid}: target_reached {c["target_reached"]}'


def twin_any_row(wd, rc):
    """No window check: the largest logged moment of the file decides whether the window reached the target."""
    ms = [abs(float(l.split(',')[5])) for l in open(os.path.join(wd, 'drive.txt')) if l.startswith('1,')]
    return dict(drive_rows=len(ms), M_max_Nmm=max(ms) if ms else None, target_reached=bool(ms) and max(ms) >= TGT)


@st.composite
def window_rows(draw):
    n = draw(st.integers(0, 12)); t = draw(st.sampled_from([3.3, 3.5])); rows = []
    for _ in range(n):
        t = round(t + draw(st.sampled_from([0.05, 0.05, 0.1, 5e-5])), 6); rows.append((t, draw(st.sampled_from([-200.0, 800.0, 1499.0, 1500.0, 2500.0]))))
    bad = draw(st.sets(st.sampled_from([t for t, _ in rows]))) if rows else set()
    return rows, bad


@pytest.mark.fe('FE-174')
@settings(max_examples=60)
@given(case=window_rows())
def test_window_without_valid_states_is_not_reached(tmp_path, case):
    with Box(tmp_path) as root: prop_window_check(h31.window_check, os.path.join(root, 'w_extension'), *case)


def write_check_twin_result(wd, rc):
    c = twin_any_row(wd, rc); json.dump(c, open(os.path.join(wd, 'window_check.json'), 'w')); return c


@pytest.mark.fe('FE-174')
def test_window_check_property_catches_a_reader_without_validity(tmp_path):
    with Box(tmp_path) as root: assert_catches(prop_window_check, write_check_twin_result, os.path.join(root, 'w1'), [(4.2, 2500.0)], set())          # after the peak only
    with Box(tmp_path) as root: assert_catches(prop_window_check, write_check_twin_result, os.path.join(root, 'w2'), [(3.6, 800.0), (3.60005, 2500.0)], set())   # micro-step spike


# ==================================================================================================================================
# h31 script body in a generated tree: static retry (FE-158), restart_env guard (FE-443)
# ==================================================================================================================================
FAKE_FEBIO = '''import sys, os, json
a = sys.argv[1:]; f = a[a.index('-r') + 1] if '-r' in a else 'case.feb'
open('calls.log', 'a').write(f + '|' + os.environ.get('BIOCAGE_STICK_MEMORY', '-') + '\\n')
plan = json.load(open('plan.json')).get(f, dict(conv=3, end='NORMAL')) if os.path.exists('plan.json') else dict(conv=3, end='NORMAL')
with open('case.log', 'w') as o:
    for i in range(plan['conv']): o.write(' ------- converged at time : %.4f\\n' % (3.5 + 0.05 * (i + 1)))
    o.write(' N O R M A L   T E R M I N A T I O N\\n' if plan['end'] == 'NORMAL' else ' E R R O R   T E R M I N A T I O N\\n')
sys.exit(0 if plan['end'] == 'NORMAL' else 1)
'''
STUB_H06 = "import os\nFEBIO = os.environ['STANDIN_FEBIO']\ndef febio_args(d, feb): return (['-i', feb], False)\n"
RESTART = '<febio_restart version="2.0"><Archive>../case.dmp</Archive><Step name="physio_x"><Control><analysis type="%s" /></Control></Step></febio_restart>'


def h31_tree(root, src_text, windows, renv, binary_dir):
    """windows {name: (dynamic, plan)}; returns (script, case dir, binary)."""
    s5 = os.path.join(root, 'scripts', '5_compute'); os.makedirs(s5)
    open(os.path.join(s5, 'h31_split_run.py'), 'w').write(src_text); open(os.path.join(s5, 'h06_run_cpu_batch.py'), 'w').write(STUB_H06)
    b = os.path.join(root, 'bin', binary_dir, 'febio4'); os.makedirs(os.path.dirname(b))
    open(b, 'w').write('#!' + sys.executable + '\n' + FAKE_FEBIO); os.chmod(b, os.stat(b).st_mode | stat.S_IEXEC)
    d = os.path.join(root, 'case', 'p062_gpu1'); os.makedirs(d)
    open(os.path.join(d, 'case.log'), 'w').write(' N O R M A L   T E R M I N A T I O N\n'); open(os.path.join(d, 'case.xplt'), 'w').write('plot')
    json.dump(dict(windows=list(windows)), open(os.path.join(d, 'split.json'), 'w'))
    json.dump(dict(params=dict(E_soft=5.0, **({'restart_env': renv} if renv else {}))), open(os.path.join(d, 'case.json'), 'w'))
    for w, (dyn, plan) in windows.items():
        wd = os.path.join(d, 'w_' + w); os.makedirs(wd)
        open(os.path.join(wd, 'restart.feb'), 'w').write(RESTART % ('dynamic' if dyn else 'static'))
        json.dump(dict(target_moment_Nmm=TGT, windows=[dict(name=w, dof='Ry', t0=3.5, t_peak=4.0)]), open(os.path.join(wd, 'physio_schedule.json'), 'w'))
        json.dump(plan, open(os.path.join(wd, 'plan.json'), 'w'))
    return os.path.join(s5, 'h31_split_run.py'), d, b


def run_h31(script, d, b, env_set):
    env = {k: v for k, v in os.environ.items() if not k.startswith('BIOCAGE_')}; env.update(env_set, STANDIN_FEBIO=b, OMP_NUM_THREADS='1')
    return subprocess.run([sys.executable, script, d], env=env, capture_output=True, text=True, timeout=60)


def calls(wd):
    f = os.path.join(wd, 'calls.log'); return [l.split('|')[0] for l in open(f).read().split()] if os.path.exists(f) else []


def prop_static_retry(src_text, root, windows):
    script, d, b = h31_tree(root, src_text, windows, None, 'cbuild')
    r = run_h31(script, d, b, {}); assert r.returncode == 0, r.stderr[-500:]
    for w, (dyn, plan) in windows.items():
        wd = os.path.join(d, 'w_' + w); first = plan['restart.feb']
        retried = dyn and first['end'] == 'ERROR' and first['conv'] == 0
        assert calls(wd) == ['restart.feb'] + (['restart_static.feb'] if retried else []), f'window {w} (dynamic {dyn}, first attempt {first}): solver calls {calls(wd)}'
        assert os.path.exists(os.path.join(wd, 'case_dyn_fail.log')) == retried
        if retried: assert '<analysis type="static" />' in read(os.path.join(wd, 'restart_static.feb')) and 'dynamic' not in read(os.path.join(wd, 'restart_static.feb'))
        chk = json.load(open(os.path.join(wd, 'window_check.json')))
        assert chk['static_retry'] == retried, f'window {w}: static_retry recorded {chk["static_retry"]}, retried {retried}'


attempt = st.sampled_from([dict(conv=0, end='ERROR'), dict(conv=2, end='ERROR'), dict(conv=6, end='NORMAL')])
win_plans = st.dictionaries(st.sampled_from(['flexion', 'extension', 'LB_left']), st.tuples(st.booleans(), st.fixed_dictionaries({'restart.feb': attempt, 'restart_static.feb': attempt})), min_size=1, max_size=2)


@pytest.mark.fe('FE-158')
@settings(max_examples=8)
@given(windows=win_plans)
def test_dynamic_window_failing_before_its_first_step_gets_one_static_retry(tmp_path, windows):
    with Box(tmp_path) as root: prop_static_retry(H31_SRC, root, windows)


def prop_restart_env_guard(src_text, root, renv, exported, binary_dir):
    script, d, b = h31_tree(root, src_text, {'extension': (True, {'restart.feb': dict(conv=6, end='NORMAL')})}, renv, binary_dir)
    r = run_h31(script, d, b, exported); assert r.returncode == 0, r.stderr[-500:]
    ok = not renv or (all(exported.get(k) == str(v) for k, v in renv.items()) and 'cbuild_fric' in b)
    ran = calls(os.path.join(d, 'w_extension'))
    if ok: assert ran == ['restart.feb'] and not os.path.exists(os.path.join(d, 'windows_skipped.json'))
    else:
        assert not ran, f'restart_env {renv}, exported {exported}, binary {binary_dir}: the window ran ({ran})'
        assert json.load(open(os.path.join(d, 'windows_skipped.json')))['restart_env'] == renv


@pytest.mark.fe('FE-443')
@settings(max_examples=10)
@given(renv=st.sampled_from([None, {'BIOCAGE_STICK_MEMORY': '1'}, {'BIOCAGE_STICK_MEMORY': '1', 'BIOCAGE_CAGE_LAUGON': '0.2,10'}]),
       exported=st.dictionaries(st.sampled_from(ENVK), st.sampled_from(['1', '0', '0.2,10'])), binary_dir=st.sampled_from(['cbuild', 'cbuild_fric']))
def test_route_e_class_gets_no_window_without_its_binary_and_switches(tmp_path, renv, exported, binary_dir):
    with Box(tmp_path) as root: prop_restart_env_guard(H31_SRC, root, renv, exported, binary_dir)


@pytest.mark.fe('FE-158')
@pytest.mark.fe('FE-443')
def test_h31_properties_catch_the_original_gaps(tmp_path):
    no_retry = mutant(H31_SRC, "if 'E R R O R' in lg[-4000:] and 'converged at time' not in lg and", "if False and")
    with Box(tmp_path) as root: assert_catches(prop_static_retry, no_retry, root, {'flexion': (True, {'restart.feb': dict(conv=0, end='ERROR'), 'restart_static.feb': dict(conv=6, end='NORMAL')})})
    no_guard = mutant(H31_SRC, "if _renv and (", "if False and (")
    with Box(tmp_path) as root: assert_catches(prop_restart_env_guard, no_guard, root, {'BIOCAGE_STICK_MEMORY': '1'}, {}, 'cbuild')


# ==================================================================================================================================
# h18 executed in-process: stale-preflight re-check (FE-448), launch record (FE-329)
# ==================================================================================================================================
def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()


def run_h18(src_text, root, monkeypatch, valid, ok, env, lib):
    p = os.path.join(root, 'P'); src = os.path.join(p, 'human_study/al_v2/physio_fric5/p062'); os.makedirs(src)
    open(os.path.join(src, 'case.feb'), 'w').write('<febio_spec/>'); json.dump(dict(params={}), open(os.path.join(src, 'case.json'), 'w'))
    febio = os.path.join(p, 'third_party/FEBio/cbuild_fric/bin/febio4'); os.makedirs(os.path.dirname(febio)); open(febio, 'w').write('binary')
    os.makedirs(os.path.join(p, 'third_party/FEBio/cbuild_fric/lib')); open(os.path.join(p, 'third_party/FEBio/cbuild_fric/lib/libfebiomech.so'), 'wb').write(lib)
    seen = dict(check=0, popen=[])
    h06 = types.SimpleNamespace(cpu_busy=lambda: {c: 0.0 for c in range(8)}, claimed_cores=lambda: set(), P=p, FEBIO=febio, RESERVE=0,
                                febio_args=lambda d, feb: (['-i', feb], False), record_launch=lambda d, feb: None)
    def check(cd): seen['check'] += 1; return dict(ok=ok, errors=[] if ok else ['setting nonsym = None, current setting all'], warnings=[])
    h24 = types.SimpleNamespace(valid=lambda cd: valid, check=check, solver_plugin=lambda cnf=None: dict(cnf=cnf, plugins=[], default_linear_solver=None))   # 2026-12-09 (GUARD-R25)
    def popen(cmd, cwd=None, env=None, stdout=None, stderr=None):
        seen['popen'].append(cmd); open(os.path.join(cwd, 'case.log'), 'w').write(' N O R M A L   T E R M I N A T I O N\n')
        return types.SimpleNamespace(wait=lambda: 0, returncode=0)
    os.makedirs(os.path.join(p, 'human_study'), exist_ok=True)
    monkeypatch.setitem(sys.modules, 'h06_run_cpu_batch', h06); monkeypatch.setitem(sys.modules, 'h24_preflight', h24)
    monkeypatch.setattr(sys, 'argv', ['h18_run_gpu_case.py', '3', src, '2']); monkeypatch.setattr(sys, 'path', list(sys.path))
    monkeypatch.setattr(subprocess, 'Popen', popen); monkeypatch.setattr(time, 'sleep', lambda s: None)
    for k in [k for k in os.environ if k.startswith('BIOCAGE_')]: monkeypatch.delenv(k)
    for k, v in env.items(): monkeypatch.setenv(k, v)
    code = None
    try: exec(compile(src_text, H18, 'exec'), {'__name__': '__main__', '__file__': H18})
    except SystemExit as e: code = e.code
    return code, src + '_gpu3', seen, febio


def prop_stale_preflight_not_launched(src_text, root, monkeypatch, valid, ok):
    code, dst, seen, _ = run_h18(src_text, root, monkeypatch, valid, ok, {}, b'lib')
    if not valid and not ok:
        assert code == 4 and not seen['popen'], f'stale preflight, fresh check FAIL: exit {code}, solver started {bool(seen["popen"])}'
        assert not os.path.exists(os.path.join(dst, 'started_at')) and not os.path.exists(os.path.join(dst, 'launch.json'))
    else:
        assert code is None and len(seen['popen']) == 1, f'valid {valid} / check ok {ok}: exit {code}, launches {len(seen["popen"])}'
        assert seen['check'] == (0 if valid else 1), 'the preflight was re-checked when it was valid, or not re-checked when stale'


@pytest.mark.fe('FE-448')
@settings(max_examples=8)
@given(valid=st.booleans(), ok=st.booleans())
def test_stale_preflight_is_rechecked_and_a_failing_case_is_not_launched(tmp_path, monkeypatch, valid, ok):
    with Box(tmp_path) as root: prop_stale_preflight_not_launched(H18_SRC, root, monkeypatch, valid, ok)


def prop_launch_record(src_text, root, monkeypatch, env, lib):
    code, dst, seen, febio = run_h18(src_text, root, monkeypatch, True, True, env, lib)
    assert os.path.exists(os.path.join(dst, 'launch.json')), 'no launch record'
    rec = json.load(open(os.path.join(dst, 'launch.json')))
    assert rec['febio'] == febio and rec['febio_sha256'] == sha(febio) and rec['lib_sha256'] == hashlib.sha256(lib).hexdigest(), 'binary / library hash not on record'
    assert rec['env'] == env, f'BIOCAGE_* switches of the launch {env}, on record {rec["env"]}'


@pytest.mark.fe('FE-329')
@settings(max_examples=8)
@given(env=st.dictionaries(st.sampled_from(ENVK + ('BIOCAGE_FEBIO',)), st.sampled_from(['1', '0', '0.2,10'])), lib=st.binary(min_size=1, max_size=8))
def test_launch_record_names_binary_library_and_switches(tmp_path, monkeypatch, env, lib):
    with Box(tmp_path) as root: prop_launch_record(H18_SRC, root, monkeypatch, env, lib)


@pytest.mark.fe('FE-329')
@pytest.mark.fe('FE-448')
def test_h18_properties_catch_the_original_gaps(tmp_path, monkeypatch):
    no_recheck = mutant(H18_SRC, 'if not h24_preflight.valid(src):', 'if False:')
    with Box(tmp_path) as root: assert_catches(prop_stale_preflight_not_launched, no_recheck, root, monkeypatch, False, False)
    no_record = mutant(H18_SRC, "open(os.path.join(dst, 'launch.json'), 'w'), indent=1)", "open(os.path.join(dst, 'launch_unused.json'), 'w'), indent=1)")
    with Box(tmp_path) as root: assert_catches(prop_launch_record, no_record, root, monkeypatch, {'BIOCAGE_STICK_MEMORY': '1'}, b'fixed')
