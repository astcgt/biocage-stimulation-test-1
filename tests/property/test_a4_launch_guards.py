"""Launch guards: h24 preflight (settings + rebuild comparison), h37 checks R7 / R11 / R13 / R14, h47 restart pilots.

Fixed errors behind these properties (DECISIONS 2026-11-04 14:20 ... 2026-11-08):
  FE-228  the production friction settings (nonsym, physio_dynamic, physio_split, physio_rot_rad) existed only as a launcher argument:
          no settings class locked them, so the preflight could not check them; the pilot-key check used a fixed key list;
  FE-229  the intact-ROM constants are defined in three files and nothing compared them;
  FE-243  a stale build ran with the window amplitude of an earlier build (0.035 / 0.050 instead of 0.126 / 0.161 rad): the build was
          skipped because case.feb existed, and only the params file was rewritten;
  FE-244  the preflight compared a rebuild of case.feb only; the amplitude lives in the window restarts, which it never compared;
  FE-260  hold pilots recomputed the insertion: the arms must start from one existing checkpoint (deck byte-identical to its deck);
  FE-264  a pilot wave ran on the unfixed library: the launch record must carry the hash of the library that holds the patch;
  FE-265  pilot friction switches must leave a line in the run log, and no production log may contain one.

How the production code is reached
  h24_preflight.py and h37_qa_check.py are imported (they have a __main__ guard). Their path constants are redirected, in memory
  only, to a generated tree; the two builders that the preflight calls as subprocesses (h14, h12) and the h37 launch gate are
  small stand-in scripts inside that tree, so the comparison logic of the preflight is the production code and nothing is
  written outside pytest's temporary directory. h47_restart_pilot.py imports the CPU scheduler, so its two functions are taken
  with `extract()` and get stand-ins for the process launch.
"""
import json, os, shutil, subprocess, sys, tempfile, types
import numpy as np
import pytest
from hypothesis import given, settings, strategies as st
from _harness import E, P, HS, load_module, extract, extract_source, assert_catches

h24 = load_module(os.path.join(P, 'scripts', '5_compute', 'h24_preflight.py'))
h37 = load_module(os.path.join(P, 'scripts', '8_audit', 'h37_qa_check.py'))
H24_SRC = open(os.path.join(P, 'scripts', '5_compute', 'h24_preflight.py'), encoding='utf-8').read()
H47 = os.path.join(P, 'scripts', '5_compute', 'h47_restart_pilot.py')
H47_SRC = open(H47, encoding='utf-8').read()
CLS = 'human_study/al_v2/physio_fric3/'
LOCKED = dict(nonsym='all', physio_dynamic=1e-6, physio_split=True, physio_rot_rad=dict(flexion=0.126, extension=0.161))   # the class-defining friction settings


class Box:
    def __init__(self, base): self.base = str(base)
    def __enter__(self): self.d = tempfile.mkdtemp(dir=self.base); return self.d
    def __exit__(self, *a): shutil.rmtree(self.d, ignore_errors=True)


def status(fn, *a):
    """Run one h37 check on the redirected tree -> {check id: PASS / FAIL / WARN}."""
    del h37.R[:]; fn(*a); out = {cid: st_ for cid, st_, _ in h37.R}; del h37.R[:]
    return out


def mutant(src, old, new):
    assert src.count(old) == 1, f'the production source no longer contains {old!r}: rewrite this buggy twin'
    return src.replace(old, new)


# ====================================================================================================================================
# h24 preflight on a generated tree (FE-228 settings comparison, FE-244 rebuild comparison)
# ====================================================================================================================================
# stand-in builders: the deck depends on the material only, the window restarts and schedules carry the drive amplitude (as in h14 / h30)
FAKE_H14 = '''import sys, os, json
p = json.load(open(sys.argv[1])); d = sys.argv[2]; os.makedirs(d, exist_ok=True)
open(os.path.join(d, 'case.feb'), 'w').write('<febio_spec><Geometry/><m E_soft="%r"/></febio_spec>' % p.get('E_soft'))
for w, a in (p.get('physio_rot_rad') or {}).items():
    wd = os.path.join(d, 'w_' + w); os.makedirs(wd, exist_ok=True)
    open(os.path.join(wd, 'restart.feb'), 'w').write('<febio_restart><rot>%r</rot></febio_restart>' % a)
    open(os.path.join(wd, 'restart_static.feb'), 'w').write('<febio_restart static="1"><rot>%r</rot></febio_restart>' % a)
    json.dump(dict(rot_rad={w: a}), open(os.path.join(wd, 'physio_schedule.json'), 'w'))
'''
MESH = "dict(Q=np.zeros((2, 3)), hexes=np.zeros((1, 8), int), region=np.zeros(1), phi=np.zeros(1), hard=np.zeros(1, bool), top=np.zeros(1), bot=np.zeros(1))"
FAKE_H12 = f'import sys, numpy as np\nnp.savez(sys.argv[7], **{MESH})\n'


