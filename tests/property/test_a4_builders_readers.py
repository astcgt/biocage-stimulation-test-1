"""Builders and readers next to the verdict chain: the time-step curve (h14), the first inverted block (h34), the pooled design
figure (h41), the proposal de-duplication (h22) and two hold-test readers (v17f, v17g).

Fixed errors behind these properties (DECISIONS 2026-11-03 ... 2026-11-08):
  FE-203  the active-learning proposer re-sampled four finished designs (p082 = p088, p092 = p117, p093 = p145, p100 = p142);
  FE-205  element inversions were attributed by per-block counts and by the block check order (bone first); the only reliable
          attribution is the block of the FIRST inverted element of the log;
  FE-249  a figure plotted every run id on its own, so one run of a failing group of identical inputs sat in the pass zone;
  FE-252  the dtmax step curve was written as if a step curve keeps the value of the previous point; FEBio gives the value of the
          NEXT point, so the small steps landed before the hold and not in it;
  FE-258  the printed 'creep' of the auto-stepper block test interpolates x(0.5) across the last ramp increment;
  FE-269  the hold-test reader was a scratch script, and a killed run (no termination line) reads 'running'.

How the production code is reached
  h14_build_case.py and h34_window_scan.py execute at import: their functions are taken with `extract()`. h41 has a __main__ guard
  and is imported; its figure class is replaced, in memory, by a stand-in that stops at the first drawing call, so the pooling
  code of figure2 runs unchanged and nothing is drawn or saved. h22's cmd_next is taken with `extract()` and gets stand-ins for
  the state file, the surrogate model and the launcher. The two verification readers sit in script bodies that launch the solver:
  the reader statements themselves are located in the production source (syntax tree) and executed on generated states.
"""
import ast, bisect, collections, glob, os, re, shutil, sys, tempfile, types, xml.etree.ElementTree as ET
import numpy as np
import pytest
from hypothesis import given, settings, strategies as st
from _harness import E, P, load_module, extract, extract_source, git_source, assert_catches

H14 = os.path.join(P, 'scripts', '3_cage_case', 'h14_build_case.py')
H34 = os.path.join(P, 'scripts', '8_audit', 'h34_window_scan.py')
H41 = os.path.join(P, 'scripts', '8_audit', 'h41_main_results_figs.py')
H22 = os.path.join(P, 'scripts', '6_active_learning', 'h22_active_learning.py')
V17F = os.path.join(E, 'gpufe', 'verify', 'v17f_block_patch.py')
V17G = os.path.join(E, 'gpufe', 'verify', 'v17g_hold_restart.py')
read = lambda p: open(p, encoding='utf-8').read()


class Box:
    def __init__(self, base): self.base = str(base)
    def __enter__(self): self.d = tempfile.mkdtemp(dir=self.base); return self.d
    def __exit__(self, *a): shutil.rmtree(self.d, ignore_errors=True)


def mutant(src, old, new):
    assert src.count(old) == 1, f'the production text changed: {old!r}'
    return src.replace(old, new)


# ---- FE-252: the dtmax step curve ---------------------------------------------------------------------------------------------------
STEPS = (0.0, 1.0, 2.0, 3.0)                       # start of distraction, insertion, release, physiological phase (platform schedule)
H14_NAMES = ['control', 'lc', 'DIST_DT', 'REL_DTMAX']


def solver_step_value(pts, t):
    """FEBio's value of a STEP load curve at time t (third_party/FEBio/FECore/PointCurve.cpp, value() and binarySearch()): the y of
    the first point whose x is strictly greater than t. The time-step controller evaluates the curve at the START of an increment
    (FETimeStepController.cpp: dtmax = lc.value(told))."""
    xs = [p[0] for p in pts]
    if t <= xs[0]: return pts[0][1]
    if t >= xs[-1]: return pts[-1][1]
    return pts[bisect.bisect_right(xs, t)][1]


def previous_point_value(pts, t):
    """The reading the curve was written for: the value of a point holds from that point on."""
    return pts[max(bisect.bisect_right([p[0] for p in pts], t) - 1, 0)][1]


