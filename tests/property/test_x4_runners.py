"""Run-side records that feed the verdicts: the per-window integrity record of the split runner and the amplitude re-targeting.

Fixed errors behind these properties (AUDIT_TODO 2026-11-01, CAPABILITY_GAPS 2026-11-02, git P cf48b25d):
  FE-758  two silent errors were found hours to days late; the split runner looked at no exit code and wrote no result file. Since
          2026-11-02 scripts/5_compute/h31_split_run.py: window_check writes w_<name>/window_check.json (exit code, end banner, steps,
          drive rows, shortest step, largest |M|, target reached) and 'target reached' counts only valid states (no micro-step,
          rigid-body moment residual <= 2 % of the target, NUM-14);
  FE-761  scripts/6_active_learning/h28_physio_prerun.py re-targets the window amplitude from the previous pass; a moment spike read
          as 'target reached' froze the amplitude (softer models then missed 1.5 N m): despike added;
  FE-776  the same re-targeting picked the build directory (never run) that sorts before the _gpuN copy, so the second pass kept
          the old amplitudes for 5 designs.

How the production code is reached
  h31 and h28 execute at import (they read sys.argv and launch runs), so `window_check`, `despike` and `rot_retarget` are taken
  with extract() and run on generated run directories under pytest's temporary directory. Buggy twins = the production source of
  rot_retarget with one line put back to the original mistake.
"""
import glob, json, os
import pytest
from hypothesis import assume, given, settings, strategies as st
from _harness import P, E, RES, HS, extract, extract_source, assert_catches

H31 = os.path.join(P, 'scripts', '5_compute', 'h31_split_run.py')
H28 = os.path.join(P, 'scripts', '6_active_learning', 'h28_physio_prerun.py')
W31 = extract(H31, ['window_check'])
H28_SRC = open(H28, encoding='utf-8').read()
R28 = extract(H28, ['despike', 'rot_retarget'])
T0, TP, MT = 3.5, 4.0, 1500.0
LOG = {'NORMAL': ' N O R M A L   T E R M I N A T I O N\n', 'ERROR': ' E R R O R   T E R M I N A T I O N\n', None: ''}


# ====================================================================================================================================
# FE-758  h31 window_check: the record exists, mirrors the log, and 'target reached' comes from valid states only
# ====================================================================================================================================
def put_window(wd, states, banner):
    """states: [(t, M, rigid-body moment residual)]; writes physio_schedule.json, drive.txt, C3pot.txt, case.log."""
    os.makedirs(wd, exist_ok=True)
    json.dump(dict(target_moment_Nmm=MT, windows=[dict(name='extension', t0=T0, t_peak=TP, dof='Ry')]), open(os.path.join(wd, 'physio_schedule.json'), 'w'))
    with open(os.path.join(wd, 'drive.txt'), 'w') as f:
        for t, m, _ in states: f.write(f'*Time = {t:.9f}\n1,0,0,0,0,{m:.6f},0\n')
    with open(os.path.join(wd, 'C3pot.txt'), 'w') as f:
        for t, _, r in states: f.write(f'*Time = {t:.9f}\n2,0,0,0,0,0,0,0.1,0.2,-100.0,0,{r:.6f},0\n')
    open(os.path.join(wd, 'case.log'), 'w').write(''.join(f' ------- converged at time : {t:.6f}\n' for t, _, _ in states) + LOG[banner])


def prop_window_record(window_check, wd, states, banner, rc):
    put_window(wd, states, banner)
    c = window_check(wd, rc)
    assert os.path.exists(os.path.join(wd, 'window_check.json')), 'no window_check.json written'
    assert json.load(open(os.path.join(wd, 'window_check.json'))) == json.loads(json.dumps(c)), 'file and returned record differ'
    assert c['exit'] == rc and c['banner'] == banner, f'exit {c["exit"]} / banner {c["banner"]}, log says {rc} / {banner}'
    valid, tp = [], T0
    for t, m, r in states:
        if t <= T0 or t > TP + 1e-9: continue
        valid.append(abs(m) >= MT and t - tp >= 1e-4 and r <= 0.02 * MT); tp = t
    assert c['target_reached'] == any(valid), f'target_reached {c["target_reached"]}; valid states at or above the target: {any(valid)}'


def twin_raw_reached(wd, rc):
    """Before NUM-14 / the micro-step rule: any logged state at or above the target counted as reached."""
    c = dict(W31.window_check(wd, rc)); sch = json.load(open(os.path.join(wd, 'physio_schedule.json')))
    ms = [abs(float(l.split(',')[5])) for l in open(os.path.join(wd, 'drive.txt')) if l.startswith('1,')]
    c['target_reached'] = any(m >= sch['target_moment_Nmm'] for m in ms); return c


@st.composite
def window_states(draw):
    n = draw(st.integers(4, 14)); t = T0; out = []
    for i in range(n):
        t += draw(st.sampled_from([0.03, 0.03, 0.05, 5e-5])); m = draw(st.sampled_from([0.3, 0.7, 0.95, 1.0, 1.2])) * MT * draw(st.sampled_from([1, -1]))
        out.append((round(t, 9), m, draw(st.sampled_from([0.0, 0.0, 29.0, 30.0, 31.0, 184.0]))))
    return out