def preflight_tree(root, mod, monkeypatch, build_amplitude=None):
    """Platform tree with one physio_fric3 case built by the stand-in builder; the module's path constants point into it."""
    p = os.path.join(root, 'P'); w = lambda rel, txt: (os.makedirs(os.path.dirname(os.path.join(p, rel)), exist_ok=True), open(os.path.join(p, rel), 'w').write(txt))
    w('scripts/3_cage_case/h14_build_case.py', FAKE_H14); w('scripts/3_cage_case/h12_cage_mesh.py', FAKE_H12)
    w('scripts/8_audit/h37_qa_check.py', 'import sys\nsys.exit(0)\n'); w('third_party/lib.so', 'lib')       # launch gate stand-in (R13 is tested below)
    w('human_study/current_settings.json', json.dumps(dict(common=dict(insert_dt=0.01), classes={CLS: LOCKED})))
    os.makedirs(os.path.join(p, 'meshes')); np.savez(os.path.join(p, 'meshes', 'cage.npz'), info=json.dumps(dict(design='A', d_mm=0.8, gradient='axial', fabrication='mix')), **eval(MESH))
    for k, v in dict(P=p, SETTINGS=os.path.join(p, 'human_study/current_settings.json'), H14=os.path.join(p, 'scripts/3_cage_case/h14_build_case.py'),
                     H12=os.path.join(p, 'scripts/3_cage_case/h12_cage_mesh.py'), LIB=os.path.join(p, 'third_party/lib.so'), LOG=os.path.join(p, 'preflight.log')).items():
        monkeypatch.setattr(mod, k, v)
    monkeypatch.setitem(sys.modules, 'h37_qa_check', h37); monkeypatch.setattr(sys, 'path', list(sys.path))   # the preflight imports the pilot-key list of h37
    cd = os.path.join(p, CLS, 'p139'); os.makedirs(os.path.dirname(cd))
    prm = dict(LOCKED, insert_dt=0.01, E_soft=5.0, fsu='c3c4', frame='f', cage_npz='meshes/cage.npz')
    json.dump(dict(prm, physio_rot_rad=build_amplitude or prm['physio_rot_rad']), open(cd + '_params.json', 'w'))
    subprocess.run([sys.executable, mod.H14, cd + '_params.json', cd], check=True)
    json.dump(prm, open(cd + '_params.json', 'w'))             # the launch truth: the params file (rewritten by the launcher)
    return cd, prm


READ_BY_FEBIO = ('case.feb', 'w_flexion/restart.feb', 'w_extension/restart.feb', 'w_extension/restart_static.feb', 'w_flexion/physio_schedule.json')


def prop_preflight_refuses_any_stale_file(mod, root, monkeypatch, target, how):
    """A fresh build passes; after ONE file that FEBio reads is changed (or a window file removed) the preflight must fail."""
    cd, _ = preflight_tree(root, mod, monkeypatch)
    r = mod.check(cd); assert r['ok'], f'a fresh build fails the preflight: {r["errors"]}'
    f = os.path.join(cd, target)
    if how == 'remove' and target != 'case.feb': os.remove(f)
    else: open(f, 'a').write(' ')
    r = mod.check(cd)
    assert not r['ok'] and any('differs from a rebuild' in e for e in r['errors']), f'{target} {how}: the preflight passed a build that differs from a rebuild ({r["errors"]})'