class Builder:
    """control() of a given h14 source, called on generated settings; returns the step curve parsed back from the deck XML."""
    def __init__(self, src=None):
        self.prm = {}; kw = dict(inject=dict(prm=self.prm), allow_calls=('DIST_DT', 'REL_DTMAX'))
        self.f = extract(H14, H14_NAMES, **kw) if src is None else extract_source(src, H14_NAMES, filename=H14, **kw)

    def own(self, prm, t):                           # the step's own dtmax at time t
        return (self.f.DIST_DT, prm['insert_dt'], self.f.REL_DTMAX, prm['physio_dt'])[bisect.bisect_right(STEPS, t) - 1]

    def __call__(self, prm):
        self.prm.clear(); self.prm.update(prm); LD = ET.Element('LoadData')
        self.f._ns.update(prm=self.prm, lcs={}, LD=LD, lc_base=0, ET=ET)
        step = ET.Element('Step'); self.f.control(step, 10, 0.05, 0.05)
        c = LD.find('loadcurve'); ref = step.find('.//time_stepper/dtmax[@lc]')
        assert c is not None and c.get('type') == 'step' and ref is not None and ref.get('lc') == c.get('id'), 'no step curve on dtmax'
        return [tuple(float(v) for v in p.text.split(',')) for p in c.findall('point')]


PROD = Builder()


def reference_curve(prm):
    """A curve written for the solver's reading (the value of a point holds on the interval that ENDS at it). Not production code:
    it shows that the property below can be met."""
    wins = sorted(prm['dtmax_windows']); cuts = sorted({*STEPS[1:], 1e3, *(w for w0, w1, _ in wins for w in (w0, w1))})
    pts, a = [(0.0, PROD.own(prm, 0.0))], 0.0
    for b in cuts:
        inside = [wv for w0, w1, wv in wins if w0 <= a and b <= w1]
        pts.append((b, inside[0] if inside else PROD.own(prm, 0.5 * (a + b)))); a = b
    return pts


def prop_window_gets_its_value(build, prm):
    """Ledger invariant: for every requested window [w0, w1, v] the dtmax that FEBio evaluates from the generated curve is v for
    the increments that start inside the window, and the step's own dtmax outside every window."""
    pts = build(prm); wins = sorted(prm['dtmax_windows'])
    assert all(a[0] <= b[0] for a, b in zip(pts, pts[1:])), f'curve points out of order: {pts}'
    cuts = sorted({*STEPS, 8.0, *(w for w0, w1, _ in wins for w in (w0, w1))})
    for a, b in zip(cuts, cuts[1:]):
        inside = [wv for w0, w1, wv in wins if w0 <= a and b <= w1]
        for t in (a + 0.1 * (b - a), 0.5 * (a + b), b - 0.1 * (b - a)):
            want = inside[0] if inside else PROD.own(prm, t); got = solver_step_value(pts, t)
            assert abs(got - want) <= 1e-5 * want, f'windows {wins}: an increment that starts at t {t:.4f} gets dtmax {got}, requested {want}; curve {pts}'


@st.composite
def window_settings(draw):
    """1-3 separate windows on a 0.05 grid in t 0.2 ... 6 (they may start on, end on or straddle a step boundary)."""
    k = draw(st.integers(1, 3)); edges = sorted(draw(st.lists(st.integers(4, 120), min_size=2 * k, max_size=2 * k, unique=True)))
    wins = [[round(0.05 * edges[2 * i], 2), round(0.05 * edges[2 * i + 1], 2), draw(st.sampled_from([0.002, 0.005, 0.0125, 0.025]))] for i in range(k)]
    return dict(dtmax_windows=draw(st.permutations(wins)), insert_dt=draw(st.sampled_from([0.1, 0.01])), physio_dt=draw(st.sampled_from([0.05, 0.1])))


HOLD_B = dict(dtmax_windows=[[3.9, 4.4, 0.0125]], insert_dt=0.01, physio_dt=0.05)        # class pilot_holdB as built on 2026-11-05


