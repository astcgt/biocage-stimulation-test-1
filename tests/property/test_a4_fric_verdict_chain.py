"""Friction verdict chain (biocage-evo/ops/fric_compare.py): run directory, evaluation point, no pass by absence, stop classes.

Fixed errors behind these properties (DECISIONS 2026-11-03 22:30 ... 2026-11-06):
  FE-209  the intact-ROM evaluation read the first directory that starts with the design id = the build copy that never ran
          (p110 instead of p110_gpu3): 'rom_error' on 76 rows and a pass by absence for every GPU-run design;
  FE-212  a window flagged non-monotonic was discarded and the design judged on the rest (p072 passed, extension 0.55 mm posterior);
  FE-214  a required window that stopped with ERROR was classed as an observation gap, not as a computability gap;
  FE-223  operator precedence in the ROM interpolation: TypeError when the first valid state is already past the intact ROM;
  FE-224  every stopped insertion run was attributed to the C3 release impact, also the ones that stopped before t 3;
  FE-232  an inline comment swallowed the interpolation fraction: every window ended in 'rom_error';
  FE-234  the intact-ROM point was applied to every window, although the rule is 'the 1.5 N m state when the window transmits it,
          the intact-ROM state only otherwise';
  FE-254  a count of windows over the limit used the ROM state for flexion.

How the production code is reached
  fric_compare.py does its work at import (it scans the run tree, runs e04 and writes result files), and the verdict logic is in the
  script body, not in functions. The test therefore executes the production statements themselves, one by one, in a sandbox:
  the three path constants (E, R, OUT) point to a generated temporary tree, the worker pool is replaced by a serial call of the
  production function `one`, and the e04 read-out (a subprocess) is replaced by a stand-in that writes the 1.5 N m state of the
  generated window. Nothing of the script body is copied here; `open` is guarded so that no statement can write outside the sandbox.
  The buggy twins are the production source with the one historical mistake put back (a text replacement that must apply).
"""
import ast, json, os, shutil, tempfile, types
import numpy as np
import pytest
from hypothesis import given, settings, strategies as st
from _harness import E, P, RES, load_module, extract, extract_source, assert_catches

METHODS = os.path.join(E, 'methods')
e03 = load_module(os.path.join(METHODS, 'e03_mu_req.py'), extra_sys_path=(os.path.join(E, 'common'),))
e04 = load_module(os.path.join(METHODS, 'e04_dislocation.py'), extra_sys_path=(os.path.join(E, 'common'),))
FC = os.path.join(E, 'ops', 'fric_compare.py')
SRC = open(FC, encoding='utf-8').read()
K = extract(FC, ['INTACT', 'LIM_ANY', 'LIM_POST', 'GREY_LO', 'GREY_HI', 'REQ', '_ev'], allow_calls=('INTACT',))
REQ = K.REQ
N, T0, TP = 10, 3.5, 4.0
TIMES = [round(T0 + (TP - T0) * i / N, 6) for i in range(1, N + 1)]


# ---- sandbox execution of the production script -------------------------------------------------------------------------------------
_PLANS = {}


def _plan(src):
    """[(kind, code)] for the top-level statements of the script up to the statement that writes verdicts.json."""
    if src not in _PLANS:
        plan, closed = [], False
        for node in ast.parse(src).body:
            tg = {t.id for t in getattr(node, 'targets', []) if isinstance(t, ast.Name)}
            seg = ast.get_source_segment(src, node) or ''
            if tg & {'E', 'R', 'OUT'} or seg.startswith('sys.path.insert'): continue      # paths: given by the sandbox
            if isinstance(node, ast.With): plan.append(('pool', None)); continue           # worker pool -> serial call of `one`
            if tg == {'tied'}: plan.append(('tied', None)); continue                       # tied reference table: not needed for the verdict
            plan.append(('exec', compile(ast.Module(body=[node], type_ignores=[]), FC, 'exec')))
            if seg.startswith('json.dump(verd'): closed = True; break                      # the summary prints after it are not run
        kinds = [k for k, _ in plan]
        assert closed and kinds.count('pool') == 1 and kinds.count('tied') == 1, 'fric_compare.py changed its layout: adapt the sandbox'
        _PLANS[src] = plan
    return _PLANS[src]


