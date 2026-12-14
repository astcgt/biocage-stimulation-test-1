"""Read-out methods and their batch programs: biocage-evo/methods/e03_mu_req.py (drive moment, evaluation-state filter),
e10_cycles.py (cycle read-out), e09_pushout.py / e11_astm.py (bench read-outs) and the ops programs obs01_batch.py, law_shift.py,
push2_summary.py, num16_multi.py.

The methods have a `__main__` guard and are imported; their read-outs run here on generated FEBio log files in temporary
directories (no plot file, no solver). The ops programs execute at import and are never imported or run: `extract()` gives their
functions; what only their script body does is checked as a rule on the result files and on an in-memory example of the error.

Fixed errors behind these properties (DECISIONS 2026-11-10 .. 2026-11-22):
  FE-378  the drive moment was read from the joint file only: a route-E window (no joint) read M = 0 and had no evaluation point;
  FE-393  log and code comment said 'the force residual still filters under route E'; in fact no rigid-body residual filters there;
  FE-436  secondary read-outs of friction windows were taken at the drive-end bracket, not at the verdict's evaluation point;
  FE-473  the read-out cache tag had no set: mu 0.35 read-outs were reused for mu 0.3 windows;
  FE-445  the cycle baseline was the first window log row (t 3.55), not the t 3.5 state;
  FE-501  the cycle peak was the state nearest the peak time, classed with a noise floor of 0.005 mm;
  FE-461  the largest force of a run that stopped early was reported as the peak (it is a lower bound);
  FE-351  the fallback margin came from a one-off analysis without a generator;
  FE-441  push-out force from stress recovery under-read the reaction;   FE-466  stiffness fit swept yielded states in;
  FE-504 / FE-505  the fine-mesh shear check compared two material layouts and read one interface class only;
  FE-464  a report quoted numbers of an e03 run whose window summary had failed.
"""
import ast, glob, json, math, os, shutil, tempfile, types
import numpy as np
import pytest
from hypothesis import given, settings, strategies as st
from _harness import E, HS, RES, load_module, extract, extract_source, git_source, assert_catches

METH = os.path.join(E, 'methods'); OPS = os.path.join(E, 'ops')
e03 = load_module(os.path.join(METH, 'e03_mu_req.py'), extra_sys_path=(os.path.join(E, 'common'),))
e04 = load_module(os.path.join(METH, 'e04_dislocation.py'), extra_sys_path=(os.path.join(E, 'common'),))
e10 = load_module(os.path.join(METH, 'e10_cycles.py'), extra_sys_path=(os.path.join(E, 'common'),))
MT, T0, TP = 1500.0, 3.5, 4.0


def load(rel):
    path = os.path.join(RES, rel)
    if not os.path.exists(path): pytest.skip(f'result file {rel} is absent')
    with open(path) as f: return json.load(f)


# ---- generated window directories (FEBio log files) ----------------------------------------------------------------------------------
def write_window(cd, times, wn='flexion', joint_M=None, pot_M=None, thy=None, pot_F=None, pot_Mxz=None, ux=None, route_e=False):
    """A window directory as the read-outs see it: schedule, joint log drive.txt, rigid-body log C3pot.txt (body id 2), node logs."""
    os.makedirs(cd, exist_ok=True); z = lambda t: 0.0
    joint_M, pot_M, thy, ux, pot_Mxz = joint_M or z, pot_M or z, thy or z, ux or z, pot_Mxz or z; pot_F = pot_F or (lambda t: (0.0, 0.0, -100.0))
    json.dump(dict(control='rotation', target_moment_Nmm=MT, windows=[dict(name=wn, dof='Ry', t0=T0, t_peak=TP, t1=TP + 0.5)]), open(os.path.join(cd, 'physio_schedule.json'), 'w'))
    if route_e: json.dump(dict(window_drive_mode='rigid_relative'), open(os.path.join(cd, 'window_drive.json'), 'w'))
    with open(os.path.join(cd, 'drive.txt'), 'w') as fd, open(os.path.join(cd, 'C3pot.txt'), 'w') as fp, \
            open(os.path.join(cd, 'cage_nodes.txt'), 'w') as fc, open(os.path.join(cd, 'C4_endplate_nodes.txt'), 'w') as f4:
        for t in times:
            for f in (fd, fp, fc, f4): f.write(f'*Time = {t!r}\n')
            fd.write(f'1,0.0,0.0,0.0,0.0,{joint_M(t)!r},0.0\n')
            fx, fy, fz = pot_F(t); fp.write(f'2,0.0,0.0,0.0,0.0,{thy(t)!r},0.0,{fx!r},{fy!r},{fz!r},{pot_Mxz(t)!r},{pot_M(t)!r},0.0\n')
            fc.write(f'11,{ux(t)!r},0.0,0.0\n12,{ux(t)!r},0.0,0.0\n'); f4.write('21,0.0,0.0,0.0\n')
    return json.load(open(os.path.join(cd, 'physio_schedule.json')))


def grid(steps): return [round(T0 + sum(steps[:i + 1]), 9) for i in range(len(steps)) if T0 + sum(steps[:i + 1]) <= TP + 1e-9]


STEPS = st.lists(st.floats(0.01, 0.05), min_size=14, max_size=40)


def signed(lo, hi):
    """A value of either sign whose magnitude lies in [lo, hi] (built, not filtered)."""
    return st.tuples(st.floats(lo, hi), st.sampled_from([-1.0, 1.0])).map(lambda p: p[0] * p[1])