@pytest.mark.fe('FE-252')
@pytest.mark.xfail(strict=True, reason='NEW FINDING: h14_build_case.py control() (dtmax_windows branch) still writes the curve for the '
                   'previous-point reading: a window [3.9, 4.4, 0.0125] gives dtmax 0.0125 on t 3 ... 3.9 and 0.05 inside the window. '
                   'Only the settings were changed (pilot_holdE writes shifted windows); the builder was not.')
@settings(max_examples=40)
@given(prm=window_settings())
def test_time_step_window_gets_its_value(prm):
    prop_window_gets_its_value(PROD, prm)


@pytest.mark.fe('FE-252')
@settings(max_examples=60)
@given(prm=window_settings())
def test_time_step_window_property_can_be_met(prm):
    prop_window_gets_its_value(reference_curve, prm)


@pytest.mark.fe('FE-252')
def test_time_step_window_property_catches_the_original_curve():
    """The builder of the day the hold pilots B / C were built (git history), on the settings of pilot_holdB."""
    old = Builder(git_source(P, H14_REV, 'scripts/3_cage_case/h14_build_case.py'))
    assert old(HOLD_B)[-3:] == [(3.0, 0.05), (3.9, 0.0125), (4.4, 0.05)]            # the curve that is in the pilot_holdB decks
    assert_catches(prop_window_gets_its_value, old, HOLD_B)
    prop_window_gets_its_value(reference_curve, HOLD_B)


H14_REV = 'd5573191'                                 # revision whose h14 holds the dtmax_windows branch as it ran on 2026-11-05


def deck_curve(feb):
    """The dtmax step curve of a built deck (the load data and the steps are at the end of case.feb)."""
    with open(feb, 'rb') as f:
        f.seek(0, 2); f.seek(max(0, f.tell() - 600000)); s = f.read().decode('utf-8', 'ignore')
    i = re.search(r'<dtmax lc="(\d+)"', s)
    m = i and re.search(r'<loadcurve id="%s" type="step">(.*?)</loadcurve>' % i.group(1), s, re.S)
    return [tuple(float(v) for v in p.split(',')) for p in re.findall(r'<point>([^<]+)</point>', m.group(1))] if m else None


def increments(log):
    ts = [float(x) for x in re.findall(r'converged at time : ([\d.eE+-]+)', open(log, errors='ignore').read())]
    return [(a, b - a) for a, b in zip(ts, ts[1:]) if b > a]


def prop_increments_respect_the_curve(value, pts, incs):
    """No accepted increment is longer than the dtmax that the curve gives at its start (starts on a curve point are left out:
    the logged time is rounded)."""
    bad = [(t, dt, value(pts, t)) for t, dt in incs if min(abs(t - p[0]) for p in pts) > 1e-4 and dt > value(pts, t) * (1 + 1e-6) + 2e-5]
    assert not bad, f'{len(bad)} increments longer than dtmax; first (start, length, dtmax): {bad[0]}'


HOLD_RUNS = [('pilot_holdB', 'p139_gpu2'), ('pilot_holdC', 'p062_gpu1'), ('pilot_holdC', 'p139_gpu2'), ('pilot_holdE', 'p062_gpu1'), ('pilot_holdE', 'p139_gpu2')]


@pytest.mark.data
@pytest.mark.fe('FE-252')
def test_solver_logs_follow_the_next_point_reading():
    """The reading of the step curve used in the properties above is the one the solver logs of the hold pilots show: every
    accepted increment obeys the next-point value, and the B / C runs break the previous-point reading (hold increments > dtmax)."""
    seen, natural, split = 0, 0, 0
    for c, d in HOLD_RUNS:
        rd = os.path.join(P, 'human_study', 'al_v2', c, d)
        if not os.path.exists(rd + '/case.feb'): continue
        pts = deck_curve(rd + '/case.feb'); incs = [i for log in [rd + '/case.log'] + sorted(glob.glob(rd + '/w_*/case.log')) if os.path.exists(log) for i in increments(log)]
        if not pts or not incs: continue
        seen += 1; prop_increments_respect_the_curve(solver_step_value, pts, incs)
        if c in ('pilot_holdB', 'pilot_holdC') and max(t for t, _ in incs) > 4.0:
            natural += 1
            try: prop_increments_respect_the_curve(previous_point_value, pts, incs)
            except AssertionError: split += 1
    if not seen: pytest.skip('no hold-pilot deck with logs on this machine')
    assert split == natural, 'a B / C hold run agrees with the previous-point reading'
    assert_catches(prop_increments_respect_the_curve, previous_point_value, [(3.0, 0.05), (3.9, 0.002), (4.4, 0.05)], [(3.95, 0.02)])
    prop_increments_respect_the_curve(solver_step_value, [(3.0, 0.05), (3.9, 0.002), (4.4, 0.05)], [(3.95, 0.02), (3.5, 0.002)])