def run_fric_compare(root, e04_of, src=SRC):
    """Run the production statements on the tree root/al_v2; -> (rows of compare.json, verdicts without _meta)."""
    al = os.path.join(root, 'al_v2') + os.sep; out = os.path.join(root, 'fric'); os.makedirs(out, exist_ok=True)
    # 2026-12-15 (QA D-20261215-12): the small-step block (pending item 39 b) reads three registered read-outs from OUT. The generated trees hold no
    # small-step windows, so the sandbox gets read-outs that give an empty whitelist (step verdict not 通過): the production statements run unchanged.
    for f_, x_ in (('mu03_dt_pilot2_p104.json', {'verdict': 'sandbox'}), ('mu03_dt_ext.json', {'classes': {}}), ('mu03_dt_step.json', {'verdict': 'sandbox', 'new_windows': []})):
        json.dump(x_, open(os.path.join(out, f_), 'w'))

    def guarded_open(path, mode='r', *a, **k):
        if any(c in mode for c in 'wax+') and not os.path.abspath(path).startswith(os.path.abspath(root) + os.sep):
            raise RuntimeError(f'sandbox: a statement tried to write outside the sandbox: {path}')
        return open(path, mode, *a, **k)

    def fake_run(cmd, **kw):                                   # stand-in of methods/e04_dislocation.py <window dir> <out.json>
        json.dump(e04_of(cmd[-2]), open(cmd[-1], 'w')); return types.SimpleNamespace(returncode=0, stderr='')

    ns = dict(__name__='_sandbox_', E=E, R=al, OUT=out, open=guarded_open)
    for kind, code in _plan(src):
        if kind == 'pool':
            ns['subprocess'] = types.SimpleNamespace(run=fake_run); ns['files'] = [f for f in map(ns['one'], ns['wds']) if f]
        elif kind == 'tied': ns['tied'] = {}
        else: exec(code, ns)
    return ns['rows'], {k: v for k, v in ns['verd'].items() if not k.startswith('_')}


def mutant(old, new, count=1):
    """The production source with one historical mistake put back."""
    assert SRC.count(old) == count, f'fric_compare.py no longer contains {old!r}: rewrite this buggy twin'
    return SRC.replace(old, new)


# ---- generated window runs ----------------------------------------------------------------------------------------------------------
def moments(s):
    if s['jm']: return [1500.0 * i / s['jm'] for i in range(1, N + 1)]                       # exactly 1500 N mm at state jm
    return [600.0 * min(i, 6) / 6 * (1 - (0.04 * max(0, i - 6) if s.get('drop') else 0)) for i in range(1, N + 1)]   # saturates at 600 N mm (friction)


def rotations(s, name):
    r0 = K.INTACT[name]
    if s['jr']: return [r0 if i == s['jr'] else r0 * i / s['jr'] for i in range(1, N + 1)]   # exactly the intact ROM at state jr
    return [0.8 * r0 * i / N for i in range(1, N + 1)]


def write_window(wd, name, s):
    """A window run directory as FEBio leaves it: drive.txt (joint moment), C3pot.txt (C3 rotation), node logs, log, plot file."""
    os.makedirs(wd); n = s['n']; M = moments(s); th = rotations(s, name)
    json.dump(dict(control='rotation', target_moment_Nmm=1500.0, windows=[dict(name=name, dof='Ry', sign=1, t0=T0, t_peak=TP, t1=TP)]),
              open(os.path.join(wd, 'physio_schedule.json'), 'w'))
    rows = lambda body: ''.join(f'*Step  = 1\n*Time  = {TIMES[i]!r}\n*Data  = x\n{body(i)}\n' for i in range(n))
    open(os.path.join(wd, 'drive.txt'), 'w').write(rows(lambda i: f'1,0,0,0,0,{M[i]!r},0'))
    open(os.path.join(wd, 'C3pot.txt'), 'w').write(rows(lambda i: f'2,0,0,0,0,{th[i]!r},0,0,0,-100,0,0,0'))
    open(os.path.join(wd, 'cage_nodes.txt'), 'w').write(rows(lambda i: f'11,{-s["post"][i]!r},0,0\n12,{-s["post"][i]!r},0,0'))
    open(os.path.join(wd, 'C4_endplate_nodes.txt'), 'w').write(rows(lambda i: '21,0,0,0'))
    tail = {'ran': ' N O R M A L   T E R M I N A T I O N' if n == N else ' E R R O R   T E R M I N A T I O N', 'running': ''}[s['state']]
    open(os.path.join(wd, 'case.log'), 'w').write(''.join(f' Nonlinear solution status: time= {t}\n' for t in TIMES[:n]) + tail + '\n')
    open(os.path.join(wd, 'case.xplt'), 'w').close()


def e04_result(name, s):
    """What e04 reports for the window: the 1.5 N m state when the window transmits that moment, else the last state."""
    n = s['n']
    if n == 0: return {name: 'missing'}
    reached = bool(s['jm']) and s['jm'] <= n; k = (s['jm'] if reached else n) - 1
    return {name: dict(target_reached=reached, M_at_target=1500.0 if reached else moments(s)[k], cage_translation_tied_mm=[-s['post'][k], 0.0, 0.0],
                       mu_squeeze=0.1, window_check=dict(n_rows=n, n_invalid=0, monotonic=not s.get('drop'), complete=n == N))}


