"""Rotation amplitudes of the physio windows (scripts/6_active_learning/h28_physio_prerun.py: rot_targets, rot_retarget, despike).

Fixed errors behind these properties (DECISIONS 2026-10-28 ... 2026-11-02):
  FE-148  every design was driven to the intact ROM: 1.5 N m was overshot ~3x. The amplitude is 1.15 x the design's own rotation at the
          moment-control peak (physio_v3), else 1.4 x the median cage / intact ratio x the intact ROM;
  FE-153  the fallback amplitude was too small for stiff designs: windows that ended below the target get a second pass (tangent
          extrapolation x 1.15, at least 1.1 x, at most 2.5 x the previous amplitude);
  FE-168  for designs whose previous run was a split run, the retarget read the never-run build directory (no w_*/drive.txt) that
          sorts before the _gpuN copy, and kept the amplitudes (ratio 1.00);
  FE-176  one moment spike in the previous run's drive data counted as 'target reached' and froze the amplitude (despike).
Decided behaviour that differs from the ledger wording (FE-153): a window whose run stopped inside the ramp (< 0.95 x amplitude) keeps
its amplitude by design (docstring of rot_retarget); 'strictly larger' applies to completed ramps below the target.

How the production code is reached
  h28 reads sys.argv and builds / queues cases at import: the three functions are taken with `extract()`; the platform root P is
  pointed at a generated tree inside pytest's temporary directory. Run directories are written with the files the functions read
  (physio_v3: C3pot.txt + physio_schedule.json; previous run: physio_schedule.json + drive.txt, split runs: split.json + w_<name>/).
"""
import json, os, shutil, tempfile
import pytest
from hypothesis import given, settings, strategies as st
from _harness import P, extract, extract_source, assert_catches

H28 = os.path.join(P, 'scripts', '6_active_learning', 'h28_physio_prerun.py')
H28_SRC = open(H28, encoding='utf-8').read()
NAMES = ['rot_targets', 'rot_retarget', 'despike', 'INTACT', 'RATIO_MED']
h28 = extract(H28, NAMES, allow_calls=('INTACT', 'RATIO_MED'))
WINS = ['flexion', 'extension', 'LB_right', 'LB_left', 'AR_left', 'AR_right']
DOF = dict(flexion='Ry', extension='Ry', LB_right='Rx', LB_left='Rx', AR_left='Rz', AR_right='Rz')
AX = dict(flexion=5, extension=5, LB_right=4, LB_left=4, AR_left=6, AR_right=6)     # C3pot.txt column of the window's rotation
COL = dict(Rx=4, Ry=5, Rz=6)                                                        # drive.txt column of the window's moment
MT = 1500.0


class Box:
    def __init__(self, base): self.base = str(base)
    def __enter__(self): self.d = tempfile.mkdtemp(dir=self.base); return self.d
    def __exit__(self, *a): shutil.rmtree(self.d, ignore_errors=True)


def mutant(src, old, new):
    assert src.count(old) == 1, f'the production source no longer contains {old!r}: rewrite this buggy twin'
    return src.replace(old, new)


def twin_of(src):
    return extract_source(src, NAMES, filename=H28, allow_calls=('INTACT', 'RATIO_MED'))


def at(mod, root):
    mod._ns['P'] = root; return mod


# ==================================================================================================================================
# FE-148: amplitude from the design's own rotation at the moment-control peak
# ==================================================================================================================================
def write_physio_v3(root, name, rot, reach):
    """physio_v3 run of one design: window w ramps its rotation to rot[w] at its peak; reach[w] False = the run stopped early in w."""
    d = os.path.join(root, 'human_study/al_v2/physio_v3', name); os.makedirs(d)
    wins = [dict(name=w, t0=3.5 + i, t_peak=4.0 + i, t1=4.5 + i) for i, w in enumerate(WINS)]
    json.dump(dict(windows=wins), open(os.path.join(d, 'physio_schedule.json'), 'w'))
    with open(os.path.join(d, 'C3pot.txt'), 'w') as f:
        for w in wins:
            end = w['t_peak'] if reach[w['name']] else w['t0'] + 0.2
            for k in range(int(round((end - w['t0']) / 0.05)) + 1):
                t = round(w['t0'] + 0.05 * k, 6); v = [2.0, 0.1, 0.2, 0.3, 0.001, -0.002, 0.003] + [0.0] * 6
                v[AX[w['name']]] = rot[w['name']] * (t - w['t0']) / 0.5
                f.write(f'*Time = {t}\n' + ','.join(f'{x:.9g}' for x in v) + '\n')