# ---- e03: the drive moment comes from the output that carries it (FE-378) -------------------------------------------------------------
def prop_route_e_reads_the_same_moment_as_the_joint(impl, root, times, slope):
    """impl(window dir, schedule) -> brackets. The same physical ramp, logged once as the joint moment (joint window) and once as
    MINUS the rigid-body reaction of the driven C3 pot (route E: no joint, drive.txt carries zeros), must give the same evaluation point."""
    M = lambda t: slope * (t - T0)
    sj = write_window(os.path.join(root, 'joint'), times, joint_M=M)
    se = write_window(os.path.join(root, 'route_e'), times, pot_M=lambda t: -M(t), route_e=True)
    bj = impl(os.path.join(root, 'joint'), sj)['flexion']; be = impl(os.path.join(root, 'route_e'), se)['flexion']
    assert be['M_b'] not in (0, 0.0, None), 'a driven route-E window reads a drive moment of 0'
    assert be['reached'] == bj['reached'] and abs(be['t'] - bj['t']) < 1e-9, f"route E: reached {be['reached']} at t {be['t']}; joint: {bj['reached']} at t {bj['t']}"
    assert abs(be['M'] - bj['M']) < 1e-6 and abs(be['M_b'] - bj['M_b']) < 1e-6, f"route E reads M {be['M']}, the joint reads {bj['M']} for the same state (sign included)"


def twin_joint_file_only(cd, sch):
    """FE-378: the moment source hard-wired to the joint output file (the drive mode of the window is not looked at)."""
    f = os.path.join(cd, 'window_drive.json')
    if os.path.exists(f): os.remove(f)
    return e03.target_bracket(cd, sch)


@pytest.mark.fe('FE-378')
@settings(max_examples=25)
@given(steps=STEPS, slope=signed(600.0, 9000.0))
def test_route_e_window_reads_the_drive_moment_from_the_pot_reaction(steps, slope):
    with tempfile.TemporaryDirectory() as root:
        prop_route_e_reads_the_same_moment_as_the_joint(e03.target_bracket, root, grid(steps), slope)


# ---- e03: which rigid-body residual filters, and what the code says about it (FE-393) -----------------------------------------------
def prop_residual_filter_is_what_the_text_says(mod, root, times, bad_k, f_res, m_res):
    """Joint window: a state whose rigid-body MOMENT residual exceeds DYN_M x target is dropped, a force residual alone never is.
    Route-E window: no rigid-body residual drops a state (all three rotations are prescribed, the force residual is recorded only)."""
    M = lambda t: 1200.0 * (t - T0); tb = times[bad_k]
    F = lambda t: (f_res, 0.0, -100.0) if t == tb else (0.0, 0.0, -100.0)
    sj = write_window(os.path.join(root, 'j_force'), times, joint_M=M, pot_F=F)
    cj = mod.target_bracket(os.path.join(root, 'j_force'), sj)['flexion']['check']
    assert cj['n_dyn'] == 0 and cj['n_invalid'] == 0, 'a force residual alone dropped a state (the text says: recorded, not a criterion)'
    sm = write_window(os.path.join(root, 'j_moment'), times, joint_M=M, pot_Mxz=lambda t: m_res if t == tb else 0.0)
    bm = mod.target_bracket(os.path.join(root, 'j_moment'), sm)['flexion']
    assert (m_res > mod.DYN_M * MT) == (tb not in bm['valid_times']), f'joint window: moment residual {m_res} N mm, state kept {tb in bm["valid_times"]}'
    se = write_window(os.path.join(root, 'e'), times, pot_M=lambda t: -M(t), pot_F=F, pot_Mxz=lambda t: m_res if t == tb else 0.0, route_e=True)
    ce = mod.target_bracket(os.path.join(root, 'e'), se)['flexion']['check']
    assert ce['n_dyn'] == 0 and ce['n_invalid'] == 0, 'route E: a rigid-body residual dropped a state (the text says no residual filtering under route E)'


def prop_route_e_comment_matches_the_code(src):
    line = [ln for ln in src.split('\n') if "exclude='all' if mode == 'rigid_relative'" in ln]
    assert len(line) == 1 and 'still filters' not in line[0] and 'no rigid-body residual filtering under route E' in line[0], \
        'the comment at the route-E residual call does not say that no rigid-body residual filters under route E'


@pytest.mark.fe('FE-393')
@settings(max_examples=20)
@given(steps=STEPS, k=st.integers(3, 9), f_res=st.floats(0.5, 60.0), m_res=st.sampled_from([5.0, 29.0, 31.0, 200.0, 1800.0]))
def test_residual_filter_does_what_the_code_text_says(steps, k, f_res, m_res):
    with tempfile.TemporaryDirectory() as root:
        prop_residual_filter_is_what_the_text_says(e03, root, grid(steps), k, f_res, m_res)
    prop_route_e_comment_matches_the_code(open(os.path.join(METH, 'e03_mu_req.py'), encoding='utf-8').read())


# ---- obs01_batch / fric_compare: secondary read-outs at the verdict's evaluation point (FE-436) -------------------------------------
FCX = extract(os.path.join(OPS, 'fric_compare.py'), ['at_intact_rom', 'INTACT'], inject=dict(e3=e03, e4=e04, np=np), allow_calls=('INTACT',))
OBS_SRC = open(os.path.join(OPS, 'obs01_batch.py'), encoding='utf-8').read()
OBS = extract_source(OBS_SRC, ['rom_time'])


def prop_secondary_read_out_at_the_verdict_time(impl, root, times, rate, wn):
    """impl(window dir, window) -> time of the secondary (T19 / hard-stress) read-out of a friction window judged at the intact ROM.
    It must be the time the verdict program reads the translation at (fric_compare.at_intact_rom t_rom)."""
    cd = os.path.join(root, 'w_' + wn)
    write_window(cd, times, wn=wn, joint_M=lambda t: 520.0 * min(1.0, (t - T0) / 0.1), thy=lambda t: rate * (t - T0), ux=lambda t: -0.8 * (t - T0))
    v = FCX.at_intact_rom(cd, wn)
    assert v['rom_reached'], 'the generated window does not reach the intact ROM'
    assert abs(impl(cd, wn) - v['t_rom']) < 1e-9, f'secondary read-out at t {impl(cd, wn)}, the verdict is read at t {v["t_rom"]}'