def build_tree(root, designs, set_='physio_fric3', build_copy=()):
    """designs {run dir name: {window: spec}} -> tree under root/al_v2/<set>; build_copy: ids that also have the never-run build directory."""
    spec_of = {}
    for dd, wins in designs.items():
        for name, s in wins.items():
            if s['state'] == 'absent': continue
            wd = os.path.join(root, 'al_v2', set_, dd, 'w_' + name); write_window(wd, name, s); spec_of[wd] = (name, s)
    for p in build_copy:                                        # the build copy: deck and window restarts, never run (no log, no output)
        for name in REQ:
            wd = os.path.join(root, 'al_v2', set_, p, 'w_' + name); os.makedirs(wd); open(os.path.join(wd, 'restart.feb'), 'w').close()
        open(os.path.join(root, 'al_v2', set_, p, 'case.feb'), 'w').close()
    return lambda w: dict(case=w, windows=e04_result(*spec_of[os.path.normpath(w)]))


# ---- the rule, stated independently of the script (PI 2026-11-03 / 11-04 / 11-05 / 11-10) -------------------------------------------
def eval_state(s):
    """(evaluation point, posterior translation there) of a generated window; (None, None) when it reached neither point."""
    if s['state'] != 'ran' or s['n'] == 0: return None, None
    if s['jm'] and s['jm'] <= s['n']: return '1.5Nm', s['post'][s['jm'] - 1]              # transmits 1.5 N m: judged there, whatever happens later
    if s['jr'] and s['jr'] <= s['n']: return 'ROM', s['post'][s['jr'] - 1]                # only otherwise: the intact-ROM state
    return None, None


def expected_verdict(wins):
    ev = {w: eval_state(s) for w, s in wins.items()}
    if any(p is not None and (abs(p) > K.LIM_ANY or p > K.GREY_HI) for _, p in ev.values()): return 'fail'
    if any(ev.get(w, (None, None))[0] is None for w in REQ): return 'open'                # no pass by absence
    if any(p is not None and K.GREY_LO <= p <= K.GREY_HI for _, p in ev.values()): return 'grey'
    return 'pass'


# ---- the properties, written once ---------------------------------------------------------------------------------------------------
def prop_design_verdict(src, root, dd, wins, build_copy=False):
    p = dd[:4]; rows, verd = run_fric_compare(root, build_tree(root, {dd: wins}, build_copy=(p,) if build_copy else ()), src)
    ran = {w: s for w, s in wins.items() if s['state'] == 'ran'}
    for w, s in ran.items():
        if s['n'] == 0: continue
        r = [x for x in rows if x['design'] == p and x['window'] == w and 'note' not in x]
        assert len(r) == 1 and r[0]['case_dir'] == dd, f'{w}: the row does not come from the directory that ran ({[x.get("case_dir") for x in r]})'
        assert 'rom_error' not in r[0], f'{w}: the intact-ROM evaluation failed on a window that ran: {r[0].get("rom_error")}'
    if not ran:
        assert p not in verd, 'a design without any finished window has a verdict'; return
    d = verd[p]
    for w, s in ran.items():
        point, post = eval_state(s); x = d['windows'].get(w)
        assert x is not None, f'{w}: a finished window is missing from the verdict record (dropped)'
        assert x['eval_point'] == point, f'{w}: evaluation point {x["eval_point"]}, rule says {point}'
        assert x['usable'] == (point is not None)
        if point: assert abs((x['post_at_1p5Nm'] if point == '1.5Nm' else x['post_at_rom']) - post) < 1e-9
    want = expected_verdict(ran)
    assert d['verdict'] == want, f'verdict {d["verdict"]}, rule says {want} ({ {w: eval_state(s) for w, s in ran.items()} })'
    if d['verdict'] in ('pass', 'grey'):
        assert all(w in d['windows'] and d['windows'][w]['usable'] for w in REQ) and not d['missing'], 'pass without both required windows'
    if d['verdict'] == 'open':
        died = any(w in ran and ran[w]['n'] < N for w in d['missing'])        # a required window that STOPPED (ERROR) before its evaluation point
        assert bool(d.get('computability')) == died, f'computability {d.get("computability")} but stopped-with-ERROR is {died} (missing {d["missing"]})'


def prop_removing_a_window_never_helps(src, root, dd, wins, gone):
    """Metamorphic form of 'no pass by absence': without one required window the design is never pass or grey."""
    less = {w: s for w, s in wins.items() if w != gone}
    _, verd = run_fric_compare(root, build_tree(root, {dd: less}), src)
    assert verd.get(dd[:4], {}).get('verdict') not in ('pass', 'grey'), f'the design passes without its {gone} window'