# ---- FE-205: the block of the first inverted element --------------------------------------------------------------------------------
BLOCKS = ['C3_cortical', 'C3_cancellous', 'C4_cortical', 'C4_cancellous', 'annulus', 'cage_hard', 'cage_soft']
h34 = extract(H34, ['negjac_blocks', 'block_ranges'])


def write_mesh_and_log(root, sizes, ids):
    """case.feb with one <Elements> block per (name, size), contiguous ids from 1; a log that reports the inverted ids in order."""
    rng, eid = {}, 1
    with open(os.path.join(root, 'case.feb'), 'w') as f:
        f.write('<febio_spec version="4.0"><Mesh>\n')
        for k, (name, n) in enumerate(sizes):
            f.write(f'<Elements type="hex8" mat="{k + 1}" name="{name}">\n' + ''.join(f'\t<elem id="{eid + i}">1,2,3,4,5,6,7,8</elem>\n' for i in range(n)) + '</Elements>\n')
            rng[name] = (eid, eid + n - 1); eid += n
        f.write('</Mesh></febio_spec>\n')
    with open(os.path.join(root, 'case.log'), 'w') as f:
        f.write(' ===== beginning time step 12 : 1.4 =====\n')
        for e in ids: f.write(f' *ERROR: Negative jacobian was detected at element {e} at gauss point 3\n jacobian = -0.731\n')
        f.write(' ------- failed to converge at time : 1.4\n')
    return rng


def prop_first_inverted_block(impl, root, sizes, ids):
    """The attributed block is the block of the first reported element id: independent of the counts and of the block order."""
    rng = write_mesh_and_log(root, sizes, ids); block = lambda e: next((b for b, (a, z) in rng.items() if a <= e <= z), 'unknown')
    got = h34.block_ranges(os.path.join(root, 'case.feb'))
    assert got == rng, f'block ranges {got}, written {rng}'
    want = block(ids[0]) if ids else None
    for order in (list(rng), list(rng)[::-1], sorted(rng, key=lambda b: -sum(block(e) == b for e in ids))):
        counts, n, first = impl(os.path.join(root, 'case.log'), {b: rng[b] for b in order})
        assert first == want, f'first inverted element {ids[:1]} is in {want}; attributed to {first} (counts {counts}, block order {order})'
        assert n == len(ids) and counts == dict(collections.Counter(block(e) for e in set(ids)))


def twin_most_counted(log, rng):
    """The 2026-11-02 reading: the block with the most reported elements."""
    c, n, _ = h34.negjac_blocks(log, rng); return c, n, (max(c, key=c.get) if c else None)


def twin_block_check_order(log, rng):
    """Attribution in the order in which the blocks are checked (bone first)."""
    c, n, _ = h34.negjac_blocks(log, rng); return c, n, next((b for b in rng if b in c), None)


@st.composite
def inversion_logs(draw):
    names = draw(st.permutations(BLOCKS)); sizes = [(b, draw(st.integers(1, 12))) for b in names[:draw(st.integers(2, 7))]]
    total = sum(n for _, n in sizes)
    return sizes, draw(st.lists(st.integers(1, total + 3), max_size=40))             # ids past the last block: 'unknown'


@pytest.mark.fe('FE-205')
@settings(max_examples=60)
@given(case=inversion_logs())
def test_inversions_are_attributed_to_the_first_inverted_block(tmp_path, case):
    with Box(tmp_path) as root: prop_first_inverted_block(h34.negjac_blocks, root, *case)