def twin_drive_end_bracket(cd, wn):
    """FE-436: e04's default bracket (the 1.5 N m state, or the last valid state of a window that never transmits it)."""
    return e03.target_bracket(cd, json.load(open(os.path.join(cd, 'physio_schedule.json'))))[wn]['t']


@pytest.mark.fe('FE-436')
@settings(max_examples=25)
@given(steps=STEPS, frac=st.floats(0.2, 0.9), wn=st.sampled_from(['flexion', 'extension']))
def test_secondary_read_outs_use_the_verdict_evaluation_time(steps, frac, wn):
    times = grid(steps); rate = FCX.INTACT[wn] / (frac * (times[-1] - T0))      # the intact ROM is reached at the fraction `frac` of the computed span
    with tempfile.TemporaryDirectory() as root:
        prop_secondary_read_out_at_the_verdict_time(OBS.rom_time, root, times, rate, wn)


def check_obs01_rows_follow_the_verdict(rows, verd):
    n = 0
    for r in rows:
        if r['config'] != 'FRIC' or r['status'] != 'ok': continue
        x = (verd.get(r['design'], {}).get('windows') or {}).get(r['window'])
        if not x or f"{x['set']}/{x['case_dir']}/w_{r['window']}" != r['case_dir']: continue
        n += 1
        assert r.get('eval_point') == x['eval_point'], f"{r['design']} {r['window']}: read-out at {r.get('eval_point')}, verdict at {x['eval_point']}"
        if x['eval_point'] == 'ROM': assert r.get('t_rom') is not None and (r.get('e06') or {}).get('at') == 'ROM', f"{r['design']} {r['window']}: judged at the intact ROM, secondary read-out not taken there"
        else: assert (r.get('e06') or {}).get('at') is None
    return n


@pytest.mark.data
@pytest.mark.fe('FE-436')
def test_obs01_rows_are_read_at_the_verdict_evaluation_point():
    assert check_obs01_rows_follow_the_verdict(load('obs01/obs01_summary.json')['rows'], load('fric/verdicts.json')) > 50


# ---- obs01_batch: read-out cache (FE-473) ---------------------------------------------------------------------------------------------
class FakeReadOut:
    """Stands in for the subprocess module inside the extracted `one`: no read-out is started; the result file the production code
    asked for is written with the name of the window directory it was asked for."""
    def __init__(self): self.calls = []

    def run(self, cmd, **kw):
        cd, o = cmd[-2], cmd[-1]; self.calls.append(cd)
        json.dump(dict(case=cd, windows={}, limit_MPa=1.0, sustained=None, within_sustained=None), open(o, 'w'))
        return types.SimpleNamespace(returncode=0, stderr='')


def cache_runner(src):
    def impl(jobs):
        """jobs [(config, design, window, set, run dir)] -> the window directories whose read-out was really taken."""
        with tempfile.TemporaryDirectory() as root:
            out = os.path.join(root, 'out'); os.makedirs(out); run = os.path.join(root, 'al_v2') + '/'
            m = extract_source(src, ['one'], inject=dict(OUT=out, R=run, E='/nonexistent-evo')); rec = FakeReadOut(); m._ns['subprocess'] = rec
            for cfg, p, wn, s, cdir in jobs:
                cd = run + f'{s}/{cdir}/w_{wn}'; os.makedirs(cd, exist_ok=True); open(os.path.join(cd, 'case.xplt'), 'w').close()
                res = m.one((cfg, p, wn, cd, '1.5Nm' if cfg == 'FRIC' else None, None)); assert res['status'] == 'ok'
            return [os.path.relpath(c, run) for c in rec.calls]
    return impl


def prop_every_window_gets_its_own_read_out(impl, jobs):
    read = set(impl(jobs))
    for cfg, p, wn, s, cdir in jobs:
        assert f'{s}/{cdir}/w_{wn}' in read, f'the read-out of {s}/{cdir} {wn} was not taken: a cached result of another window was used ({sorted(read)})'


MU03 = ('pilot_mu03r', 'pilot_mu03Gr', 'pilot_mu03rN', 'pilot_mu03GrN'); MU035 = ('physio_fric5r', 'physio_relGr', 'physio_relG_pl', 'physio_fric3')


@st.composite
def jobs_one_superseded_window_per_slot(draw):
    """Per (design, window): at most one mu 0.35 window (the superseded one) and any number of mu 0.3 windows."""
    jobs = []
    for p in draw(st.lists(st.sampled_from(['p086', 'p093', 'p095']), min_size=1, max_size=2, unique=True)):
        for wn in draw(st.lists(st.sampled_from(['flexion', 'extension']), min_size=1, max_size=2, unique=True)):
            sets = draw(st.lists(st.sampled_from(MU03), max_size=3, unique=True)) + draw(st.lists(st.sampled_from(MU035), max_size=1))
            jobs += [('FRIC', p, wn, s, p) for s in draw(st.permutations(sets))]
    return jobs


@pytest.mark.fe('FE-473')
@settings(max_examples=25)
@given(jobs=jobs_one_superseded_window_per_slot())
def test_mu03_window_never_reuses_the_cached_read_out_of_another_set(jobs):
    prop_every_window_gets_its_own_read_out(cache_runner(OBS_SRC), jobs)