def prop_preflight_refuses_a_stale_amplitude(mod, root, monkeypatch, old):
    """The p139 case: the build carries an old amplitude, the params file was rewritten with the class amplitude (deck unchanged)."""
    cd, _ = preflight_tree(root, mod, monkeypatch, build_amplitude=old)
    r = mod.check(cd)
    assert not r['ok'] and any('differs from a rebuild' in e for e in r['errors']), f'a build with window amplitude {old} passed the preflight'


def prop_preflight_enforces_class_settings(mod, root, monkeypatch, key, how):
    """Every key that the settings class (or 'common') locks must be in the params file with the locked value."""
    cd, prm = preflight_tree(root, mod, monkeypatch)
    assert mod.check(cd)['ok']
    bad = dict(prm)
    if how == 'absent': bad.pop(key)                            # the option was given to the launcher only
    else: bad[key] = {'nonsym': 'none', 'physio_dynamic': 1e-9, 'physio_split': False, 'physio_rot_rad': dict(flexion=0.0507, extension=0.0507), 'insert_dt': 0.1}[key]
    json.dump(bad, open(cd + '_params.json', 'w'))
    r = mod.check(cd)
    assert not r['ok'] and any(e.startswith(f'setting {key} =') for e in r['errors']), f'{key} {how}: not reported ({r["errors"]})'


def h24_twin(old, new):
    """The preflight module with one historical gap put back (the module has a __main__ guard: executing its source runs nothing)."""
    mod = types.ModuleType('_h24_twin'); mod.__file__ = h24.__file__
    exec(compile(mutant(H24_SRC, old, new), h24.__file__, 'exec'), mod.__dict__)
    return mod


H24_CASE_FEB_ONLY = lambda: h24_twin("for f in ('restart.feb', 'restart_static.feb', 'physio_schedule.json'):", 'for f in ():')
H24_SKIPS_ABSENT_KEYS = lambda: h24_twin("        if got != v: err.append(f'setting {k} = {got!r}, current setting {v!r}')",
                                         "        if k in prm and got != v: err.append(f'setting {k} = {got!r}, current setting {v!r}')")


@pytest.mark.fe('FE-244')
@settings(max_examples=5)
@given(target=st.sampled_from(READ_BY_FEBIO), how=st.sampled_from(['change', 'remove']))
def test_preflight_refuses_any_file_that_differs_from_a_rebuild(tmp_path, monkeypatch, target, how):
    with Box(tmp_path) as root: prop_preflight_refuses_any_stale_file(h24, root, monkeypatch, target, how)


@pytest.mark.fe('FE-243')
@pytest.mark.fe('FE-244')
@settings(max_examples=3)
@given(old=st.fixed_dictionaries(dict(flexion=st.sampled_from([0.035, 0.0507, 0.126]), extension=st.sampled_from([0.050, 0.0507]))))
def test_preflight_refuses_a_stale_window_amplitude(tmp_path, monkeypatch, old):
    with Box(tmp_path) as root: prop_preflight_refuses_a_stale_amplitude(h24, root, monkeypatch, old)


@pytest.mark.fe('FE-228')
@settings(max_examples=5)
@given(key=st.sampled_from(sorted(LOCKED) + ['insert_dt']), how=st.sampled_from(['changed', 'absent']))
def test_preflight_enforces_the_class_settings(tmp_path, monkeypatch, key, how):
    with Box(tmp_path) as root: prop_preflight_enforces_class_settings(h24, root, monkeypatch, key, how)


@pytest.mark.fe('FE-228')
@pytest.mark.fe('FE-243')
@pytest.mark.fe('FE-244')
def test_preflight_properties_catch_the_original_gaps(tmp_path, monkeypatch):
    with Box(tmp_path) as root: assert_catches(prop_preflight_refuses_any_stale_file, H24_CASE_FEB_ONLY(), root, monkeypatch, 'w_extension/restart.feb', 'change')
    with Box(tmp_path) as root: assert_catches(prop_preflight_refuses_a_stale_amplitude, H24_CASE_FEB_ONLY(), root, monkeypatch, dict(flexion=0.035, extension=0.050))
    with Box(tmp_path) as root: assert_catches(prop_preflight_enforces_class_settings, H24_SKIPS_ABSENT_KEYS(), root, monkeypatch, 'physio_dynamic', 'absent')