def prop_stop_phase(src, root, runs):
    """runs {run dir name: last time in the insertion log}: stop phase and reason follow the stop time (before / from t 3)."""
    for dd, t in runs.items():
        d = os.path.join(root, 'al_v2', 'physio_fric3', dd); os.makedirs(d)
        open(os.path.join(d, 'case.log'), 'w').write(f'Time = 1.0\nTime = {t!r}\n E R R O R   T E R M I N A T I O N\n')
    _, verd = run_fric_compare(root, lambda w: {}, src)
    for p in {dd[:4] for dd in runs}:
        t = max(v for dd, v in runs.items() if dd[:4] == p); d = verd[p]
        assert d['verdict'] == 'open' and d['computability'] and abs(d['t_end'] - t) < 1e-12
        assert d['stop_phase'] == ('static_release' if t < 3.0 else 'c3_release_impact'), f't_end {t}: stop phase {d["stop_phase"]}'
        assert ('static release' in d['open_reason']) == (t < 3.0) and ('release impact, DECISIONS' in d['open_reason']) == (t >= 3.0)


def prop_rom_interpolation(impl, wd, name, q, alpha, beta, n):
    """C3 rotation = intact ROM x i / q at state i; posterior translation = alpha x rotation + beta: the read-out at the intact ROM is known."""
    r0 = K.INTACT[name]
    try: r = impl(wd, name)
    except Exception as ex: raise AssertionError(f'the intact-ROM read-out raised {type(ex).__name__}: {ex} (the script turns this into rom_error)')
    th = [r0 * i / q for i in range(1, n + 1)]; k = next((i for i, x in enumerate(th) if x >= r0), None)
    assert r['rom_reached'] == (k is not None)
    if k is None: assert abs(r['post_at_rom'] - (alpha * th[-1] + beta)) < 1e-9; return
    want = alpha * (th[0] if k == 0 else r0) + beta                          # first state already past the ROM: that state itself
    assert np.isfinite(r['post_at_rom']) and abs(r['post_at_rom'] - want) < 1e-9, f'post_at_rom {r["post_at_rom"]}, expected {want}'
    assert abs(r['u_h_at_rom'] - abs(want)) < 1e-9 and TIMES[max(k - 1, 0)] - 1e-12 <= r['t_rom'] <= TIMES[k] + 1e-12


def prop_eval_point(ev, r):
    """_ev: the 1.5 N m read-out whenever the window transmits 1.5 N m; the intact-ROM read-out only otherwise."""
    point, post, uh = ev(r)
    if r.get('fric_reached'): assert (point, post, uh) == ('1.5Nm', r.get('fric_posterior_mm'), r.get('fric_translation_mm'))
    elif r.get('rom_reached'): assert (point, post, uh) == ('ROM', r.get('post_at_rom'), r.get('u_h_at_rom'))
    else: assert (point, post, uh) == (None, None, None)


# ---- buggy twins: the production source with the historical mistake put back ---------------------------------------------------------
BUG_FIRST_DIR = lambda: mutant('''cd = R + f"{r['set']}/{r['case_dir']}/w_{r['window']}"''',
                               '''cd = sorted(glob.glob(R + f"{r['set']}/{r['design']}*"))[0] + f"/w_{r['window']}"''')
ABSENCE = ("d['verdict'] = 'fail' if d['reasons'] else ('open' if d['missing'] else ('grey' if d.get('grey') else 'pass'))",
           "d['verdict'] = 'fail' if d['reasons'] else ('grey' if d.get('grey') else 'pass')")
BUG_PASS_BY_ABSENCE = lambda: mutant(*ABSENCE)
BUG_DROP_NON_MONOTONIC = lambda: mutant(*ABSENCE).replace(
    "    if r['set'] in FALLBACK_ONLY: continue", "    if not (r.get('window_check') or {}).get('monotonic', True): continue\n    if r['set'] in FALLBACK_ONLY: continue", 1)
BUG_NO_TERMINATION = lambda: mutant("if died: d['computability'] = True", "if False: d['computability'] = True")
BUG_ALWAYS_IMPACT = lambda: mutant('if t_end < 3.0 else', 'if False else', count=2)
BUG_ROM_EVERY_WINDOW = lambda: mutant("ev_point = '1.5Nm' if r['fric_reached'] else ('ROM' if r.get('rom_reached') else None)",
                                      "ev_point = 'ROM' if r.get('rom_reached') else ('1.5Nm' if r['fric_reached'] else None)")
BUG_PRECEDENCE = lambda: mutant('a, b = (pts[k - 1], pts[k]) if k > 0 else (pts[k], pts[k]);', 'a, b = pts[k - 1], pts[k] if k > 0 else (pts[k], pts[k]);')
BUG_FRACTION_COMMENTED = lambda: mutant('; fr = (R0 - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 0', '   # fr = (R0 - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 0')


def rom_impl(src=SRC): return extract_source(src, ['at_intact_rom', 'INTACT'], inject=dict(e3=e03, e4=e04, np=np), filename=FC, allow_calls=('INTACT',)).at_intact_rom


def twin_ev_rom_first(r):
    """Before 2026-11-05: the intact-ROM state was judged on every window that reached it."""
    if r.get('rom_reached'): return 'ROM', r.get('post_at_rom'), r.get('u_h_at_rom')
    if r.get('fric_reached'): return '1.5Nm', r.get('fric_posterior_mm'), r.get('fric_translation_mm')
    return None, None, None