@pytest.mark.fe('FE-473')
@settings(max_examples=25)
@given(a=st.sampled_from(MU035), b=st.sampled_from(MU035), da=st.sampled_from(['p095', 'p095_gpu2']), db=st.sampled_from(['p095', 'p095_gpu2']))
def test_two_sources_of_one_window_never_share_a_cached_read_out(a, b, da, db):
    if (a, da) != (b, db): prop_every_window_gets_its_own_read_out(cache_runner(OBS_SRC), [('FRIC', 'p095', 'extension', a, da), ('FRIC', 'p095', 'extension', b, db)])


# ---- e10: cycle read-out (FE-445 baseline, FE-501 peak and noise floor) -------------------------------------------------------------
def write_cycles(root, times, post, ux35, ins_last=3.5, n=3):
    """root/ins = insertion run (log up to `ins_last`), root/ins/w_cycles = the cycle window (log from its first step on)."""
    ins = os.path.join(root, 'ins'); wd = os.path.join(ins, 'w_cycles'); os.makedirs(wd)
    def logs(d, ts):
        with open(os.path.join(d, 'cage_nodes.txt'), 'w') as fc, open(os.path.join(d, 'C4_endplate_nodes.txt'), 'w') as f4:
            for t in ts:
                u = ux35 - post(t)                                           # posterior = -X; ux35 = insertion offset at t 3.5
                fc.write(f'*Time = {t!r}\n11,{u!r},0.0,0.0\n12,{u!r},0.0,0.0\n'); f4.write(f'*Time = {t!r}\n21,0.0,0.0,0.0\n')
    logs(ins, [3.0, 3.25, ins_last]); logs(wd, times)
    json.dump(dict(windows=[dict(cycles=n)]), open(os.path.join(wd, 'physio_schedule.json'), 'w'))
    return wd


def run_e10(wd): return e10.main(wd, os.path.join(wd, 'e10_out.json'))


def twin_first_window_row_baseline(wd):
    """FE-445: zero = the first row of the window log, without saying so."""
    alone = os.path.join(os.path.dirname(os.path.dirname(wd)), 'alone', 'w_cycles'); shutil.copytree(wd, alone)
    res = run_e10(alone); res['baseline'] = res['baseline'].split(' (')[0]; return res


def prop_cycle_baseline_is_the_window_start_state(impl, root, drift, amp, ux35, ins_last):
    post = lambda t: (0.0 if t <= 3.5 else -amp * math.sin(math.pi * (t - 3.5)) + drift * (t - 3.5) / 2)
    times = [round(3.55 + 0.05 * i, 9) for i in range(120)]                      # 3.55 .. 9.5, the returns to neutral 5.5 / 7.5 / 9.5 are states
    res = impl(write_cycles(root, times, post, ux35, ins_last))
    if res['baseline'].startswith(('insertion log', 'xplt')):
        for k in (1, 2, 3):
            got = res['neutral'][k]['posterior_mm']
            assert abs(got - drift * k) < 1e-6, f"neutral position of cycle {k}: {got:.4f} mm, relative to the t 3.5 state it is {drift * k:.4f} mm (baseline '{res['baseline']}')"
    else:
        assert 'failed' in res['baseline'], f"no t 3.5 state was found and the result does not say so (baseline '{res['baseline']}')"


@pytest.mark.fe('FE-445')
@settings(max_examples=15)
@given(drift=st.floats(-0.6, 0.6), amp=st.floats(0.05, 1.0), ux35=st.floats(-0.5, 0.5), ins_last=st.sampled_from([3.5, 3.5, 3.4996, 3.45]))
def test_cycle_baseline_is_the_state_at_the_window_start(drift, amp, ux35, ins_last):
    with tempfile.TemporaryDirectory() as root:
        prop_cycle_baseline_is_the_window_start_state(run_e10, root, drift, amp, ux35, ins_last)


def cycle_history(phase):
    """A cage that repeats the same motion every cycle (amplitude 5 x the peak noise floor of the program), with a stick-slip texture
    of a quarter of that noise floor whose phase depends on where the time steps fall."""
    amp, tex = 5 * e10.NOISE_PEAK, 0.25 * e10.NOISE_PEAK
    return lambda t: -amp * math.sin(math.pi * (t - 3.5)) + tex * math.sin(2 * math.pi * 7.3 * t + phase)


def cycle_times(steps):
    ts, t, k = [], 3.5, 0
    while True:                                                                    # the steps repeat until the end of the third cycle
        t += steps[k % len(steps)]; k += 1
        if t >= 9.5: break
        ts.append(round(t, 9))
    return ts + [9.5]


def twin_nearest_state(wd):
    """FE-501: the peak is the state nearest the nominal peak time; steady = changes within the old noise floor (e10.NOISE)."""
    res = run_e10(wd); v = [p['extension']['posterior_mm'] for p in res['peaks']]
    for p in res['peaks']:
        for w in ('flexion', 'extension'): p[w]['extreme'] = dict(posterior_mm=p[w]['posterior_mm'])
    d = [b - a for a, b in zip(v[:-1], v[1:])]
    res['steady_state']['at_extension_peak'] = dict(state='steady' if all(abs(x) <= e10.NOISE for x in d[-2:]) else 'ratcheting', values=v, changes=d)
    return res