@pytest.mark.fe('FE-205')
def test_first_block_property_catches_the_count_reading(tmp_path):
    sizes = [('C3_cortical', 60), ('C4_cortical', 60), ('cage_hard', 10), ('cage_soft', 10)]
    ids = [135] + list(range(1, 51)) + [136]                                         # first cage_soft, then 50 cortical ids (the per-domain cap)
    for twin in (twin_most_counted, twin_block_check_order):
        with Box(tmp_path) as root: assert_catches(prop_first_inverted_block, twin, root, sizes, ids)
    with Box(tmp_path) as root: prop_first_inverted_block(h34.negjac_blocks, root, sizes, ids)


# ---- FE-249: identical inputs are one design in the figure --------------------------------------------------------------------------
h41 = load_module(H41)
ZONE = (1.0, 3.0)                                    # the pass zone the figure draws: slip fraction <= 1, bond shear <= 3 MPa


class _Stop(Exception): pass


class _Figure:
    """Stand-in for the figure class: the first drawing call hands back the rows that figure2 is about to plot."""
    def __init__(self, h): self.fig = None
    def label(self, *a, **k): raise _Stop(sys._getframe(1).f_locals['rows'])


def pooled_rows(mod, D):
    """(rows figure2 plots, None) or (None, rows it reports inside the pass zone): the production pooling code, nothing drawn."""
    keep, mod.F = mod.F, _Figure
    try: mod.figure2(D)
    except _Stop as s: return s.args[0], None
    except AssertionError as a: return None, a.args[0]
    finally: mod.F = keep
    raise RuntimeError('figure2 returned without a drawing call')


def figure_data(groups):
    """groups [[(slip, shear) per run], ...] -> the dictionary figure2 reads (friction rows, shear rows, parameters, run scan)."""
    V, S, par, scan, want, k = {'_meta': {}}, {}, {}, [], {}, 0
    for g, runs in enumerate(groups):
        ids = []
        for slip, shear in runs:
            p = f'p{k:03d}'; k += 1; ids.append(p); par[p] = dict(grad='axial', fab='mix')
            V[p] = dict(verdict='pass' if slip <= 1 else 'fail', windows=dict(flexion=dict(eval_point='ROM', u_h_at_rom=slip, post_at_rom=0.0),
                                                                              extension=dict(eval_point='1.5Nm', u_h_at_1p5Nm=0.5 * slip, post_at_1p5Nm=0.0)))
            S[p] = dict(verdict='pass' if shear <= 3 else 'fail', windows=dict(flexion=dict(shear_p99_at_rom=shear), extension=dict(shear_p99_at_rom=0.5 * shear)))
            scan += [dict(set='physio_fric3', dir=p, case=f'input{g:02d}'), dict(set='physio_fric3', dir=p + '_gpu1', case=f'input{g:02d}'),
                     dict(set='physio_rot', dir=p + '_gpu0', case=f'other{k:03d}')]
        want[frozenset(ids)] = (max(s for s, _ in runs), max(h for _, h in runs))
    return dict(V=V, S=S, par=par, scan=scan), want


def prop_figure_shows_each_design_at_its_worst(mod, groups):
    """Runs of identical inputs are one design, shown at its worst slip and worst shear; no run of a failing group is in the pass zone."""
    D, want = figure_data(groups); rows, inside = pooled_rows(mod, D)
    zone = {ids for ids, (s, h) in want.items() if s <= ZONE[0] and h <= ZONE[1]}
    if rows is None:                                 # the figure refuses to draw: it found something in the pass zone
        got = {frozenset(r.get('ids', [r['p']])) for r in inside}
        assert zone and got == zone, f'reported in the pass zone: {sorted(map(sorted, got))}; pooled designs in the zone: {sorted(map(sorted, zone))}'
    else:
        got = {frozenset(r['ids']): (r['slip'], r['shear']) for r in rows}
        assert got == want, f'plotted {got}, pooled designs {want}'