@pytest.mark.data
@pytest.mark.fe('FE-228')
def test_production_friction_class_locks_its_defining_settings():
    f = os.path.join(HS, 'current_settings.json')
    if not os.path.exists(f): pytest.skip('human_study/current_settings.json is absent')
    missing = lambda S: [k for k in LOCKED if S['classes'].get(CLS, {}).get(k) is None]
    assert not missing(json.load(open(f))), f'class {CLS} does not lock {missing(json.load(open(f)))}'
    assert missing(dict(classes={CLS: dict(mu=0.35)})) == list(LOCKED)                     # the state before 2026-11-04: launcher argument only


# ====================================================================================================================================
# h37 R7: no pilot option and no stray key in a production case (FE-228)
# ====================================================================================================================================
def guard_tree(root, monkeypatch, classes):
    p = os.path.join(root, 'P'); os.makedirs(os.path.join(p, 'human_study'))
    json.dump(dict(common={}, classes=classes), open(os.path.join(p, 'human_study', 'current_settings.json'), 'w'))
    open(os.path.join(p, 'h14.py'), 'w').write('# builder stand-in: reads no pilot option\n')
    for k, v in dict(P=p, SETTINGS=os.path.join(p, 'human_study', 'current_settings.json'), H14=os.path.join(p, 'h14.py'), R=[]).items(): monkeypatch.setattr(h37, k, v)
    return p


def prop_no_pilot_option_in_production(check, root, monkeypatch, tweaks):
    """tweaks: per production case None or (key, value) added to its parameters. Any pilot option that is set (0 counts), and any key
    that the other cases of the set do not have, must fail; a pilot-class case may carry its options."""
    p = guard_tree(root, monkeypatch, {CLS: dict(LOCKED), 'human_study/al_v2/pilot_static/': dict(window_static=True)})
    dirs = []
    for i, tw in enumerate(tweaks):
        d = os.path.join(p, CLS, f'p{60 + i:03d}'); os.makedirs(d); prm = dict(LOCKED, E_soft=5.0)
        if tw: prm[tw[0]] = tw[1]
        json.dump(dict(params=prm), open(os.path.join(d, 'case.json'), 'w')); dirs.append(d)
    d = os.path.join(p, 'human_study/al_v2/pilot_static/p083'); os.makedirs(d); json.dump(dict(params=dict(LOCKED, window_static=True)), open(os.path.join(d, 'case.json'), 'w'))
    pilot = any(tw and tw[0] in h37.PILOT_KEYS and tw[1] is not None and tw[1] is not False for tw in tweaks)
    one_key_set = len({tw[0] if tw else None for tw in tweaks}) == 1          # the same extra key in every case is no difference (the settings check of h24 owns that)
    got = check(dirs + [d]); want = 'FAIL' if pilot or not one_key_set else 'PASS'
    assert got == want, f'R7 says {got}, expected {want} for {tweaks}'


def twin_fixed_pilot_list(dirs):
    """The check before the 2026-11-04 audit: a fixed key list, a key counted only when its value is truthy, no key-set comparison."""
    S = json.load(open(h37.SETTINGS)); leak = []
    for d in dirs:
        rel = os.path.relpath(d, h37.P) + '/'
        if any(rel.startswith(c) and 'pilot' in c for c in S['classes']): continue
        prm = json.load(open(os.path.join(d, 'case.json'))).get('params', {})
        if any(prm.get(k) for k in h37.PILOT_KEYS): leak.append(rel)
    return 'FAIL' if leak else 'PASS'


tweak = st.one_of(st.none(), st.none(), st.tuples(st.sampled_from(h37.PILOT_KEYS), st.sampled_from([0, 1, True, 1e-4, 'from_state'])),
                  st.tuples(st.sampled_from(['physio_dt9', 'new_solver_option']), st.sampled_from([0.01, None])))


@pytest.mark.fe('FE-228')
@settings(max_examples=40)
@given(tweaks=st.lists(tweak, min_size=2, max_size=4))
def test_pilot_options_and_stray_keys_fail_in_production(tmp_path, monkeypatch, tweaks):
    with Box(tmp_path) as root: prop_no_pilot_option_in_production(lambda dirs: status(h37.r7_pilot_keys, dirs)['R7-pilot-keys'], root, monkeypatch, tweaks)