def prop_peak_is_the_extreme_and_a_repeating_cycle_is_steady(impl, root, steps, phase):
    post = cycle_history(phase); times = cycle_times(steps); res = impl(write_cycles(root, times, post, 0.0)); p0 = post(3.5)
    assert res['baseline'].startswith('insertion log'), res['baseline']
    for k, p in enumerate(res['peaks']):
        for w, tp, sign in (('flexion', 4.0 + 2 * k, -1), ('extension', 5.0 + 2 * k, 1)):
            seen = [sign * (post(t) - p0) for t in times if tp - e10.HALF_WIN <= t <= tp + e10.HALF_WIN]      # translation relative to the t 3.5 state
            assert sign * p[w]['extreme']['posterior_mm'] >= max(seen) - 1e-9, f'cycle {k + 1} {w}: peak read-out {p[w]["extreme"]["posterior_mm"]:.4f} mm is not the extreme of the states around the peak ({sign * max(seen):.4f})'
    ss = res['steady_state']['at_extension_peak']
    assert ss['state'] == 'steady', f"a cycle that repeats within the noise floor is classed '{ss['state']}' (changes {ss.get('changes')})"


@pytest.mark.fe('FE-501')
@settings(max_examples=12)
@given(steps=st.lists(st.floats(0.01, 0.05), min_size=5, max_size=40), phase=st.floats(0, 6.28))
def test_cycle_peak_is_the_extreme_and_does_not_depend_on_the_time_steps(steps, phase):
    with tempfile.TemporaryDirectory() as root:
        prop_peak_is_the_extreme_and_a_repeating_cycle_is_steady(run_e10, root, steps, phase)


# ---- push2_summary: peak or lower bound (FE-461) --------------------------------------------------------------------------------------
PUSH = extract(os.path.join(OPS, 'push2_summary.py'), ['read', 'AFTER'])


def push_read(xs, Fs):
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, 'p001_push_post2.json')
        json.dump(dict(states=[dict(push_mm=-x, force_push_dir_N=F, cage_free_mean_mm=[-x, 0.0, 0.0]) for x, F in zip(xs, Fs)]), open(f, 'w'))
        return PUSH.read(f)


def prop_peak_is_resolved_only_with_push_after_it(impl, xs, Fs):
    r = impl(xs, Fs); k = max(range(len(Fs)), key=lambda i: Fs[i]); after = xs[-1] - xs[k]
    assert r['peak_N'] == Fs[k]
    assert r['resolved'] == (after >= PUSH.AFTER), f'force maximum followed by {after:.2f} mm of push: resolved {r["resolved"]} (rule: at least {PUSH.AFTER} mm)'
    if not r['resolved']: assert r['plateau_N'] is None, 'a run whose largest force is at its last states reports a plateau'


CURVE = st.lists(st.tuples(st.floats(0.02, 0.3), st.floats(1.0, 140.0)), min_size=2, max_size=25).map(
    lambda v: ([round(sum(d for d, _ in v[:i + 1]), 6) for i in range(len(v))], [F for _, F in v]))


@pytest.mark.fe('FE-461')
@given(curve=CURVE, rising=st.booleans())
def test_push_peak_of_a_stopped_run_is_a_lower_bound(curve, rising):
    xs, Fs = curve
    prop_peak_is_resolved_only_with_push_after_it(push_read, xs, sorted(Fs) if rising else Fs)


# ---- e11: bench stiffness = slope of the initial linear portion (FE-466) --------------------------------------------------------------
e11 = load_module(os.path.join(METH, 'e11_astm.py'), name='_v3_e11_no_plot_file', extra_sys_path=(os.path.join(E, 'common'),))
e11.xplt = types.SimpleNamespace(read=lambda path: dict(states=[]))       # this private copy reads no plot file: the stiffness fit uses the block log only
e11.e6 = types.SimpleNamespace(hard_blocks=lambda root: ([], 0.0))


def bench_stiffness(key):
    def impl(k1, ratio, fy, n, D):
        """Compression test whose load-displacement curve is bilinear (slope k1, then ratio x k1 beyond fy x D), n equal steps -> stiffness."""
        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, 'block_sup.txt'), 'w') as f:
                for i in range(1, n + 1):
                    d = D * i / n; F = k1 * d if d <= fy * D else k1 * fy * D + ratio * k1 * (d - fy * D)
                    f.write(f'*Time = {i / n!r}\n1,0,0,0,0,0,0,0,0,{-F!r},0,0,0\n')
            with open(os.path.join(td, 'case.feb'), 'w') as f: f.write('<febio_spec/>')
            r = e11.one(td, 'compression', dict(D_mm=D, intradiscal_height_mm=6.0), 15.0)
            return r['stiffness'] if key == 'fit' else r['stiffness_fit'][key]
    return impl


def prop_stiffness_is_the_initial_slope(impl, k1, ratio, fy, n, D):
    k = impl(k1, ratio, fy, n, D)
    assert abs(k / k1 - 1) <= e11.LIN_TOL + 1e-9, f'yield at {fy:.0%} of the final displacement, slope ratio {ratio:.2f}: stiffness {k:.0f} against the initial slope {k1:.0f}'


@pytest.mark.fe('FE-466')
@settings(max_examples=40)
@given(k1=st.floats(200.0, 40000.0), ratio=st.floats(0.0, 0.9), fy=st.floats(0.02, 0.24), extra=st.integers(0, 150), D=st.floats(0.3, 3.0))
def test_bench_stiffness_is_the_slope_before_yield(k1, ratio, fy, extra, D):
    prop_stiffness_is_the_initial_slope(bench_stiffness('fit'), k1, ratio, fy, math.ceil(3 / fy) + 1 + extra, D)     # at least three states before the yield


# ---- law_shift: the fallback margin has a generator and is an observed shift (FE-351) ----------------------------------------------
LS_SRC = open(os.path.join(OPS, 'law_shift.py'), encoding='utf-8').read()


def law_shift(by, a='physio_fric3', b='physio_fric5'):
    with tempfile.TemporaryDirectory() as d:
        return extract_source(LS_SRC, ['shift', 'readout'], inject=dict(by=by, OUT=d)).shift(a, b, 'shift.json', 'test')