RUN = st.tuples(st.sampled_from([0.4, 0.8, 1.0, 1.2, 1.5]), st.sampled_from([1.5, 3.0, 4.0, 12.0]))


@pytest.mark.fe('FE-249')
@settings(max_examples=60)
@given(groups=st.lists(st.lists(RUN, min_size=1, max_size=3), min_size=1, max_size=5))
def test_figure_shows_identical_inputs_as_one_design_at_its_worst(groups):
    prop_figure_shows_each_design_at_its_worst(h41, groups)


@pytest.mark.fe('FE-249')
def test_figure_property_catches_per_run_plotting():
    twin = types.ModuleType('h41_twin'); twin.__file__ = H41
    exec(compile(mutant(read(H41), "gid[key.get(r['p'], r['p'])].append(r)", "gid[r['p']].append(r)"), H41, 'exec'), twin.__dict__)
    groups = [[(0.8, 2.0), (1.4, 2.0)], [(1.2, 12.0)]]                               # p100 = p142: one in-limit run in a failing group
    assert_catches(prop_figure_shows_each_design_at_its_worst, twin, groups)
    prop_figure_shows_each_design_at_its_worst(h41, groups)


# ---- FE-203: no proposal repeats a known design -------------------------------------------------------------------------------------
H22_NAMES = ['cmd_next', 'encode', 'x_from_unit', 'COMBOS', 'BOUNDS', 'CONT', 'DESIGNS', 'GRADS', 'FABS', 'N_MAX', 'CAP_MIN', 'HIST_EVERY']
H22_SRC = read(H22)
DUP_LINE = "if any(r['combo'] == c['combo'] and abs(r['du'] - c['du']) < 0.01 for c in taken): continue"
DUP_TOL = float(re.search(r"abs\(r\['du'\] - c\['du'\]\) < ([\d.]+) for c in taken", H22_SRC).group(1))   # the band of the code under test


def proposer(src=None):
    return extract(H22, H22_NAMES, allow_calls=('COMBOS', 'BOUNDS')) if src is None else extract_source(src, H22_NAMES, inject={}, filename=H22, allow_calls=('COMBOS', 'BOUNDS'))


h22 = proposer()


def prop_no_proposal_repeats_a_known_design(f, known, cands, q):
    """known [(combo, du, status)], cands [(combo, du, score)]: no proposed point has the combo and the design coordinate (within
    the code's tolerance) of an existing point of ANY status, or of another point of the same batch."""
    pts = [dict(id=i, x=f.x_from_unit(f.COMBOS[c], [du, 0.5, 0.5, 0.5]), status=s, res=dict(y=0.1 * i, C=500.0)) for i, (c, du, s) in enumerate(known)]
    state = dict(points=pts, batches=[], history=[]); n0 = len(pts)
    f._ns.update(load=lambda: state, save=lambda s: None, log=lambda m: None, fit_gp=lambda X, y: None, batch_size=lambda: q, build_and_queue=lambda s, ids: None,
                 robust_table=lambda my, mc: [dict(combo=c, du=du, ucb_y=u, mean_y=u, ucb_logC=10.0, mean_logC=10.0, worst_u=[0.5, 0.5, 0.5]) for c, du, u in cands])
    f.cmd_next(); new = state['points'][n0:]; lo, hi = f.BOUNDS['d']
    seen = [(c, du) for c, du, _ in known]
    assert len(new) <= q
    for p in new:
        c, du = f.COMBOS.index((p['x']['design'], p['x']['grad'], p['x']['fab'])), (p['x']['d'] - lo) / (hi - lo)
        hit = [k for k in seen if k[0] == c and abs(k[1] - du) < DUP_TOL - 1e-9]
        assert not hit, f'proposed combo {c} du {du:.3f}: the design of existing point(s) {hit}'
        seen.append((c, du))


DONE8 = [(2, 0.1 * i, 'done') for i in range(8)]     # cmd_next needs 8 finished points