# ---- generated inputs ---------------------------------------------------------------------------------------------------------------
SAFE = [0.1, 0.3, 0.44, -0.3, -0.9]                                                    # mm, within the limits
POSTS = SAFE * 4 + [0.46, 0.5, 0.54, 0.56, 0.8, 1.2, -1.1]                             # all clear of a limit by >= 0.01 (interpolated read-outs)
EDGES = [K.GREY_LO, K.GREY_HI, K.GREY_HI + 1e-7, K.GREY_LO - 1e-7, K.LIM_ANY, -K.LIM_ANY, -K.LIM_ANY - 1e-7]   # exactly on a limit: 1.5 N m state only (read as is)


@st.composite
def window(draw, state=None):
    s = dict(state=state or draw(st.sampled_from(['ran'] * 10 + ['absent', 'running'])), n=draw(st.sampled_from([N] * 9 + [6, 2, 0])),
             jm=draw(st.sampled_from([None] * 4 + [1, 3, 5, 8, N])), jr=draw(st.sampled_from([None, 1, 4, 7, N, 1, 4, 7, N])),
             post=draw(st.lists(st.sampled_from(POSTS), min_size=N, max_size=N)), drop=draw(st.booleans()))
    edge = draw(st.sampled_from([None] * 6 + EDGES))
    if edge is not None and s['jm']: s['post'][s['jm'] - 1] = edge
    return s


@st.composite
def design(draw, state=None):
    wins = {w: draw(window(state)) for w in REQ}
    if draw(st.sampled_from([False, False, True])): wins['LB_right'] = draw(window(state))
    return draw(st.sampled_from(['p110', 'p110_gpu3', 'p047_gpu0'])), wins


class Box:
    """A fresh sandbox directory per generated example."""
    def __init__(self, base): self.base = str(base)
    def __enter__(self): self.d = tempfile.mkdtemp(dir=self.base); return self.d
    def __exit__(self, *a): shutil.rmtree(self.d, ignore_errors=True)


# ---- production code must satisfy the properties ------------------------------------------------------------------------------------
@pytest.mark.fe('FE-209')
@pytest.mark.fe('FE-212')
@pytest.mark.fe('FE-214')
@pytest.mark.fe('FE-234')
@settings(max_examples=120)
@given(dw=design(), copy=st.booleans())
def test_design_verdict_follows_the_rule(tmp_path, dw, copy):
    """Run directory, evaluation point per window, limits (also exactly on them), missing / stopped / unfinished windows, build copy."""
    dd, wins = dw
    with Box(tmp_path) as root: prop_design_verdict(SRC, root, dd, wins, build_copy=copy and dd != 'p110')


@pytest.mark.fe('FE-212')
@settings(max_examples=30)
@given(dw=design(state='ran'), gone=st.sampled_from(REQ))
def test_no_pass_without_both_required_windows(tmp_path, dw, gone):
    dd, wins = dw
    with Box(tmp_path) as root: prop_removing_a_window_never_helps(SRC, root, dd, wins, gone)


@pytest.mark.fe('FE-224')
@settings(max_examples=30)
@given(runs=st.dictionaries(st.sampled_from(['p039', 'p039_gpu2', 'p064_gpu1', 'p048', 'p048_gpu5']),
                            st.one_of(st.sampled_from([2.233, 2.931, 2.9999999, 3.0, 3.005, 3.34]), st.floats(0.5, 3.49)), min_size=1, max_size=4))
def test_insertion_stop_phase_follows_the_stop_time(tmp_path, runs):
    with Box(tmp_path) as root: prop_stop_phase(SRC, root, runs)


@pytest.mark.fe('FE-223')
@pytest.mark.fe('FE-232')
@settings(max_examples=60)
@given(name=st.sampled_from(REQ), q=st.one_of(st.sampled_from([0.5, 1.0, 1.5, 9.5, 10.0]), st.floats(0.3, 12.0)), alpha=st.floats(-8.0, 8.0),
       beta=st.floats(-0.5, 0.5), n=st.integers(1, N))
def test_rom_read_out_is_the_interpolated_state(tmp_path, name, q, alpha, beta, n):
    """Includes q <= 1: the first valid state is already past the intact ROM (index 0)."""
    with Box(tmp_path) as root:
        s = dict(state='ran', n=n, jm=None, jr=None); r0 = K.INTACT[name]
        s['post'] = [alpha * r0 * i / q + beta for i in range(1, N + 1)]; wd = os.path.join(root, 'w')
        write_window(wd, name, s)
        open(os.path.join(wd, 'C3pot.txt'), 'w').write(''.join(f'*Time  = {TIMES[i]!r}\n2,0,0,0,0,{r0 * (i + 1) / q!r},0,0,0,-100,0,0,0\n' for i in range(n)))
        prop_rom_interpolation(rom_impl(), wd, name, q, alpha, beta, n)