def pairs(deltas):
    by = {}
    for i, dl in enumerate(deltas):
        by[('physio_fric3', f'p{i:03d}', 'flexion')] = dict(fric_reached=True, fric_translation_mm=0.2)
        by[('physio_fric5', f'p{i:03d}', 'flexion')] = dict(fric_reached=True, fric_translation_mm=0.2 + dl)
    return by


def prop_margin_is_an_observed_shift(impl, deltas):
    j = impl(pairs(deltas)); a = sorted(abs(x) for x in deltas)
    assert j['n'] == len(a) and abs(j['abs_max'] - a[-1]) < 1e-12
    assert min(abs(j['abs_p90'] - x) for x in a) < 1e-12, f"abs_p90 {j['abs_p90']} is not one of the observed shifts"
    assert sum(x <= j['abs_p90'] + 1e-12 for x in a) >= 0.9 * len(a), 'fewer than 90 % of the observed shifts are within abs_p90'


def twin_interpolated_percentile(by):
    d = [abs(by[('physio_fric5', p, w)]['fric_translation_mm'] - r['fric_translation_mm']) for (s, p, w), r in by.items() if s == 'physio_fric3']
    return dict(n=len(d), abs_max=max(d), abs_p90=float(np.percentile(d, 90)))


@pytest.mark.fe('FE-351')
@settings(max_examples=40)
@given(deltas=st.lists(signed(1e-3, 0.2), min_size=2, max_size=40))
def test_law_shift_margin_is_an_observed_shift(deltas):
    prop_margin_is_an_observed_shift(law_shift, deltas)


@pytest.mark.data
@pytest.mark.fe('FE-351')
def test_fallback_margin_in_use_is_regenerated_from_the_result_files():
    rows = load('fric/compare.json'); meta = load('fric/verdicts.json')['_meta']
    by = {(r['set'], r['design'], r['window']): r for r in rows if 'note' not in r}
    j = law_shift(by); g = law_shift(by, 'physio_relG_pl', 'physio_relG')
    assert j['n'] >= 10 and meta['fallback_margin_mm']['physio_fric3'] == round(j['abs_p90'], 4), f"margin in use {meta['fallback_margin_mm']['physio_fric3']}, regenerated abs_p90 {j['abs_p90']} (n {j['n']})"
    assert meta['fallback_margin_mm']['physio_relG_pl'] == round(max(round(j['abs_p90'], 4), g['abs_max'] or 0.0), 4), 'process-G margin in use differs from the regenerated value'
    assert abs(load('fric/fric3_to_fric5_shift.json')['abs_p90'] - j['abs_p90']) < 1e-12, 'the shift file on disk is not what its generator gives from compare.json'


# ---- data rules of the bench and mesh-check results ----------------------------------------------------------------------------------
def check_push_force_is_the_contact_equilibrium(j):
    """FE-441: the reported push force is the net contact force on the cage along the push axis, not the stress-recovered force."""
    F = [s['force_push_dir_N'] for s in j['states']]
    for s in j['states']:
        assert 'force_N' in s and abs(abs(s['force_push_dir_N']) - abs(s['force_N'][0])) < 1e-6, 'push force of a state is not the contact-force component along the push axis'
    assert abs(j['peak_N'] - max(F)) < 1e-9, f"peak {j['peak_N']} N is not the largest contact-equilibrium force {max(F)} N"
    return len(F)


def check_stiffness_fit(rec, lin_tol):
    """FE-466: every fitted state beyond the minimum of four has a secant within lin_tol of the first; the stiffness is the initial slope."""
    D, F = np.array(rec['curve']['disp']), np.array(rec['curve']['load']); n = rec['stiffness_fit']['n_states']
    sec = [F[i] / D[i] for i in range(len(D)) if D[i] > 0]; s1 = next(x for x in sec if x != 0); pos = [i for i in range(len(D)) if D[i] > 0]
    for i in range(4, n):
        assert D[i] <= 0.25 * D[-1] + 1e-12 and abs(F[i] / D[i] / s1 - 1) <= lin_tol + 1e-9, f'fitted state {i}: secant {F[i] / D[i]:.0f} against the first secant {s1:.0f}'
    k = float(np.sum(D[:n] * F[:n]) / np.sum(D[:n] ** 2))
    assert abs(rec['stiffness'] / k - 1) < 1e-6, 'the stiffness on record is not the fit over the states on record'
    if n > 4 or all(abs(F[i] / D[i] / s1 - 1) <= lin_tol for i in pos[:3]): assert abs(rec['stiffness'] / s1 - 1) <= lin_tol + 1e-9, f"stiffness {rec['stiffness']:.0f} is not the initial slope {s1:.0f}"
    return n


def check_mesh_pair(row, expect, primary, guard, stats):
    """FE-504 / FE-505: a mesh comparison counts only when the face counts scale by the refinement alone; the read-out is the larger interface class."""
    for side in ('production', 'fine'):
        x = row[side]; have = [c for c in ('horizontal', 'vertical') if x[c]['n_faces']]
        assert have, 'no interface faces at all'
        for s in stats: assert abs(x['verdict_like'][s] - max(x[c][s] for c in have)) < 1e-12, f'{side}: read-out {s} is not the larger of the interface classes present'
    ok = {}
    for c in ('horizontal', 'vertical'):
        n0, n1 = row['production'][c]['n_faces'], row['fine'][c]['n_faces']
        ok[c] = (not n1) if not n0 else abs(n1 / n0 / expect[row['arm']][c] - 1) <= guard
    pc = primary[row['arm']]; want = all(ok.values()) if not row['production'][pc]['n_faces'] else ok[pc]
    assert row['layout_ok'] == want, f"{row['design']}:{row['arm']} layout_ok {row['layout_ok']}, face ratios { {c: round(row['fine'][c]['n_faces'] / max(1, row['production'][c]['n_faces']), 2) for c in ok} } give {want}"
    return want