@pytest.mark.fe('FE-203')
@settings(max_examples=60)
@given(more=st.lists(st.tuples(st.integers(0, 2), st.integers(0, 100).map(lambda k: k / 100), st.sampled_from(['done', 'failed', 'error', 'new', 'queued'])), max_size=8),
       cands=st.lists(st.tuples(st.integers(0, 2), st.integers(0, 200).map(lambda k: k / 200), st.floats(0, 5)), min_size=1, max_size=25), q=st.integers(1, 4))
def test_no_proposal_repeats_a_known_design(more, cands, q):
    prop_no_proposal_repeats_a_known_design(h22, DONE8 + more, cands, q)


@pytest.mark.fe('FE-203')
def test_proposal_property_catches_the_missing_comparison():
    old = proposer(mutant(H22_SRC, DUP_LINE, 'pass'))                                # before T26: compared with the busy points only
    known, cands = DONE8 + [(0, 0.30, 'done'), (0, 0.60, 'failed')], [(0, 0.30, 9.0), (0, 0.605, 8.0), (1, 0.80, 1.0)]
    assert_catches(prop_no_proposal_repeats_a_known_design, old, known, cands, 1)
    prop_no_proposal_repeats_a_known_design(h22, known, cands, 2)


# ---- FE-258 / FE-269: the hold-test readers -----------------------------------------------------------------------------------------
_CODE = {}


def statements(path, picks):
    """The production assignments whose targets are `picks` (name -> text the value must contain), compiled in source order."""
    if path not in _CODE:
        nodes = sorted((n for n in ast.walk(ast.parse(read(path))) if isinstance(n, ast.Assign) and ast.unparse(n.targets[0]) in picks
                        and picks[ast.unparse(n.targets[0])] in ast.unparse(n.value)), key=lambda n: (n.lineno, n.col_offset))
        assert [ast.unparse(n.targets[0]) for n in nodes] == list(picks), f'reader statements of {os.path.basename(path)} changed'
        _CODE[path] = compile(ast.Module(body=nodes, type_ignores=[]), path, 'exec')
    return _CODE[path]


def v17f_creep(ts, x):
    """The hold creep that the block-test reader prints for the rigid-body states (ts, x)."""
    ns = dict(np=np, ts=np.array(ts, float), x=np.array(x, float), ratio=0.5, E=10, n=10, tag='patch_auto', ok=True)
    exec(statements(V17F, {'at': 'np.interp', 'r': 'x05', "r['creep']": 'x10'}), ns); return ns['r']['creep']


def reference_creep(ts, x):
    """Drift between states that lie inside the hold (first state at or after t 0.5, state at t 1.0). Not production code."""
    hold = [v for t, v in zip(ts, x) if t >= 0.5 - 1e-9]; return hold[-1] - hold[0]


def prop_constant_hold_has_no_creep(creep, ramp, first, more, jump):
    """Block test: ramp to t 0.5, hold to t 1.0. The position is constant from the first hold state on -> creep 0."""
    t_hold = sorted({first, *more, 1.0}); ts = list(ramp) + t_hold; x = [0.2 * t for t in ramp] + [0.2 * ramp[-1] + jump] * len(t_hold)
    c = creep(ts, x)
    assert c is not None and abs(c) <= 1e-12, f'constant hold (states at t {t_hold}), printed creep {c}'


RAMP = st.lists(st.integers(1, 49), min_size=1, max_size=8, unique=True).map(lambda v: [k / 100 for k in sorted(v)])
MORE = st.lists(st.integers(61, 99).map(lambda k: k / 100), max_size=6)
JUMP = st.sampled_from([0.01, 0.05, 0.2])


@pytest.mark.fe('FE-258')
@given(ramp=RAMP, first=st.sampled_from([0.5, 0.52, 0.55, 0.6]), more=MORE, jump=JUMP)
def test_hold_creep_property_can_be_met(ramp, first, more, jump):
    prop_constant_hold_has_no_creep(reference_creep, ramp, first, more, jump)
    if first == 0.5: prop_constant_hold_has_no_creep(v17f_creep, ramp, first, more, jump)   # fixed stepping: a state at the hold start