def prop_amplitude_from_own_rotation(impl, root, rot, reach):
    write_physio_v3(root, 'p001', rot, reach)
    got = impl('p001')
    for w in WINS:
        want = 1.15 * abs(rot[w]) if reach[w] else 1.4 * h28.RATIO_MED[w] * h28.INTACT[w]
        assert abs(got[w] - want) <= 1e-6 * want, f'{w}: amplitude {got[w]}, design rotation at the peak {rot[w]} (reached {reach[w]}), expected {want}'


rot_st = st.fixed_dictionaries({w: st.floats(0.01, 0.09).map(lambda x: round(x, 5)) | st.floats(-0.09, -0.01).map(lambda x: round(x, 5)) for w in WINS})
reach_st = st.fixed_dictionaries({w: st.sampled_from([True, True, False]) for w in WINS})


@pytest.mark.fe('FE-148')
@settings(max_examples=30)
@given(rot=rot_st, reach=reach_st)
def test_amplitude_is_the_designs_own_rotation_or_the_ratio_fallback(tmp_path, rot, reach):
    with Box(tmp_path) as root: prop_amplitude_from_own_rotation(at(h28, root).rot_targets, root, rot, reach)


# ==================================================================================================================================
# previous runs for the retarget (sequential or split)
# ==================================================================================================================================
def ramp_rows(amp, peak, p, n=20, t0=3.5, tp=4.0, stop=None):
    """(t, M) of one window's up-ramp: M = peak x (theta / amp)^p; stop = fraction of the ramp after which the run died."""
    rows = []
    for k in range(1, n + 1):
        t = t0 + (tp - t0) * k / n
        if stop is not None and k / n > stop: break
        rows.append((round(t, 6), peak * (k / n) ** p))
    return rows


def write_drive(path, per_joint):
    """drive.txt: per_joint {joint id: (dof, [(t, M)])}; every logged time carries one line per joint with data at that time."""
    times = sorted({t for _, rows in per_joint.values() for t, _ in rows})
    with open(path, 'w') as f:
        for t in times:
            f.write(f'*Time = {t}\n')
            for j, (dof, rows) in sorted(per_joint.items()):
                m = dict(rows).get(t)
                if m is None: continue
                v = [j, 0.1, 0.2, 0.3, 1.0, 1.0, 1.0]; v[COL[dof]] = -m          # sign is irrelevant (|M| is read)
                f.write(','.join(f'{x:.9g}' for x in v) + '\n')


def write_prev(root, dirname, amp, series, split, ran=True):
    """A previous physio_rot run of a design. series {window: [(t_rel, M)]} with t_rel in (0, 0.5]; ran False = never-run build dir."""
    d = os.path.join(root, dirname); os.makedirs(d)
    names = list(series)
    if split:
        json.dump(dict(rot_rad=amp, target_moment_Nmm=MT, windows=[dict(name=w, dof=DOF[w]) for w in names]), open(os.path.join(d, 'physio_schedule.json'), 'w'))
        json.dump(dict(windows=names), open(os.path.join(d, 'split.json'), 'w'))
        for w in names:
            wd = os.path.join(d, 'w_' + w); os.makedirs(wd)
            json.dump(dict(rot_rad=amp, target_moment_Nmm=MT, windows=[dict(name=w, dof=DOF[w], t0=3.5, t_peak=4.0, t1=4.0)]), open(os.path.join(wd, 'physio_schedule.json'), 'w'))
            if ran: write_drive(os.path.join(wd, 'drive.txt'), {1: (DOF[w], [(round(3.5 + t, 6), m) for t, m in series[w]])})
    else:
        wins = [dict(name=w, dof=DOF[w], t0=3.5 + i, t_peak=4.0 + i, t1=4.5 + i) for i, w in enumerate(names)]
        json.dump(dict(rot_rad=amp, target_moment_Nmm=MT, windows=wins), open(os.path.join(d, 'physio_schedule.json'), 'w'))
        if ran: write_drive(os.path.join(d, 'drive.txt'), {i + 1: (DOF[w], [(round(3.5 + i + t, 6), m) for t, m in series[w]]) for i, w in enumerate(names)})
    return d