@pytest.mark.data
@pytest.mark.fe('FE-441')
def test_push_out_force_on_record_is_the_contact_equilibrium():
    files = sorted(glob.glob(os.path.join(RES, 'e09', 'p???_push_*.json')))
    if not files: pytest.skip('no push-out result files')
    assert sum(check_push_force_is_the_contact_equilibrium(json.load(open(f))) for f in files) > 100


@pytest.mark.data
@pytest.mark.fe('FE-466')
def test_bench_stiffness_is_fitted_over_the_linear_states_only():
    lin = extract(os.path.join(METH, 'e11_astm.py'), ['LIN_TOL']).LIN_TOL; n = 0
    for f in sorted(glob.glob(os.path.join(RES, 'e11', '*.json'))):
        for rec in (json.load(open(f)).get('tests') or {}).values():
            if isinstance(rec, dict) and 'stiffness_fit' in rec and 'curve' in rec: check_stiffness_fit(rec, lin); n += 1
    if not n: pytest.skip('no bench result with a stiffness fit')


@pytest.mark.data
@pytest.mark.fe('FE-504')
@pytest.mark.fe('FE-505')
def test_mesh_check_counts_only_pairs_of_the_same_material_layout():
    c = extract(os.path.join(OPS, 'num16_multi.py'), ['EXPECT', 'PRIMARY', 'GUARD', 'STATS'], allow_calls=('EXPECT', 'PRIMARY'))
    j = load('numconv/num16_multi.json'); good, one_class = [], 0
    for key, row in j['rows'].items():
        if 'error' in row: continue
        if check_mesh_pair(row, c.EXPECT, c.PRIMARY, c.GUARD, c.STATS) and row['both_reached']: good.append(key)
        one_class += any(not row['production'][cl]['n_faces'] for cl in ('horizontal', 'vertical'))
    assert sorted(good) == sorted(j['counted']) and j['n_counted'] == len(good), f"counted {j['counted']}, the layout guard allows {good}"
    assert len(j['rows']) - len(good) >= 1 and one_class >= 1, 'no rejected pair and no one-class design on file: the two rules were not exercised'


# ---- document rule (FE-464) ------------------------------------------------------------------------------------------------------------
def check_demand_document(text, field_rows):
    """The friction-demand document quotes the table of record (mu_req per window), not numbers of a run whose summary failed."""
    for s in ('24-69', '24–69', '49-69', '49–69', 'in-plane force'): assert s not in text, f"the dropped in-plane force numbers are quoted ('{s}')"
    lb = max(r[k] for r in field_rows for k in ('mu_req_LB_right', 'mu_req_LB_left') if r.get(k) is not None)
    ar = max(r[k] for r in field_rows for k in ('mu_req_AR_right', 'mu_req_AR_left') if r.get(k) is not None)
    for name, v in (('lateral bending', lb), ('axial rotation', ar)):
        assert any(f'{x:.3f}' in text for x in (v - 0.0005, v, v + 0.0005)), f'largest mu_req in {name} of the table of record ({v}) is not the number in the document'
    return 2


@pytest.mark.data
@pytest.mark.fe('FE-464')
def test_friction_demand_document_quotes_the_table_of_record():
    doc = os.path.join(HS, 'FRICTION_DEMAND_2026-11-20.md')
    if not os.path.exists(doc): pytest.skip('FRICTION_DEMAND_2026-11-20.md is absent')
    assert check_demand_document(open(doc, encoding='utf-8').read(), load('mu_req_field.json')['rows']) == 2
    main = next(n for n in ast.parse(open(os.path.join(METH, 'e03_mu_req.py'), encoding='utf-8').read()).body if isinstance(n, ast.FunctionDef) and n.name == 'main')
    kw = {k.arg for c in ast.walk(main) if isinstance(c, ast.Call) for k in c.keywords}
    assert {'windows_missing', 'complete'} <= kw, 'the e03 result no longer says which windows are missing'