@pytest.mark.fe('FE-758')
@settings(max_examples=60)
@given(states=window_states(), banner=st.sampled_from(['NORMAL', 'ERROR', None]), rc=st.sampled_from([0, 1, -9, None]))
def test_window_record_mirrors_the_log_and_counts_only_valid_states(tmp_path, states, banner, rc):
    import tempfile, shutil
    wd = tempfile.mkdtemp(dir=str(tmp_path))
    try: prop_window_record(W31.window_check, wd, states, banner, rc)
    finally: shutil.rmtree(wd, ignore_errors=True)


@pytest.mark.fe('FE-758')
def test_window_record_property_catches_a_raw_reached_flag(tmp_path):
    p062 = [(3.55, 600.0, 0.0), (3.6, 1100.0, 0.0), (3.65, 1535.0, 184.0), (3.7, 1400.0, 0.0)]     # unbalanced state above the target
    micro = [(3.55, 600.0, 0.0), (3.6, 1100.0, 0.0), (3.60005, 9000.0, 0.0), (3.65, 1400.0, 0.0)]  # micro-step spike
    for i, s in enumerate((p062, micro)): assert_catches(prop_window_record, twin_raw_reached, os.path.join(str(tmp_path), f'w{i}'), s, 'NORMAL', 0)


def check_window_records(rows, verd):
    """Every friction window row carries an integrity record; no usable verdict window rests on a window without a valid state."""
    bad = [f'{r["set"]}/{r["case_dir"]} {r["window"]}: no window_check' for r in rows if 'note' not in r and not r.get('window_check')]
    by = {(r['set'], r['case_dir'], r['window']): r for r in rows if 'note' not in r}
    for p, d in verd.items():
        if p.startswith('_'): continue
        for w, x in (d.get('windows') or {}).items():
            r = by.get((x.get('set'), x.get('case_dir'), w))
            chk = (r or {}).get('window_check') or {}
            if x.get('usable') and not x.get('fallback') and r is not None and chk.get('n_rows', 1) - chk.get('n_invalid', 0) <= 0:
                bad.append(f'{p} {w}: usable verdict window without a valid state')
    return bad


@pytest.mark.data
@pytest.mark.fe('FE-758')
def test_window_records_exist_for_every_verdict_window_and_sampled_split_run():
    cf, vf = os.path.join(RES, 'fric', 'compare.json'), os.path.join(RES, 'fric', 'verdicts.json')
    if not (os.path.exists(cf) and os.path.exists(vf)): pytest.skip('compare.json / verdicts.json absent')
    rows = json.load(open(cf)); bad = check_window_records(rows, json.load(open(vf)))
    assert not bad, bad[:8]
    assert len([r for r in rows if 'note' not in r]) > 300
    # h31-run windows: the ended windows of the first three physio_fric3 run directories (sorted)
    designs = sorted(glob.glob(os.path.join(HS, 'al_v2', 'physio_fric3', 'p*_gpu*')))[:3]                 # fixed sample: 3 run dirs, <= 18 windows
    sample = [w for d in designs for w in sorted(glob.glob(os.path.join(d, 'w_*'))) if os.path.exists(os.path.join(w, 'case.log'))]
    if sample:
        miss = [os.path.relpath(w, HS) for w in sample if not os.path.exists(os.path.join(w, 'window_check.json'))]
        assert not miss, f'ended h31 windows without window_check.json: {miss[:5]}'
    assert check_window_records([dict(set='physio_fric5', case_dir='p062_gpu1', window='flexion')], {}), 'the check accepts a row without a record'
    assert check_window_records([dict(set='s', case_dir='c', window='flexion', window_check=dict(n_rows=12, n_invalid=12))],
                                {'p062': dict(windows=dict(flexion=dict(set='s', case_dir='c', usable=True)))})


# ====================================================================================================================================
# FE-761 / FE-776  h28 amplitude re-targeting: run directory only, spikes ignored
# ====================================================================================================================================
WINS = ('flexion', 'extension')


def put_pass(prev, name, amp, curves, run_dir, build_dir):
    """curves {window: [(t, |M|)]}; run_dir name_gpuN with drive data, build_dir name without any (never run)."""
    for dd, run in ((name, False), (run_dir, True)) if build_dir else ((run_dir, True),):
        d = os.path.join(prev, dd); os.makedirs(d, exist_ok=True)
        json.dump(dict(rot_rad=amp, target_moment_Nmm=MT, windows=[dict(name=w) for w in amp]), open(os.path.join(d, 'physio_schedule.json'), 'w'))
        json.dump(dict(windows=list(amp)), open(os.path.join(d, 'split.json'), 'w'))
        for w in amp:
            wd = os.path.join(d, 'w_' + w); os.makedirs(wd, exist_ok=True)
            json.dump(dict(windows=[dict(name=w, t0=T0, t_peak=TP, dof='Ry')]), open(os.path.join(wd, 'physio_schedule.json'), 'w'))
            if run:
                with open(os.path.join(wd, 'drive.txt'), 'w') as f:
                    for t, m in curves[w]: f.write(f'*Time = {t:.9f}\n1,0,0,0,0,{-m:.6f},0\n')