@pytest.mark.fe('FE-234')
@given(r=st.fixed_dictionaries(dict(fric_reached=st.sampled_from([True, False, None]), rom_reached=st.sampled_from([True, False, None]),
                                    fric_posterior_mm=st.floats(-2, 2), fric_translation_mm=st.floats(0, 2), post_at_rom=st.floats(-2, 2), u_h_at_rom=st.floats(0, 2))))
def test_eval_point_function(r):
    prop_eval_point(K._ev, r)


# ---- the properties must catch the original bugs ------------------------------------------------------------------------------------
W = lambda **k: dict(dict(state='ran', n=N, jm=None, jr=7, post=[0.2] * N, drop=False), **k)


@pytest.mark.fe('FE-209')
@pytest.mark.fe('FE-212')
@pytest.mark.fe('FE-214')
@pytest.mark.fe('FE-224')
@pytest.mark.fe('FE-234')
def test_verdict_properties_catch_the_original_bugs(tmp_path):
    def caught(prop, src, *witness, **kw):
        with Box(tmp_path) as root: assert_catches(prop, src, root, *witness, **kw)
    ok = {'flexion': W(jm=5), 'extension': W()}
    caught(prop_design_verdict, BUG_FIRST_DIR(), 'p110_gpu3', ok, build_copy=True)                        # p110 (build copy) read instead of p110_gpu3
    p072 = {'flexion': W(jm=5), 'extension': W(post=[0.2] * 6 + [0.56] * 4, drop=True)}                    # extension 0.56 mm posterior at the ROM, |M| drops
    caught(prop_design_verdict, BUG_DROP_NON_MONOTONIC(), 'p072_gpu1', p072)
    caught(prop_design_verdict, BUG_PASS_BY_ABSENCE(), 'p072_gpu1', {'flexion': W(jm=5), 'extension': W(jr=None)})
    caught(prop_removing_a_window_never_helps, BUG_PASS_BY_ABSENCE(), 'p072_gpu1', ok, 'extension')
    caught(prop_design_verdict, BUG_NO_TERMINATION(), 'p066_gpu2', {'flexion': W(n=2), 'extension': W()})  # flexion stopped with ERROR at state 2
    caught(prop_stop_phase, BUG_ALWAYS_IMPACT(), {'p039_gpu2': 2.233})
    flex = {'flexion': W(jm=4, jr=8, post=[0.1] * 4 + [0.9] * 6), 'extension': W()}                        # fine at 1.5 N m, 0.9 mm when held to the ROM
    caught(prop_design_verdict, BUG_ROM_EVERY_WINDOW(), 'p014_gpu0', flex)
    assert_catches(prop_eval_point, twin_ev_rom_first, dict(fric_reached=True, rom_reached=True, fric_posterior_mm=0.1, fric_translation_mm=0.1, post_at_rom=0.9, u_h_at_rom=0.9))


@pytest.mark.fe('FE-223')
@pytest.mark.fe('FE-232')
def test_rom_properties_catch_the_original_bugs(tmp_path):
    def window_dir(root, q, n=N):
        s = dict(state='ran', n=n, jm=None, jr=None, post=[2.0 * K.INTACT['flexion'] * i / q + 0.1 for i in range(1, N + 1)]); wd = os.path.join(root, 'w')
        write_window(wd, 'flexion', s)
        open(os.path.join(wd, 'C3pot.txt'), 'w').write(''.join(f'*Time  = {TIMES[i]!r}\n2,0,0,0,0,{K.INTACT["flexion"] * (i + 1) / q!r},0,0,0,-100,0,0,0\n' for i in range(n)))
        return wd
    with Box(tmp_path) as root:                                # first state already past the ROM (k == 0): TypeError before the 2026-11-04 fix
        assert_catches(prop_rom_interpolation, rom_impl(BUG_PRECEDENCE()), window_dir(root, 0.5), 'flexion', 0.5, 2.0, 0.1, N)
    with Box(tmp_path) as root:                                # the fraction commented out: every window that reaches the ROM raises
        assert_catches(prop_rom_interpolation, rom_impl(BUG_FRACTION_COMMENTED()), window_dir(root, 4.5), 'flexion', 4.5, 2.0, 0.1, N)


# ---- the invariants on today's result files -----------------------------------------------------------------------------------------
def over_limit(x, point):
    """True when the read-out of a window at the given evaluation point is over the limit (1 mm any direction / 0.55 mm posterior)."""
    uh, post = (x['u_h_at_1p5Nm'], x['post_at_1p5Nm']) if point == '1.5Nm' else (x['u_h_at_rom'], x['post_at_rom'])
    return uh > K.LIM_ANY or post > K.GREY_HI