# ---- the properties must catch the original bugs -----------------------------------------------------------------------------------
def test_properties_catch_the_original_bugs():
    assert OBS_SRC.count('    if not same:') == 1                                                             # cache used whatever its source: before 2026-12-08
    assert_catches(prop_every_window_gets_its_own_read_out, cache_runner(OBS_SRC.replace('    if not same:', '    if False:')),
                   [('FRIC', 'p095', 'extension', 'physio_fric5r', 'p095'), ('FRIC', 'p095', 'extension', 'physio_relGr', 'p095')])
    even = [round(T0 + 0.02 * (i + 1), 9) for i in range(25)]
    with tempfile.TemporaryDirectory() as root:                                                       # FE-378
        assert_catches(prop_route_e_reads_the_same_moment_as_the_joint, twin_joint_file_only, root, even, 4000.0)
    # FE-393: the text check on the pre-correction source (commit 7e56772); the behaviour check on a module whose force residual does filter
    old = git_source(E, '7e56772', 'methods/e03_mu_req.py')
    if old is not None: assert_catches(prop_route_e_comment_matches_the_code, old)
    assert_catches(prop_route_e_comment_matches_the_code, "x = dyn_residuals(rb, up, exclude='all' if mode == 'rigid_relative' else None)   # route E: the force residual still filters\n")
    twin = load_module(os.path.join(METH, 'e03_mu_req.py'), name='_twin_e03_force_filter'); twin.DYN_F = 0.05
    with tempfile.TemporaryDirectory() as root:
        assert_catches(prop_residual_filter_is_what_the_text_says, twin, root, even, 5, 40.0, 5.0)
    with tempfile.TemporaryDirectory() as root:                                                       # FE-436
        assert_catches(prop_secondary_read_out_at_the_verdict_time, twin_drive_end_bracket, root, even, 0.6, 'extension')
    assert_catches(check_obs01_rows_follow_the_verdict, [dict(config='FRIC', design='p002', window='extension', status='ok', case_dir='pilot_mu03r/p002/w_extension', eval_point='ROM', e06={})],
                   {'p002': dict(windows={'extension': dict(set='pilot_mu03r', case_dir='p002', eval_point='ROM')})})
    # FE-473: the pre-fix program (commit 2dae777): the mu 0.3 window of p086 gets the cached mu 0.35 read-out
    clash = [('FRIC', 'p086', 'flexion', 'physio_fric5r', 'p086'), ('FRIC', 'p086', 'flexion', 'pilot_mu03r', 'p086')]
    old = git_source(E, '2dae777', 'ops/obs01_batch.py')
    if old is not None: assert_catches(prop_every_window_gets_its_own_read_out, cache_runner(old), clash)
    assert_catches(prop_every_window_gets_its_own_read_out, lambda jobs: [f'{s}/{c}/w_{w}' for _, _, w, s, c in jobs[:1]], clash)
    for ins_last in (3.5, 3.45):                                                                       # FE-445
        with tempfile.TemporaryDirectory() as root:
            assert_catches(prop_cycle_baseline_is_the_window_start_state, twin_first_window_row_baseline, root, 0.1, 0.5, 0.2, ins_last)
    with tempfile.TemporaryDirectory() as root:                                                       # FE-501
        assert_catches(prop_peak_is_the_extreme_and_a_repeating_cycle_is_steady, twin_nearest_state, root, [0.05], 0.0)
    # FE-461: 'the 14 runs that stopped still give a usable peak'
    assert_catches(prop_peak_is_resolved_only_with_push_after_it, lambda xs, Fs: dict(peak_N=max(Fs), resolved=True, plateau_N=None), [0.5, 1.0, 1.5, 2.0], [40.0, 70.0, 95.0, 112.0])
    assert_catches(prop_margin_is_an_observed_shift, twin_interpolated_percentile, [0.01, 0.02, 0.03, 0.05])                      # FE-351
    # FE-441: the peak taken from the stress-recovered force (88 N against 96 N)
    st_ = lambda F, Fs: dict(push_mm=-1.0, force_N=[-F, 0.0, 0.0], force_push_dir_N=F, force_push_dir_stress_N=Fs)
    assert check_push_force_is_the_contact_equilibrium(dict(peak_N=96.0, states=[st_(90.0, 80.0), st_(96.0, 88.0)])) == 2
    assert_catches(check_push_force_is_the_contact_equilibrium, dict(peak_N=88.0, states=[st_(90.0, 80.0), st_(96.0, 88.0)]))
    assert_catches(check_push_force_is_the_contact_equilibrium, dict(peak_N=88.0, states=[dict(push_mm=-1.0, force_push_dir_N=88.0)]))
    # FE-466: bilinear curve, yield at 6 % of the final displacement; old rule = fit over every state up to 25 % of D
    assert_catches(prop_stiffness_is_the_initial_slope, bench_stiffness('k_old_rule_25pct'), 6000.0, 0.1, 0.06, 100, 1.0)      # the old rule, as the program still reports it
    D = [0.01 * i for i in range(101)]; F = [6000.0 * d if d <= 0.06 else 360.0 + 600.0 * (d - 0.06) for d in D]
    fit = lambda n: dict(curve=dict(disp=D, load=F), stiffness=float(np.dot(D[:n], F[:n]) / np.dot(D[:n], D[:n])), stiffness_fit=dict(n_states=n))
    assert check_stiffness_fit(fit(7), 0.05) == 7
    assert_catches(check_stiffness_fit, fit(26), 0.05)
    # FE-504: p052 arm z - twice the horizontal interface faces (the printed layer was halved);  FE-505: read-out of the horizontal class only
    cls = lambda n, v: dict(n_faces=n, p99=v, max=v); side = lambda h, v: dict(horizontal=cls(*h), vertical=cls(*v), verdict_like=dict(p99=max(h[1] or 0, v[1] or 0), max=max(h[1] or 0, v[1] or 0)))
    args = (dict(z=dict(horizontal=1, vertical=2), xy=dict(horizontal=4, vertical=2)), dict(z='horizontal', xy='vertical'), 0.10, ('p99', 'max'))
    row = dict(design='p052', arm='z', production=side((4095, 3.0), (5000, 2.0)), fine=side((7875, 3.3), (10000, 2.1)))
    assert check_mesh_pair(dict(row, layout_ok=False), *args) is False
    assert_catches(check_mesh_pair, dict(row, layout_ok=True), *args)
    p113 = dict(design='p113', arm='z', production=side((0, None), (8556, 3.28)), fine=side((0, None), (17112, 3.32)), layout_ok=True)
    assert check_mesh_pair(p113, *args) is True
    bad = dict(p113, production=dict(p113['production'], verdict_like=dict(p99=0.0, max=0.0)))
    assert_catches(check_mesh_pair, bad, *args)
    # FE-464
    rows = [dict(mu_req_LB_right=0.1583, mu_req_LB_left=0.1585, mu_req_AR_left=0.1655, mu_req_AR_right=0.1007)]
    assert check_demand_document('lateral bending 0.119 / 0.158; axial rotation 0.036 / 0.166', rows) == 2
    assert_catches(check_demand_document, 'in-plane force 49-69 N at 0.158 and 0.166', rows)
    assert_catches(check_demand_document, 'lateral bending 0.119 / 0.140; axial rotation 0.036 / 0.166', rows)