# ====================================================================================================================================
# h37 R11: constants defined in several files agree (FE-229)
# ====================================================================================================================================
R11_FILES = ('scripts/3_cage_case/h14_build_case.py', 'scripts/6_active_learning/h28_physio_prerun.py', '../biocage-evo/ops/fric_compare.py')
NAMES = ('flexion', 'extension', 'LB_right', 'LB_left', 'AR_left', 'AR_right')


def prop_constants_agree(check, root, monkeypatch, values, odd_file, odd_name, odd):
    """Three files define the intact ROM per motion; odd: None (all equal), a number (one value differs in one file), 'absent'."""
    p = guard_tree(root, monkeypatch, {})
    for f in R11_FILES:
        v = dict(zip(NAMES, values)); line = None
        if f == odd_file and odd == 'absent': line = 'INTACT = None  # moved'
        elif f == odd_file and odd is not None: v[odd_name] = odd
        path = os.path.normpath(os.path.join(p, f)); os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, 'w').write('import os\n' + (line or 'INTACT = dict(' + ', '.join(f'{k}={v[k]!r}' for k in NAMES) + ')') + '\n')
    equal = odd is None or (odd != 'absent' and odd == dict(zip(NAMES, values))[odd_name])
    assert check() == ('PASS' if equal else 'FAIL'), f'R11 says {check()} for {"equal" if equal else "different / missing"} constants'


@pytest.mark.fe('FE-229')
@settings(max_examples=60)
@given(values=st.lists(st.sampled_from([0.0713, 0.0717, 0.0905, 0.0907, 0.1009, 0.1286, 0.126]), min_size=6, max_size=6), odd_file=st.sampled_from(R11_FILES),
       odd_name=st.sampled_from(NAMES), odd=st.sampled_from([None, None, 'absent', 0.0713, 0.1009, 0.1287, 0.161]))
def test_constants_defined_in_several_files_must_agree(tmp_path, monkeypatch, values, odd_file, odd_name, odd):
    with Box(tmp_path) as root: prop_constants_agree(lambda: status(h37.r11_constants)['R11-constants'], root, monkeypatch, values, odd_file, odd_name, odd)


@pytest.mark.data
@pytest.mark.fe('FE-229')
def test_intact_rom_constants_agree_today():
    assert status(h37.r11_constants) == {'R11-constants': 'PASS'}           # reads the three production files, writes nothing


# ====================================================================================================================================
# h37 R13: window schedule amplitude = params file = class setting (FE-243)
# ====================================================================================================================================
def prop_window_amplitude(check, root, monkeypatch, built, params, cls, run_dir, has_params=True):
    """built: amplitude in the window schedules; params: physio_rot_rad of the params file; cls: class setting (None = not locked)."""
    p = guard_tree(root, monkeypatch, {CLS: dict(physio_rot_rad=cls) if cls else {}})
    d = os.path.join(p, CLS, run_dir); base = os.path.join(p, CLS, run_dir.split('_gpu')[0])
    for w, a in built.items():
        os.makedirs(os.path.join(d, 'w_' + w)); json.dump(dict(rot_rad=built), open(os.path.join(d, 'w_' + w, 'physio_schedule.json'), 'w'))
    if has_params: json.dump(dict(physio_rot_rad=params), open(base + '_params.json', 'w'))
    want = dict(params, **(cls or {}))                           # the class setting wins
    ok = has_params and all(abs(built[k] - v) <= 1e-9 for k, v in want.items() if k in built)
    assert check([d]) == ('PASS' if ok else 'FAIL'), f'R13 says {check([d])}: schedules {built}, params {params if has_params else "no file"}, class {cls}'


def twin_self_consistent_build(dirs):
    """What existed before 2026-11-05: nothing compared the built windows with the params file; a self-consistent build passed."""
    for d in dirs:
        sch = [json.load(open(os.path.join(d, w, 'physio_schedule.json'))).get('rot_rad') for w in sorted(os.listdir(d)) if w.startswith('w_')]
        if any(s != sch[0] for s in sch): return 'FAIL'
    return 'PASS'


amp = st.fixed_dictionaries(dict(flexion=st.sampled_from([0.035, 0.0507, 0.126]), extension=st.sampled_from([0.050, 0.0507, 0.161])))