def check_verdict_file(verd, rows):
    """Problems in a verdicts.json / compare.json pair (empty list = the invariants hold)."""
    bad = []; row = {(r['set'], r.get('case_dir'), r['window']): r for r in rows if 'note' not in r}
    for p, d in verd.items():
        if p.startswith('_'): continue
        if d['verdict'] in ('pass', 'grey') and not all(w in d['windows'] and d['windows'][w].get('usable') and d['windows'][w].get('eval_point') for w in REQ):
            bad.append(f'{p}: {d["verdict"]} without both required windows at an evaluation point')        # FE-212
        for w, x in d['windows'].items():
            if bool(x.get('usable')) != (x.get('eval_point') is not None): bad.append(f'{p} {w}: usable {x.get("usable")} with eval_point {x.get("eval_point")}')
            own = not x.get('fallback') and not x.get('inherited_from'); r = row.get((x.get('set'), x.get('case_dir'), w)) if own else None
            if r is not None:
                if 'rom_error' in r and d['verdict'] in ('pass', 'grey') and not r.get('fric_reached'): bad.append(f'{p} {w}: {d["verdict"]} on a window whose ROM evaluation failed')   # FE-209
                want = '1.5Nm' if r.get('fric_reached') else ('ROM' if r.get('rom_reached') else None)                                                                    # FE-234
                if x.get('eval_point') != want: bad.append(f'{p} {w}: eval_point {x.get("eval_point")}, the window row says {want}')
            if x.get('eval_point') and bool(x.get('bad')) != over_limit(x, x['eval_point']):                                                                              # FE-254
                bad.append(f'{p} {w}: counted as {"over" if x.get("bad") else "within"} the limit, its {x["eval_point"]} read-out says otherwise')
    if rows and all('rom_error' in r for r in rows if 'note' not in r): bad.append('every window row ends in rom_error')                                                  # FE-232
    return bad


def _files():
    f = [os.path.join(RES, 'fric', n) for n in ('verdicts.json', 'compare.json')]
    if not all(os.path.exists(x) for x in f): pytest.skip('results/method/fric/verdicts.json or compare.json is absent')
    return [json.load(open(x)) for x in f]


@pytest.mark.data
@pytest.mark.fe('FE-209')
@pytest.mark.fe('FE-212')
@pytest.mark.fe('FE-232')
@pytest.mark.fe('FE-234')
@pytest.mark.fe('FE-254')
def test_result_files_keep_the_verdict_invariants():
    verd, rows = _files()
    assert not check_verdict_file(verd, rows), check_verdict_file(verd, rows)[:10]
    n_over = sum(bool(x.get('bad')) for p, d in verd.items() if not p.startswith('_') for x in d['windows'].values())
    assert n_over == sum(over_limit(x, x['eval_point']) for p, d in verd.items() if not p.startswith('_') for x in d['windows'].values() if x.get('eval_point'))