def rel(rows): return [(round(t - 3.5, 6), m) for t, m in rows]


@st.composite
def windows_case(draw):
    names = draw(st.lists(st.sampled_from(WINS), min_size=1, max_size=4, unique=True))
    amp = {w: draw(st.sampled_from([0.035, 0.05, 0.0507, 0.08, 0.126, 0.161])) for w in WINS}
    spec = {w: (draw(st.sampled_from(['below', 'below', 'reached', 'stopped'])), draw(st.floats(0.3, 0.95)), draw(st.floats(1.0, 1.6))) for w in names}
    return names, amp, spec


def series_of(names, amp, spec):
    out = {}
    for w in names:
        kind, frac, p = spec[w]
        peak = frac * MT if kind != 'reached' else (1.0 + frac) * MT
        out[w] = rel(ramp_rows(amp[w], peak, p, stop=0.6 if kind == 'stopped' else None))
    return out


# ==================================================================================================================================
# FE-153: windows below the target get a larger, capped amplitude; windows that reached it keep theirs
# ==================================================================================================================================
def prop_second_pass(impl, root, names, amp, spec, split):
    prev = os.path.join(root, 'prev'); write_prev(prev, 'p001_gpu1', amp, series_of(names, amp, spec), split)
    got = impl('p001', prev, dict(amp))
    for w in WINS:
        kind = spec[w][0] if w in spec else None
        if kind == 'below':
            assert amp[w] < got[w] <= 2.5 * amp[w] + 1e-12, f'{w} ended below the target: amplitude {amp[w]} -> {got[w]} (must grow, at most 2.5 x)'
        else:
            assert got[w] == amp[w], f'{w} ({kind or "not in the run"}): amplitude changed {amp[w]} -> {got[w]}'


@pytest.mark.fe('FE-153')
@settings(max_examples=40)
@given(case=windows_case(), split=st.booleans())
def test_windows_below_the_target_get_a_larger_capped_amplitude(tmp_path, case, split):
    with Box(tmp_path) as root: prop_second_pass(at(h28, root).rot_retarget, root, *case, split)


# ==================================================================================================================================
# FE-168: a directory without run data never decides the amplitude
# ==================================================================================================================================
def prop_build_dir_never_used(impl, root, names, amp, spec, split, runs, bare_build):
    """runs: suffixes of the run copies ('' = ran in place in the bare dir); bare_build: a never-run bare build dir exists as well.
    The amplitudes must equal those computed with the never-run directories removed."""
    s = series_of(names, amp, spec); full, clean = os.path.join(root, 'full'), os.path.join(root, 'clean')
    for base in (full, clean):
        for sfx in runs: write_prev(base, 'p036' + sfx, amp, s, split)
    if bare_build and '' not in runs: write_prev(full, 'p036', amp, s, split, ran=False)
    if bare_build: write_prev(full, 'p036_gpu0', amp, s, split, ran=False)           # h18 copies the inputs before it checks for idle cores
    write_prev(full, 'p036_gpu7', amp, s, split, ran=False)
    got, want = impl('p036', full, dict(amp)), impl('p036', clean, dict(amp))
    assert got == want, f'a never-run directory changed the amplitudes: {got} vs {want} from the run copies only ({sorted(os.listdir(full))})'


@pytest.mark.fe('FE-168')
@settings(max_examples=40)
@given(case=windows_case(), split=st.booleans(), runs=st.sampled_from([('_gpu1',), ('_gpu3',), ('',), ('_gpu1', '_gpu3')]), bare_build=st.booleans())
def test_never_run_build_directory_never_decides_the_amplitude(tmp_path, case, split, runs, bare_build):
    with Box(tmp_path) as root: prop_build_dir_never_used(at(h28, root).rot_retarget, root, *case, split, runs, bare_build)


# ==================================================================================================================================
# FE-176: one isolated spike changes nothing
# ==================================================================================================================================
def spiked(rows, k):
    t, m = rows[k]; out = list(rows); out[k] = (t, m + max(3.0 * MT, 4.0 * abs(m))); return out