@pytest.mark.fe('FE-243')
@settings(max_examples=60)
@given(built=amp, params=amp, cls=st.one_of(st.none(), amp), run_dir=st.sampled_from(['p139', 'p139_gpu2']), has_params=st.sampled_from([True, True, True, False]))
def test_window_amplitude_must_equal_params_and_class(tmp_path, monkeypatch, built, params, cls, run_dir, has_params):
    with Box(tmp_path) as root:
        prop_window_amplitude(lambda dirs: status(h37.r13_window_amplitude, dirs)['R13-window-amplitude'], root, monkeypatch, built, params, cls, run_dir, has_params)


# ====================================================================================================================================
# h37 R14: no pilot friction switch in a production log (FE-265)
# ====================================================================================================================================
def prop_no_pilot_switch_in_production_logs(check, root, monkeypatch, logs):
    """logs: [(set, run dir, window or None, log has the patch-7 switch line, stderr has dropped stiffness entries)]."""
    p = guard_tree(root, monkeypatch, {}); prod = ('physio_fric3', 'physio_fric4', 'physio_rot', 'physio_rot_split2', 'physio_rot_split3', 'physio_rot_split4')
    hit = False
    for set_, dd, win, switch, drops in logs:
        d = os.path.join(p, 'human_study/al_v2', set_, dd, *(['w_' + win] if win else [])); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'case.log'), 'w').write(' step 1\n' + (' BIOCAGE patch 7: stick_memory = 1\n' if switch else '') + ' N O R M A L   T E R M I N A T I O N\n')
        if drops: open(os.path.join(d, 'stderr.log'), 'w').write('CRSSparseMatrix::add: entry outside the profile\n')
        hit |= set_ in prod and (switch or drops) and (win is None or '_gpu' in dd)       # window logs are scanned in the GPU run directories
    assert check() == ('FAIL' if hit else 'PASS'), f'R14 says {check()} for {logs}'


log_entry = st.tuples(st.sampled_from(['physio_fric3', 'physio_rot_split2', 'pilot_holdH', 'physio_fric5']), st.sampled_from(['p062_gpu1', 'p139_gpu2', 'p047']),
                      st.sampled_from([None, 'extension', 'flexion']), st.sampled_from([False, False, True]), st.sampled_from([False, False, False, True]))


@pytest.mark.fe('FE-265')
@settings(max_examples=60)
@given(logs=st.lists(log_entry, min_size=1, max_size=4, unique_by=lambda x: x[:3]))
def test_production_logs_carry_no_pilot_switch(tmp_path, monkeypatch, logs):
    with Box(tmp_path) as root: prop_no_pilot_switch_in_production_logs(lambda: status(h37.r14_patch7_logs)['R14-patch7-logs'], root, monkeypatch, logs)


@pytest.mark.fe('FE-228')
@pytest.mark.fe('FE-229')
@pytest.mark.fe('FE-243')
@pytest.mark.fe('FE-265')
def test_guard_properties_catch_the_state_before_the_guards(tmp_path, monkeypatch):
    always_pass = lambda *a: 'PASS'                              # FE-229 / FE-265: before the guard existed nothing compared / scanned
    with Box(tmp_path) as root: assert_catches(prop_no_pilot_option_in_production, twin_fixed_pilot_list, root, monkeypatch, [None, ('new_solver_option', 0.01)])
    with Box(tmp_path) as root: assert_catches(prop_no_pilot_option_in_production, twin_fixed_pilot_list, root, monkeypatch, [None, ('window_max_ups', 0)])
    with Box(tmp_path) as root: assert_catches(prop_constants_agree, always_pass, root, monkeypatch, [0.1009, 0.1286, 0.0713, 0.0717, 0.0905, 0.0907], R11_FILES[1], 'extension', 0.1287)
    stale, now = dict(flexion=0.035, extension=0.050), dict(flexion=0.126, extension=0.161)
    with Box(tmp_path) as root: assert_catches(prop_window_amplitude, twin_self_consistent_build, root, monkeypatch, stale, now, now, 'p139_gpu2')
    with Box(tmp_path) as root: assert_catches(prop_no_pilot_switch_in_production_logs, always_pass, root, monkeypatch, [('physio_fric3', 'p062_gpu1', 'extension', True, False)])