@pytest.mark.data
@pytest.mark.fe('FE-209')
def test_window_rows_point_to_directories_that_ran():
    """Fixed sample of 20 rows of compare.json: the window directory of the row has a finished log and a plot file."""
    _, rows = _files(); rows = sorted((r for r in rows if 'note' not in r), key=lambda r: (r['set'], r['case_dir'], r['window']))
    al = os.path.join(P, 'human_study', 'al_v2')
    sample = rows[::max(1, len(rows) // 20)][:20]; seen = 0
    for r in sample:
        wd = os.path.join(al, r['set'], r['case_dir'], 'w_' + r['window'])
        if not os.path.isdir(os.path.join(al, r['set'])): continue                         # set moved off this disk
        seen += 1; log = os.path.join(wd, 'case.log')
        assert os.path.exists(log) and os.path.exists(os.path.join(wd, 'case.xplt')), f'{wd}: the row names a directory without log / plot file'
        assert any(k in open(log, errors='ignore').read()[-4000:] for k in ('N O R M A L', 'E R R O R')), f'{wd}: the log did not end'
    if not seen: pytest.skip('no run set of the sample is on this disk')


def test_result_file_check_catches_the_original_bugs():
    win = lambda **k: dict(dict(set='physio_fric3', case_dir='p110_gpu3', usable=True, eval_point='1.5Nm', u_h_at_1p5Nm=0.2, post_at_1p5Nm=0.2, u_h_at_rom=0.9, post_at_rom=0.9, bad=[]), **k)
    row = lambda w, **k: dict(dict(set='physio_fric3', design='p110', case_dir='p110_gpu3', window=w, fric_reached=True, rom_reached=True), **k)
    rows = [row('flexion'), row('extension')]
    good = {'p110': dict(verdict='pass', windows={'flexion': win(), 'extension': win()})}
    assert not check_verdict_file(good, rows)
    absent = {'p110': dict(verdict='pass', windows={'flexion': win()})}                                                    # FE-212: pass on one window
    vacuous = {'p110': dict(verdict='pass', windows={'flexion': win(), 'extension': win(usable=True, eval_point='ROM')})}  # FE-209: pass on a rom_error row
    rom_all = {'p110': dict(verdict='fail', windows={'flexion': win(eval_point='ROM', bad=['flexion@ROM']), 'extension': win()})}   # FE-234 / FE-254: ROM state on a window that transmits 1.5 N m
    assert check_verdict_file(absent, rows) and check_verdict_file(rom_all, rows)
    assert check_verdict_file(vacuous, [row('flexion'), row('extension', fric_reached=False, rom_reached=False, rom_error='No such file')])
    assert check_verdict_file(good, [row('flexion', rom_error='x'), row('extension', rom_error='x')])                     # FE-232: every row rom_error


# ---- F13FRIC (pre-registration biocage-evo results/method/fric/F13FRIC_PREREGISTRATION.md, 2026-12-22): small-step whitelist ------------------
# The windows listed by ops/f13fric_read.py scan (f13fric.json, small_step_windows) enter the whitelist only when the registered step check
# MU03_DT_STEP reads 通過; without the file, or with another step verdict, the whitelist is what it was before.
_F13_BLOCK = "        if os.path.exists(f13):\n            for x in json.load(open(f13)).get('small_step_windows', []): wl[(x['design'], x['window'])] = 'pilot_mu03Grdt'\n"
F13_BRANCH_OFF = mutant(_F13_BLOCK, "        if False: pass\n")                                             # twin: the scan is not read
_F13_END = "    else: wl = {}                                                     # registered rule: only after 通過\n    return wl\n"
F13_NO_GUARD = mutant(_F13_END, _F13_END.replace("    return wl\n", "    if os.path.exists(f13):\n        for x in json.load(open(f13)).get('small_step_windows', []): wl[(x['design'], x['window'])] = 'pilot_mu03Grdt'\n    return wl\n")).replace(
    "    wl = {}\n    j = json.load", "    wl = {}; f13 = os.path.join(OUT, 'f13fric.json')\n    j = json.load", 1)   # twin: the scan is read whatever the step check says


def small_step_whitelist(src, out):
    """The production function _small_step_whitelist of the given source, run on the read-out files in `out`."""
    node = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == '_small_step_whitelist')
    ns = dict(os=os, json=json, OUT=out); exec(compile(ast.Module(body=[node], type_ignores=[]), FC, 'exec'), ns)
    return ns['_small_step_whitelist']()


def prop_f13fric_whitelist(src, root, step_verdict, scan):
    """scan: None (no f13fric.json) or a list of (design, window). Before F13FRIC the whitelist held p104 (pilot 2), the computable extension
    windows of MU03_DT_EXT and the new windows of MU03_DT_STEP; that part must not change."""
    out = os.path.join(root, 'fric'); os.makedirs(out, exist_ok=True)
    json.dump({'verdict': 'computable'}, open(os.path.join(out, 'mu03_dt_pilot2_p104.json'), 'w'))
    json.dump({'classes': {'computable': ['p064', 'p121']}}, open(os.path.join(out, 'mu03_dt_ext.json'), 'w'))
    json.dump({'verdict': step_verdict, 'new_windows': [dict(design='p086', window='flexion', class_small='算得出'), dict(design='p079', window='extension', class_small='讀值不可用')]},
              open(os.path.join(out, 'mu03_dt_step.json'), 'w'))
    if scan is not None: json.dump(dict(small_step_windows=[dict(design=p, window=w) for p, w in scan]), open(os.path.join(out, 'f13fric.json'), 'w'), ensure_ascii=False)
    wl = small_step_whitelist(src, out)
    old = {('p104', 'extension'): 'pilot_mu03Grdt', ('p064', 'extension'): 'pilot_mu03Grdt', ('p121', 'extension'): 'pilot_mu03Grdt', ('p086', 'flexion'): 'pilot_mu03rdt5'} if step_verdict == '通過' else {}
    want = {**old, **({(p, w): 'pilot_mu03Grdt' for p, w in (scan or [])} if step_verdict == '通過' else {})}
    assert wl == want, f'step check {step_verdict}, scan {scan}: whitelist {wl}, rule gives {want}'


@given(step_verdict=st.sampled_from(['通過', '不通過', '算不出']), scan=st.one_of(st.none(), st.lists(st.tuples(st.sampled_from(['p048', 'p115', 'p003', 'p027']), st.sampled_from(['flexion', 'extension'])), max_size=4, unique=True)))
@settings(max_examples=30)
def test_f13fric_small_step_windows_enter_the_whitelist_only_after_the_step_check(tmp_path, step_verdict, scan):
    import tempfile, shutil
    root = tempfile.mkdtemp(dir=str(tmp_path))
    try: prop_f13fric_whitelist(SRC, root, step_verdict, scan)
    finally: shutil.rmtree(root, ignore_errors=True)


def test_f13fric_whitelist_property_catches_its_twins(tmp_path):
    for k, (src, sv) in enumerate(((F13_BRANCH_OFF, '通過'), (F13_NO_GUARD, '不通過'))):
        root = os.path.join(str(tmp_path), f'twin{k}'); os.makedirs(root)
        assert_catches(prop_f13fric_whitelist, src, root, sv, [('p048', 'extension')])