def prop_spike_removed(impl, rows, k):
    """despike of a clean stiffening ramp keeps it whole; with one interior state spiked, it returns the ramp without that state."""
    assert impl(rows, MT) == rows, 'a clean ramp lost states'
    got = impl(spiked(rows, k), MT)
    assert got == rows[:k] + rows[k + 1:], f'spike at state {k}: kept {len(got)} of {len(rows)} states; spike kept: {spiked(rows, k)[k] in got}'


def prop_spike_does_not_move_the_amplitude(impl, root, names, amp, spec, w, k):
    s = series_of(names, amp, spec); sp, rm = dict(s), dict(s)
    sp[w] = spiked(s[w], k); rm[w] = s[w][:k] + s[w][k + 1:]
    write_prev(os.path.join(root, 'a'), 'p100_gpu1', amp, sp, False); write_prev(os.path.join(root, 'b'), 'p100_gpu1', amp, rm, False)
    a, b = impl('p100', os.path.join(root, 'a'), dict(amp)), impl('p100', os.path.join(root, 'b'), dict(amp))
    assert a == b, f'{w}: a spike at state {k} moved the amplitude {b[w]} -> {a[w]}'


th_ramp = st.builds(lambda n, peak, p, amp: [(round(amp * i / n, 9), peak * (i / n) ** p) for i in range(1, n + 1)],
                    st.integers(6, 30), st.floats(300.0, 2200.0), st.floats(1.0, 1.6), st.sampled_from([0.05, 0.126]))


@pytest.mark.fe('FE-176')
@settings(max_examples=80)
@given(rows=th_ramp, data=st.data())
def test_isolated_spike_is_dropped_and_nothing_else(rows, data):
    prop_spike_removed(h28.despike, rows, data.draw(st.integers(1, len(rows) - 2)))


@pytest.mark.fe('FE-176')
@settings(max_examples=30)
@given(case=windows_case(), data=st.data())
def test_isolated_spike_does_not_move_the_retargeted_amplitude(tmp_path, case, data):
    names, amp, spec = case; w = data.draw(st.sampled_from(names))
    with Box(tmp_path) as root: prop_spike_does_not_move_the_amplitude(at(h28, root).rot_retarget, root, names, amp, spec, w, data.draw(st.integers(1, 17 if spec[w][0] != 'stopped' else 10)))


# ==================================================================================================================================
# the properties catch the original mistakes
# ==================================================================================================================================
@pytest.mark.fe('FE-148')
@pytest.mark.fe('FE-153')
@pytest.mark.fe('FE-168')
@pytest.mark.fe('FE-176')
def test_retarget_properties_catch_the_original_bugs(tmp_path):
    intact = lambda name: dict(h28.INTACT)                                                    # FE-148: the intact ROM as amplitude
    with Box(tmp_path) as root: assert_catches(prop_amplitude_from_own_rotation, intact, root, {w: 0.03 for w in WINS}, {w: True for w in WINS})
    first_pass_only = lambda name, prev, base: dict(base)                                     # FE-153: no second pass
    case = (['flexion', 'extension'], {w: 0.05 for w in WINS}, {'flexion': ('below', 0.3, 1.0), 'extension': ('reached', 0.2, 1.2)})
    with Box(tmp_path) as root: assert_catches(prop_second_pass, first_pass_only, root, *case, True)
    uncapped = twin_of(mutant(H28_SRC, "out[w['name']] = min(max(new, 1.1 * amp[w['name']]), 2.5 * amp[w['name']])", "out[w['name']] = max(new, 1.1 * amp[w['name']])"))
    with Box(tmp_path) as root: assert_catches(prop_second_pass, at(uncapped, root).rot_retarget, root, *case, False)
    first_dir = twin_of(mutant(H28_SRC, "            if not any(up for _, up in curves): continue", "            pass"))   # FE-168: first matching dir
    with Box(tmp_path) as root: assert_catches(prop_build_dir_never_used, at(first_dir, root).rot_retarget, root, *case, True, ('_gpu1',), True)
    rows = [(0.005 * i, 60.0 * i) for i in range(1, 21)]
    assert_catches(prop_spike_removed, lambda up, Mt: [(th, m) for th, m in up if th > 0], rows, 9)     # FE-176: no despike
    no_despike = twin_of(mutant(H28_SRC, '            up = despike(up, Mt)', '            up = list(up)'))
    with Box(tmp_path) as root: assert_catches(prop_spike_does_not_move_the_amplitude, at(no_despike, root).rot_retarget, root, *case, 'flexion', 9)