# ====================================================================================================================================
# h47 restart pilots: one checkpoint for all arms (FE-260), library hash in the launch record (FE-264)
# ====================================================================================================================================
def h47_functions(src, root):
    """build / run of h47 with the platform root redirected and stand-ins for the preflight verdict, the CPU table and the process launch."""
    p = os.path.join(root, 'P'); bld = os.path.join(p, 'h14.py'); os.makedirs(p, exist_ok=True); open(bld, 'w').write(FAKE_H14)
    for rel, txt in (('third_party/FEBio/cbuild_fric/bin/febio4', 'binary'), ('third_party/FEBio/cbuild_fric/lib/libfebiomech.so', 'library 1'), ('human_study/x', '')):
        os.makedirs(os.path.dirname(os.path.join(p, rel)), exist_ok=True); open(os.path.join(p, rel), 'w').write(txt)
    proc = types.SimpleNamespace(wait=lambda: 0, returncode=0)
    fake = dict(P=p, H14=bld, FEBIO_FRIC=os.path.join(p, 'third_party/FEBio/cbuild_fric/bin/febio4'), CNF='cudss.xml',
                h24_preflight=types.SimpleNamespace(sha=h24._sha, check=lambda cd: dict(ok=True, errors=[], warnings=[]), valid=lambda cd: True,
                                                  solver_plugin=h24.solver_plugin),   # 2026-12-09: launch records also name the solver plugin (GUARD-R25)
                cpu_busy=lambda: {c: 0.0 for c in range(8)}, claimed_cores=lambda: set())
    f = extract_source(src, ['build', 'run'], filename=H47)
    f._ns.update(fake)                                         # after the extraction: the script's own imports must not replace the stand-ins
    f._ns['subprocess'] = types.SimpleNamespace(run=subprocess.run, DEVNULL=subprocess.DEVNULL, Popen=lambda *a, **k: proc)   # no solver is started
    f._ns['time'] = types.SimpleNamespace(time=lambda: 0.0, sleep=lambda s: None)
    return p, f._ns['build'], f._ns['run']


def source_run(p, prm):
    """A finished insertion run with its t 3.5 checkpoint (class pilot_holdA, GPU run directory)."""
    src = os.path.join(p, 'human_study/al_v2/pilot_holdA/p062_gpu1'); os.makedirs(os.path.dirname(src))
    json.dump(prm, open(os.path.join(p, 'human_study/al_v2/pilot_holdA/p062_params.json'), 'w'))
    subprocess.run([sys.executable, os.path.join(p, 'h14.py'), os.path.join(p, 'human_study/al_v2/pilot_holdA/p062_params.json'), src], check=True)
    for n in ('case.dmp', 'case.xplt'): open(os.path.join(src, n), 'w').write(n)
    open(os.path.join(src, 'launched_feb.sha256'), 'w').write(h24._sha(os.path.join(src, 'case.feb')))
    return src


def prop_arms_share_the_checkpoint(src_code, root, arms):
    """arms {name: [key=json ...]}: an arm whose keys change the deck is refused; every accepted arm has the source deck byte for byte
    and the SAME checkpoint file (hard link), so the arms differ in the window treatment only."""
    p, build, _ = h47_functions(src_code, root); src = source_run(p, dict(E_soft=5.0, physio_rot_rad=dict(extension=0.161)))
    for name, extra in arms.items():
        cd = os.path.join(p, 'human_study/al_v2/pilot_holdH', 'p062_' + name); changes_deck = any(kv.startswith('E_soft=') and kv != 'E_soft=5.0' for kv in extra)
        try: build(cd, src, extra); refused = False
        except SystemExit: refused = True
        assert refused == changes_deck, f'arm {name} {extra}: {"refused" if refused else "accepted"}, deck {"changed" if changes_deck else "unchanged"}'
        if refused: assert not os.path.exists(os.path.join(cd, 'case.dmp')), 'a refused arm received the checkpoint'
        else:
            assert open(os.path.join(cd, 'case.feb'), 'rb').read() == open(os.path.join(src, 'case.feb'), 'rb').read()
            assert os.path.samefile(os.path.join(cd, 'case.dmp'), os.path.join(src, 'case.dmp')), 'the arm does not start from the source checkpoint'
            assert open(os.path.join(cd, 'launched_feb.sha256')).read() == open(os.path.join(src, 'launched_feb.sha256')).read()