def curve(n, frac, p):
    ts = [T0 + (TP - T0) * (i + 1) / n for i in range(n)]
    return [(t, MT * frac * ((t - T0) / (TP - T0)) ** p) for t in ts]


def prop_retarget(rot_retarget, root, amp, fracs, p, spike_at, build_dir):
    """Below-target windows get a larger amplitude (never frozen); windows that reached the target keep it; the result is the
    same with or without the never-run build directory, and a spiked state counts as if it had not been logged."""
    n = 12; clean = {w: curve(n, fracs[w], p) for w in WINS}
    spiky = {w: [(t, (5.0 * MT if (w, i) == spike_at else m)) for i, (t, m) in enumerate(c)] for w, c in clean.items()}
    alone = {w: [x for i, x in enumerate(c) if (w, i) != spike_at] for w, c in clean.items()}       # the run without the spiked state
    ref = os.path.join(root, 'ref'); put_pass(ref, 'p100', amp, alone, 'p100_gpu1', False)
    got_dir = os.path.join(root, 'got'); put_pass(got_dir, 'p100', amp, spiky, 'p100_gpu1', build_dir)
    want, got = rot_retarget('p100', ref, amp), rot_retarget('p100', got_dir, amp)
    for w in WINS:
        if fracs[w] < 1.0: assert want[w] >= 1.1 * amp[w] - 1e-12, f'{w}: below the target ({fracs[w]:.2f}), amplitude {want[w]} not increased'
        else: assert want[w] == amp[w], f'{w}: reached the target, amplitude changed to {want[w]}'
    assert got == want, f'build dir {build_dir}, spike {spike_at}: amplitudes {got}, from the run alone {want}'


def r28_mutant(old, new):
    assert H28_SRC.count(old) == 1, f'h28 no longer contains {old!r}: rewrite this buggy twin'
    return extract_source(H28_SRC.replace(old, new), ['despike', 'rot_retarget'], filename=H28).rot_retarget


BUG_BUILD_DIR = lambda: r28_mutant("            if not any(up for _, up in curves): continue", "            pass")
BUG_NO_DESPIKE = lambda: r28_mutant("            up = despike(up, Mt)", "            up = up")
amps = st.fixed_dictionaries({w: st.sampled_from([0.05, 0.1009, 0.126, 0.161]) for w in WINS})


@pytest.mark.fe('FE-776')
@pytest.mark.fe('FE-761')
@settings(max_examples=40)
@given(amp=amps, fracs=st.fixed_dictionaries({w: st.sampled_from([0.3, 0.6, 0.9, 1.2, 1.5]) for w in WINS}), p=st.sampled_from([1.0, 1.3, 2.0]),
       spike_at=st.one_of(st.none(), st.tuples(st.sampled_from(WINS), st.integers(1, 10))), build_dir=st.booleans())
def test_retarget_reads_the_run_directory_and_ignores_spikes(tmp_path, amp, fracs, p, spike_at, build_dir):
    import tempfile, shutil
    root = tempfile.mkdtemp(dir=str(tmp_path))
    try: prop_retarget(R28.rot_retarget, root, amp, fracs, p, spike_at, build_dir)
    finally: shutil.rmtree(root, ignore_errors=True)


@pytest.mark.fe('FE-776')
@pytest.mark.fe('FE-761')
def test_retarget_property_catches_the_build_dir_and_the_spike(tmp_path):
    amp = dict(flexion=0.126, extension=0.161); low = dict(flexion=0.6, extension=0.9)
    assert_catches(prop_retarget, BUG_BUILD_DIR(), os.path.join(str(tmp_path), 'a'), amp, low, 1.3, None, True)          # 5 designs kept old amplitudes
    assert_catches(prop_retarget, BUG_NO_DESPIKE(), os.path.join(str(tmp_path), 'b'), amp, low, 1.3, ('extension', 5), False)   # p100 LB_right 171 -> 6798 -> 438


@pytest.mark.fe('FE-761')
@settings(max_examples=60)
@given(n=st.integers(5, 25), frac=st.floats(0.2, 0.95), p=st.floats(1.0, 2.0), k=st.data(), mag=st.floats(3.0, 8.0))
def test_despike_drops_an_isolated_spike_and_nothing_else(n, frac, p, k, mag):
    pts = [(0.1 * (i + 1), MT * frac * ((i + 1) / n) ** p) for i in range(n)]
    i = k.draw(st.integers(1, n - 2)); sp = list(pts); sp[i] = (pts[i][0], mag * MT)
    assert R28.despike(pts, MT) == pts, 'a smooth ramp lost points'
    assert R28.despike(sp, MT) == pts[:i] + pts[i + 1:], 'the spike was kept or a neighbour was dropped'