@pytest.mark.fe('FE-258')
@pytest.mark.xfail(strict=True, reason='NEW FINDING (known, no fix in the ledger): v17f_block_patch.py still interpolates x(0.5) across the last ramp '
                   'increment; with the auto stepper (no state at t 0.5) a constant hold prints a non-zero creep.')
@given(ramp=RAMP, first=st.sampled_from([0.52, 0.55, 0.6]), more=MORE, jump=JUMP)
def test_hold_creep_is_zero_for_a_constant_hold_with_the_auto_stepper(ramp, first, more, jump):
    prop_constant_hold_has_no_creep(v17f_creep, ramp, first, more, jump)


def v17g_status(txt, alive):
    """The status statement of the hold-restart reader (since 2026-12-08 it also takes `alive`: a process still works in the window directory)."""
    ns = dict(txt=txt, alive=alive); exec(statements(V17G, {'st': 'running'}), ns); return ns['st']


def reference_status(txt, alive):
    tail = txt[-4000:]
    return 'NORMAL' if 'N O R M A L' in tail else 'ERROR' if 'E R R O R' in tail else 'running' if alive else 'stopped'


END = dict(normal='\n N O R M A L   T E R M I N A T I O N\n', error='\n E R R O R   T E R M I N A T I O N\n', none='')


def prop_run_status(status, n_lines, end, alive):
    txt = ''.join(f' ------- converged at time : {3.5 + 0.002 * i:.4f}\n' for i in range(n_lines)) + END[end]; s = status(txt, alive)
    if end != 'none': assert s == end.upper()
    elif alive: assert s == 'running'
    else: assert s != 'running', "no live process and no termination line in the log, status 'running'"


@pytest.mark.fe('FE-269')
@given(n=st.integers(0, 400), end=st.sampled_from(list(END)), alive=st.booleans())
def test_run_status_follows_the_termination_line(n, end, alive):
    prop_run_status(reference_status, n, end, alive)
    prop_run_status(v17g_status, n, end, alive)


@pytest.mark.fe('FE-269')
@given(n=st.integers(0, 400))
def test_killed_run_is_not_reported_as_running(n):
    """Fixed 2026-12-08 (was a strict expected failure): a killed run (no live process, no termination line) read 'running'."""
    prop_run_status(v17g_status, n, 'none', False)
    assert_catches(prop_run_status, lambda txt, alive: 'NORMAL' if 'N O R M A L' in txt[-4000:] else 'ERROR' if 'E R R O R' in txt[-4000:] else 'running', n, 'none', False)


def prop_every_result_has_a_writer(scripts, results):
    """scripts {stem: source}, results [stem of a result file]: a script of the repository is named like the result or names it."""
    orphan = sorted(r for r in results if not any(r.startswith(s) or r in src for s, src in scripts.items()))
    assert not orphan, f'result files without a writer script in the repository: {orphan}'


@pytest.mark.data
@pytest.mark.fe('FE-269')
@pytest.mark.xfail(strict=True, reason='NEW FINDING: biocage-evo results/gpufe_verify/v2/v17a_ladder.json has no writer script in gpufe/verify '
                   '(no script is named like it or names it).')
def test_every_verification_result_has_its_script_in_the_repository():
    res = glob.glob(os.path.join(E, 'results', 'gpufe_verify', 'v2', '*.json'))
    if not res: pytest.skip('no verification results on this machine')
    scripts = {os.path.basename(p)[:-3]: read(p) for p in glob.glob(os.path.join(E, 'gpufe', 'verify', 'v*.py'))}
    prop_every_result_has_a_writer(scripts, [os.path.basename(p)[:-5] for p in res])


@pytest.mark.fe('FE-269')
def test_writer_check_catches_a_result_from_a_scratch_script():
    prop_every_result_has_a_writer({'v17g_hold_restart': ''}, ['v17g_hold_restart', 'v17g_hold_restart_flexion'])
    prop_every_result_has_a_writer({'v17a_hold': "save('v17a_ladder', rows)"}, ['v17a_ladder'])
    with pytest.raises(AssertionError): prop_every_result_has_a_writer({'v17f_block_patch': ''}, ['v17g_hold_restart'])   # 2026-11-08: the reader was not in the repository