def prop_launch_record_names_the_library(src_code, root, lib_a, lib_b, env, window):
    """Two launches with the same binary and different library content: the launch record must tell them apart."""
    p, build, run = h47_functions(src_code, root); src = source_run(p, dict(E_soft=5.0, physio_rot_rad={window: 0.161}))
    cd = os.path.join(p, 'human_study/al_v2/pilot_holdH/p062_sm'); build(cd, src, ['restart_env=' + json.dumps(env)])
    open(os.path.join(cd, 'w_' + window, 'case.log'), 'w').write(' N O R M A L   T E R M I N A T I O N\n')
    lib = os.path.join(p, 'third_party/FEBio/cbuild_fric/lib/libfebiomech.so'); rec = []
    for content in (lib_a, lib_b):
        open(lib, 'wb').write(content); run(cd, 3, 2, window)
        rec.append(json.load(open(os.path.join(cd, 'launch' + ('' if window == 'extension' else '_' + window) + '.json'))))
        assert rec[-1].get('lib_sha256') == h24._sha(lib), 'the launch record does not carry the hash of the library that was used'
        assert rec[-1]['env'].get('CUDA_VISIBLE_DEVICES') == '3' and all(rec[-1]['env'].get(k) == str(v) for k, v in env.items()), 'the treatment switches are not in the launch record'
    assert (rec[0].get('lib_sha256') == rec[1].get('lib_sha256')) == (lib_a == lib_b) and rec[0]['febio_sha256'] == rec[1]['febio_sha256']


H47_NO_DECK_CHECK = lambda: mutant(H47_SRC, 'if a != b: sys.exit(', 'if False: sys.exit(')
H47_BINARY_HASH_ONLY = lambda: mutant(H47_SRC, "lib_sha256=h24_preflight.sha(os.path.join(P, 'third_party/FEBio/cbuild_fric/lib/libfebiomech.so')), ", '')
arm_keys = st.lists(st.sampled_from(['restart_env={"BIOCAGE_STICK_MEMORY": "1"}', 'restart_env={"BIOCAGE_CAGE_LAUGON": "0.2,10"}', 'window_min_residual=1e-4', 'E_soft=5.0', 'E_soft=7.5']), max_size=2, unique_by=lambda kv: kv.split('=')[0])


@pytest.mark.fe('FE-260')
@settings(max_examples=6)
@given(arms=st.dictionaries(st.sampled_from(['ctl', 'sm', 'smR', 'al']), arm_keys, min_size=1, max_size=3))
def test_restart_arms_start_from_one_checkpoint(tmp_path, arms):
    with Box(tmp_path) as root: prop_arms_share_the_checkpoint(H47_SRC, root, arms)


@pytest.mark.fe('FE-264')
@settings(max_examples=6)
@given(lib_a=st.binary(min_size=1, max_size=16), lib_b=st.binary(min_size=1, max_size=16), window=st.sampled_from(['extension', 'flexion']),
       env=st.sampled_from([{}, {'BIOCAGE_STICK_MEMORY': '1'}, {'BIOCAGE_CAGE_LAUGON': '0.2,10'}]))
def test_launch_record_carries_the_library_hash(tmp_path, lib_a, lib_b, env, window):
    with Box(tmp_path) as root: prop_launch_record_names_the_library(H47_SRC, root, lib_a, lib_b, env, window)


@pytest.mark.fe('FE-260')
@pytest.mark.fe('FE-264')
def test_restart_pilot_properties_catch_the_original_gaps(tmp_path):
    with Box(tmp_path) as root: assert_catches(prop_arms_share_the_checkpoint, H47_NO_DECK_CHECK(), root, {'sm': ['E_soft=7.5']})
    with Box(tmp_path) as root: assert_catches(prop_launch_record_names_the_library, H47_BINARY_HASH_ONLY(), root, b'unfixed library', b'fixed library', {'BIOCAGE_STICK_MEMORY': '1'}, 'extension')
