"""Merged verdict classes (biocage-evo/ops/collect_split.py): unstable windows, identical designs, friction check of a tied pass.

Fixed errors behind these properties (DECISIONS 2026-11-02 18:00 ... 2026-11-04 12:20):
  FE-202  a window whose dropped states were the end of the ramp (did not end in a valid state) was not classed unstable;
  FE-204  identical designs under two ids received different verdicts (p082 open, p088 PASS): evidence was not merged;
  FE-221  the duplicate detection compared the full parameter set of the split runs only and missed five groups
          (p077 = p139, p143 = p092 = p117, ...): the friction check was not pooled;
  FE-212  (collect_split half) a tied pass that the friction check could not evaluate stayed a pass;
  FE-214  (collect_split half) the class of such a design did not follow the termination of the window (ERROR = computability).

How the production code is reached
  collect_split.py works at import and its class logic is in the script body. As in test_a4_fric_verdict_chain.py the production
  statements are executed one by one in a sandbox: E, R and OUT point to a generated tree (per-window e04 / e05 result files, case.json
  of every run directory, the friction verdict file), the worker pool is skipped (no window is recomputed), `open` is guarded.
  `signature` is a function and is also tested directly. Buggy twins = the production source with the historical mistake put back.
"""
import ast, json, os, shutil, tempfile
import pytest
from hypothesis import given, settings, strategies as st
from _harness import E, RES, extract, extract_source, assert_catches

CS = os.path.join(E, 'ops', 'collect_split.py')
SRC = open(CS, encoding='utf-8').read()
K = extract(CS, ['WIN', 'SUS', 'PEAK', 'signature'])
WIN, SUS, PEAK = K.WIN, K.SUS, K.PEAK
DESIGN_KEYS = ('E_hard', 'E_soft', 'theta', 'sig_hard', 'sig_soft', 'nu_soft', 'cage_mat')      # with the mesh file name: what defines a design
_PLANS = {}


def _plan(src):
    if src not in _PLANS:
        plan, closed = [], False
        for node in ast.parse(src).body:
            tg = {t.id for t in getattr(node, 'targets', []) if isinstance(t, ast.Name)}
            if tg & {'E', 'R', 'OUT'}: continue                                            # paths: given by the sandbox
            if isinstance(node, ast.With): continue                                        # worker pool (recomputes windows): not run
            plan.append(compile(ast.Module(body=[node], type_ignores=[]), CS, 'exec'))
            if (ast.get_source_segment(src, node) or '').startswith('json.dump(dict(classes=classes'): closed = True; break   # the prints after it are not run
        assert closed, 'collect_split.py changed its layout: adapt the sandbox'
        _PLANS[src] = plan
    return _PLANS[src]


def run_collect_split(root, src=SRC):
    """Run the production statements on the tree under root; -> per-design records (comp_by_design_merged.json content)."""
    ev = os.path.join(root, 'evo'); out = os.path.join(ev, 'results', 'method', 'split')

    def guarded_open(path, mode='r', *a, **k):
        if any(c in mode for c in 'wax+') and not os.path.abspath(path).startswith(os.path.abspath(root) + os.sep):
            raise RuntimeError(f'sandbox: a statement tried to write outside the sandbox: {path}')
        return open(path, mode, *a, **k)

    put_read_programs(root); put_holding_compression(root)
    ns = dict(__name__='_sandbox_', E=ev, R=os.path.join(root, 'al_v2') + os.sep, OUT=out, open=guarded_open)
    for code in _plan(src): exec(code, ns)
    return ns['comp']


def put_read_programs(root, mtime=0.0):
    """The two read programs of the sandbox tree (empty files). Since 2026-12-13 (PI pending item 34 (c)) the merge takes a stored read-out only when
    it is not older than its read program; the default date (1970) makes every generated read-out fresh. An existing file keeps its date."""
    for b in ('methods/e04_dislocation.py', 'methods/e05_compression.py', 'methods/e03_mu_req.py', 'common/xplt.py'):
        p = os.path.join(root, 'evo', b); os.makedirs(os.path.dirname(p), exist_ok=True)
        if not os.path.exists(p): open(p, 'w').close(); os.utime(p, (mtime, mtime))


def put_holding_compression(root):
    """results/method/fric/compression_under_friction.json with holds = True for every design of the tree, unless the test wrote the file itself.
    Since 2026-12-13 (PI pending item 33 (b)) a tied + friction pass stays PASS only with a holding record (the gate itself: test_x9_compression_under_friction.py)."""
    d = os.path.join(root, 'evo', 'results', 'method', 'fric'); f = os.path.join(d, 'compression_under_friction.json')
    if os.path.exists(f): return
    import glob, re
    ids = sorted({m.group(1) for x in glob.glob(os.path.join(root, 'al_v2', '*', 'p*')) for m in [re.match(r'(p\d{3})', os.path.basename(x))] if m})
    os.makedirs(d, exist_ok=True); json.dump(dict(designs={p: dict(holds=True, sustained_fric=0.09, peak_fric=dict(extension=0.2, flexion=0.21)) for p in ids}), open(f, 'w'))


def mutant(old, new):
    assert SRC.count(old) == 1, f'collect_split.py no longer contains {old!r}: rewrite this buggy twin'
    return SRC.replace(old, new)


# ---- generated result files ---------------------------------------------------------------------------------------------------------
PRM = dict(cage_npz='human_study/al/meshes/cage_A_axial_interleave_d0.800.npz', E_hard=500.0, E_soft=5.0, theta=0.3, sig_hard=30.0, sig_soft=3.0,
           nu_soft=0.45, cage_mat='neo-Hookean')
GOOD = lambda: {w: dict(reached=True, peak=0.2) for w in WIN}


def put_run(root, set_, dd, params, sus=None, wins=None):
    """One run directory (case.json) and, when wins is given, its per-window e04 / e05 result files as collect_split's `one` leaves them."""
    al = os.path.join(root, 'al_v2'); out = os.path.join(root, 'evo', 'results', 'method', 'split'); os.makedirs(out, exist_ok=True)
    d = os.path.join(al, set_, dd); os.makedirs(d, exist_ok=True); json.dump(dict(params=params), open(os.path.join(d, 'case.json'), 'w'))
    for wn, w in (wins or {}).items():
        chk = dict(n_rows=10, n_invalid=w.get('n_invalid', 0), monotonic=w.get('monotonic', True), complete=w.get('complete', True))
        tag = ('' if set_ == 'physio_rot_split2' else set_ + '__') + dd + '__' + wn
        json.dump(dict(case=os.path.join(al, set_, dd, 'w_' + wn), windows={wn: dict(
            target_reached=w['reached'], M_at_target=1500.0 if w['reached'] else 800.0, mu_squeeze=0.1, one_face_slip_bound_mm=0.1,
            cage_translation_tied_mm=[0.0, 0.0, 0.0], window_check=chk)}), open(os.path.join(out, tag + '.e04.json'), 'w'))
        json.dump(dict(sustained=sus, windows={wn: dict(peak=w['peak'], reached=w['reached'], window_check=chk)}), open(os.path.join(out, tag + '.e05.json'), 'w'))


def put_friction(root, table):
    """results/method/fric/verdicts.json: {design: kind}, kind in pass / fail / grey / open / open+error."""
    d = os.path.join(root, 'evo', 'results', 'method', 'fric'); os.makedirs(d, exist_ok=True)
    rec = lambda k: dict(verdict=k.split('+')[0], reasons=['extension@ROM u_h 0.70 post 0.70'] if k == 'fail' else [], windows={},
                         grey=['extension@ROM post 0.500 in grey zone'] if k == 'grey' else [], **(dict(open_reason='flexion did not reach the intact ROM or 1.5 N m') if k.startswith('open') else {}),
                         **(dict(computability=True) if k == 'open+error' else {}))
    json.dump({p: rec(k) for p, k in table.items() if k}, open(os.path.join(d, 'verdicts.json'), 'w'))


class Box:
    def __init__(self, base): self.base = str(base)
    def __enter__(self): self.d = tempfile.mkdtemp(dir=self.base); return self.d
    def __exit__(self, *a): shutil.rmtree(self.d, ignore_errors=True)


# ---- the properties, written once ---------------------------------------------------------------------------------------------------
def prop_unstable_window(src, root, w, n_invalid, monotonic, complete, peak):
    """One window did not reach the target; the other five are fine. It is unstable when states were dropped AND (|M| is not monotonic
    OR the ramp did not end in a valid state); an unstable window is no lower bound: its peak never fails the design."""
    wins = GOOD(); wins[w] = dict(reached=False, peak=peak, n_invalid=n_invalid, monotonic=monotonic, complete=complete)
    put_run(root, 'physio_rot_split2', 'p027_gpu1', PRM, sus=0.10, wins=wins)
    c = run_collect_split(root, src)['p027']
    unstable = n_invalid > 0 and not (monotonic and complete)
    assert c.get('unstable_windows', []) == ([w] if unstable else []), f'unstable windows {c.get("unstable_windows")}, rule says {unstable}'
    assert c['verdict'] != 'pass' and c['class'] != 'PASS', 'a design with a window below the target passed'
    if unstable: assert (c['verdict'], c['class']) == ('open', '[數值]/unstable-window'), f'unstable window, but {c["verdict"]} {c["class"]}'
    else: assert c['class'] == ('DESIGN/compression-peak-lowerbound' if peak > PEAK else '[觀測]/amplitude'), c['class']


def pooled_expectation(kinds):
    """Friction check of a group of identical designs: any fail fails the group, then grey, then pass (PI 2026-11-03 T26, 2026-11-10)."""
    v = [k.split('+')[0] for k in kinds if k]
    return 'fail' if 'fail' in v else 'grey' if 'grey' in v else 'pass' if 'pass' in v else 'open' if v else 'not run'


def prop_identical_designs(src, root, members, friction):
    """members {id: (set, run dir, extra parameters, sustained, windows or None)} - one design under several ids."""
    for q, (set_, dd, extra, sus, wins) in members.items(): put_run(root, set_, dd, dict(PRM, **extra), sus=sus, wins=wins)
    put_friction(root, friction)
    comp = run_collect_split(root, src); ids = sorted(members)
    for q in ids:
        assert q in comp, f'{q} has no record (an id without a split run of its own must inherit the pooled evidence)'
        assert comp[q].get('duplicates') == [o for o in ids if o != q], f'{q}: duplicates {comp[q].get("duplicates")}, the group is {ids}'
        assert comp[q]['gates']['dislocation_friction']['verdict'] == pooled_expectation(friction.get(o) for o in ids), \
            f'{q}: friction check {comp[q]["gates"]["dislocation_friction"]["verdict"]}, pooled rule says {pooled_expectation(friction.get(o) for o in ids)}'
    assert len({(comp[q]['verdict'], comp[q]['class']) for q in ids}) == 1, f'one design, different verdicts: { {q: comp[q]["class"] for q in ids} }'


def put_cycles(root, table, inplane=None):
    """results/method/e10/cyc8m03_summary.json: {design: state} with state steady / settling / ratcheting (8 cycles complete) or None (not complete).
    Since PI 2026-12-11 (pending item 42) 'stable or settling within 8 cycles' is a necessary condition of PASS (test_x6_cycle_gate.py);
    since PI 2026-12-14 (pending item 45 (a)) every cycle peak must also stay within 1.0 mm in any direction."""
    d = os.path.join(root, 'evo', 'results', 'method', 'e10'); os.makedirs(d, exist_ok=True)
    rec = lambda s: dict(complete=s is not None, state=s, state_reference=None, peaks_done=8 if s else 3, t_end=19.5 if s else 9.0,
                         peak_posterior_mm=[0.5 + 0.01 * i for i in range(8)] if s else [0.5, 0.6, 0.7], changes_mm=[0.01] * 7 if s else [0.1, 0.1], last_ratio=None, route='general insertion (rN)',
                         max_inplane_mm=0.6 if s else 0.7)
    # inplane: {design: max in-plane translation over all cycle peaks (mm), or 'absent' to drop the field} (PI 2026-12-14 item 45 (a), test_x6_cycle_gate.py)
    recs = {p: rec(s) for p, s in table.items()}
    for p, v in (inplane or {}).items():
        if v == 'absent': recs[p].pop('max_inplane_mm')
        else: recs[p]['max_inplane_mm'] = v
    json.dump(dict(designs=recs), open(os.path.join(d, 'cyc8m03_summary.json'), 'w'))


def prop_friction_check_of_a_tied_pass(src, root, kind):
    """A design that passes the tied screening (and is steady over 8 cycles): PASS only when the friction check passed; open classes follow
    the window termination."""
    put_run(root, 'physio_rot_split2', 'p066_gpu1', PRM, sus=0.10, wins=GOOD()); put_friction(root, {'p066': kind}); put_cycles(root, {'p066': 'steady'})
    c = run_collect_split(root, src)['p066']
    assert (c['class'] == 'PASS') == (kind == 'pass') and (c['verdict'] == 'pass') == (kind == 'pass'), f'friction check {kind}: {c["verdict"]} {c["class"]}'
    want = {None: '[觀測]/friction-not-run', 'open': '[觀測]/friction-window', 'open+error': '[多元]/friction-computability'}.get(kind)
    if want: assert (c['verdict'], c['class']) == ('open', want), f'friction check {kind}: class {c["class"]}, expected {want}'


def prop_signature(sig, tmp, base, other, extra_a, extra_b, dir_b):
    """Equal design-defining parameters <=> equal signature, whatever the set, the solver-class parameters or the mesh directory."""
    a = dict(base, **extra_a); b = dict(base, **other, **extra_b); b['cage_npz'] = dir_b + os.path.basename(b['cage_npz'])
    fa, fb = os.path.join(tmp, 'a.json'), os.path.join(tmp, 'b.json')
    json.dump(dict(params=a), open(fa, 'w')); json.dump(dict(params=b), open(fb, 'w'))
    same = all(a[k] == b[k] for k in DESIGN_KEYS) and os.path.basename(a['cage_npz']) == os.path.basename(b['cage_npz'])
    assert (sig(fa) == sig(fb)) == same, f'signatures {"equal" if sig(fa) == sig(fb) else "differ"}, design-defining parameters {"equal" if same else "differ"}'


# ---- buggy twins --------------------------------------------------------------------------------------------------------------------
BUG_MONOTONIC_ONLY = lambda: mutant("not ((v.get('window_check') or {}).get('monotonic', True) and (v.get('window_check') or {}).get('complete', True))",
                                    "not ((v.get('window_check') or {}).get('monotonic', True))")
BUG_NO_POOLING = lambda: mutant('dup = {q: sorted(g) for g in groups.values() if len(g) > 1 for q in g}', 'dup = {}')
FULL_SIG = ("return json.dumps([os.path.basename(p.get('cage_npz', '')), *(p.get(k) for k in ('E_hard', 'E_soft', 'theta', 'sig_hard', 'sig_soft', 'nu_soft', 'cage_mat'))], sort_keys=True)",
            'return json.dumps(p, sort_keys=True)')
BUG_FULL_PARAMETER_SIGNATURE = lambda: mutant(*FULL_SIG)
BUG_OPEN_STAYS_PASS = lambda: mutant("            elif fv['verdict'] == 'open':", '            elif False:')
BUG_CLASS_WITHOUT_TERMINATION = lambda: mutant("'[多元]/friction-computability' if fv.get('computability') else '[觀測]/friction-window'", "'[觀測]/friction-window'")


# ---- production code must satisfy the properties ------------------------------------------------------------------------------------
@pytest.mark.fe('FE-202')
@settings(max_examples=40)
@given(w=st.sampled_from(WIN), n_invalid=st.sampled_from([0, 0, 1, 3]), monotonic=st.booleans(), complete=st.booleans(),
       peak=st.sampled_from([0.05, 0.2, PEAK, PEAK + 1e-6, 0.4]))
def test_unstable_window_rule(tmp_path, w, n_invalid, monotonic, complete, peak):
    with Box(tmp_path) as root: prop_unstable_window(SRC, root, w, n_invalid, monotonic, complete, peak)


SPLIT = ('physio_rot_split2', 'physio_rot_split3', 'physio_rot_split4')
SOLVER = [{}, dict(physio_dynamic=1e-6, nonsym='all'), dict(physio_rot_rad=dict(flexion=0.126, extension=0.161)), dict(test='physio_rot', contact_type='elastic', mu=0.35)]
evidence = st.fixed_dictionaries({w: st.fixed_dictionaries(dict(reached=st.sampled_from([True] * 11 + [False]), peak=st.sampled_from([0.1] * 5 + [0.2] * 4 + [0.24, 0.26, 0.4]))) for w in WIN})


@st.composite
def duplicate_group(draw):
    """One design under 2-3 ids. Every id with split results has them in a set of its own (no two runs of equal rank), some ids have
    no split run at all (only a case.json in a friction set), solver-class parameters and the mesh directory differ between ids."""
    ids = draw(st.sampled_from([('p082', 'p088'), ('p092', 'p117', 'p143'), ('p077', 'p139'), ('p059', 'p074')]))
    sets = draw(st.permutations(SPLIT)); members = {}
    for i, q in enumerate(ids):
        extra = dict(draw(st.sampled_from(SOLVER)), cage_npz=draw(st.sampled_from(['human_study/al/meshes/', 'meshes_v2/'])) + os.path.basename(PRM['cage_npz']))
        if i == 0 or draw(st.booleans()):
            members[q] = (sets[i], q + draw(st.sampled_from(['', '_gpu1', '_gpu4'])), extra, draw(st.sampled_from([0.05, 0.1, 0.14, 0.14, 0.16])), draw(evidence))
        else: members[q] = ('physio_fric3', q + '_gpu2', extra, None, None)
    friction = {q: draw(st.sampled_from([None, 'pass', 'pass', 'fail', 'grey', 'open', 'open+error'])) for q in ids}
    return members, friction


@pytest.mark.fe('FE-204')
@pytest.mark.fe('FE-221')
@settings(max_examples=60)
@given(g=duplicate_group())
def test_identical_designs_are_one_group_with_one_verdict(tmp_path, g):
    with Box(tmp_path) as root: prop_identical_designs(SRC, root, *g)


@pytest.mark.fe('FE-204')
# Fixed 2026-12-08 (PI pending item 26 = 甲): equal-preference candidates are ordered by the most conservative value, then the case path.
def test_identical_designs_in_one_run_set_get_one_verdict(tmp_path):
    members = {'p082': ('physio_rot_split2', 'p082_gpu1', {}, SUS - 0.001, GOOD()), 'p088': ('physio_rot_split2', 'p088_gpu2', {}, SUS + 0.001, GOOD())}
    with Box(tmp_path) as root: prop_identical_designs(SRC, root, members, {'p082': 'pass', 'p088': 'pass'})


@pytest.mark.fe('FE-212')
@pytest.mark.fe('FE-214')
@given(kind=st.sampled_from([None, 'pass', 'fail', 'grey', 'open', 'open+error']))
@settings(max_examples=12)
def test_tied_pass_needs_the_friction_check(tmp_path, kind):
    with Box(tmp_path) as root: prop_friction_check_of_a_tied_pass(SRC, root, kind)


values = dict(E_hard=st.sampled_from([250.0, 500.0, 900.0]), E_soft=st.sampled_from([1.5, 5.0, 12.0]), theta=st.sampled_from([0.2, 0.3]),
              sig_hard=st.sampled_from([30.0, 45.0]), sig_soft=st.sampled_from([3.0, 4.0]), nu_soft=st.sampled_from([0.45, 0.49]),
              cage_mat=st.sampled_from(['neo-Hookean', 'Ogden']), cage_npz=st.sampled_from(['m/cage_A_axial_mix_d0.800.npz', 'm/cage_B_radial_interleave_d1.200.npz']))


@pytest.mark.fe('FE-221')
@given(base=st.fixed_dictionaries(values), other=st.dictionaries(st.sampled_from(sorted(values)), st.none(), max_size=2).flatmap(
       lambda d: st.fixed_dictionaries({k: values[k] for k in d})), extra_a=st.sampled_from(SOLVER), extra_b=st.sampled_from(SOLVER), dir_b=st.sampled_from(['m/', 'other/dir/']))
def test_signature_is_the_design_defining_parameters(tmp_path, base, other, extra_a, extra_b, dir_b):
    prop_signature(K.signature, str(tmp_path), base, other, extra_a, extra_b, dir_b)


# ---- the properties must catch the original bugs ------------------------------------------------------------------------------------
@pytest.mark.fe('FE-202')
@pytest.mark.fe('FE-204')
@pytest.mark.fe('FE-212')
@pytest.mark.fe('FE-214')
@pytest.mark.fe('FE-221')
def test_properties_catch_the_original_bugs(tmp_path):
    def caught(prop, src, *witness):
        with Box(tmp_path) as root: assert_catches(prop, src, root, *witness)
    caught(prop_unstable_window, BUG_MONOTONIC_ONLY(), 'extension', 2, True, False, 0.4)       # p027: the dropped states were the end of the ramp
    low = GOOD(); low['AR_left'] = dict(reached=False, peak=0.1)                                 # p082: AR_left below the target, p088 complete
    pair = {'p082': ('physio_rot_split2', 'p082_gpu1', {}, 0.10, low), 'p088': ('physio_rot_split3', 'p088_gpu2', dict(physio_rot_rad=dict(AR_left=0.1)), 0.10, GOOD())}
    caught(prop_identical_designs, BUG_NO_POOLING(), pair, {'p082': 'pass', 'p088': 'pass'})
    caught(prop_identical_designs, BUG_FULL_PARAMETER_SIGNATURE(), pair, {'p082': 'pass', 'p088': 'pass'})   # p088 differs in a solver-class parameter only
    lone = {'p077': ('physio_rot_split2', 'p077_gpu1', {}, 0.10, GOOD()), 'p139': ('physio_fric3', 'p139_gpu2', dict(nonsym='all'), None, None)}
    caught(prop_identical_designs, BUG_FULL_PARAMETER_SIGNATURE(), lone, {'p077': 'pass', 'p139': 'fail'})   # p139 fails the friction check: p077 must not pass
    caught(prop_friction_check_of_a_tied_pass, BUG_OPEN_STAYS_PASS(), 'open')
    caught(prop_friction_check_of_a_tied_pass, BUG_CLASS_WITHOUT_TERMINATION(), 'open+error')    # p066 / p146 / p086: stopped with ERROR, classed as observation gap
    full = extract_source(mutant(*FULL_SIG), ['signature'], filename=CS).signature
    assert_catches(prop_signature, full, str(tmp_path), dict(PRM), {}, {}, dict(nonsym='all'), 'm/')


# ---- the invariants on today's result files -----------------------------------------------------------------------------------------
def check_merged(comp, classes):
    """Problems in comp_by_design_merged.json / verdict_classes_merged.json (empty list = the invariants hold)."""
    bad = []; where = {}
    for cls, ids in classes.items():
        for p in ids: where.setdefault(p, []).append(cls)
    for p, c in comp.items():
        if where.get(p) != [c.get('class')]: bad.append(f'{p}: class {c.get("class")} in the design record, {where.get(p)} in the class lists')
        grp = sorted([p] + c.get('duplicates', []))
        for q in c.get('duplicates', []):
            o = comp.get(q)
            if o is None or sorted([q] + o.get('duplicates', [])) != grp: bad.append(f'{p}: duplicate {q} does not list the same group'); continue
            if (o.get('verdict'), o.get('class')) != (c.get('verdict'), c.get('class')): bad.append(f'{p} = {q}, but {c.get("class")} vs {o.get("class")}')       # FE-204
            g = lambda x, k: (x.get('gates') or {}).get(k, {}).get('verdict')
            if g(o, 'dislocation_friction') != g(c, 'dislocation_friction'): bad.append(f'{p} = {q}: friction check not pooled')                                # FE-221
        for w in c.get('unstable_windows', []):
            if c.get('verdict') == 'pass' or (c.get('windows') or {}).get(w, {}).get('reached'): bad.append(f'{p}: unstable window {w} counted as reached / pass')   # FE-202
        fr = (c.get('gates') or {}).get('dislocation_friction', {})
        if c.get('class') == 'PASS' and fr.get('verdict') != 'pass': bad.append(f'{p}: PASS with friction check {fr.get("verdict")}')                             # FE-212
        if c.get('class') == '[觀測]/friction-window' and 'stopped at' in (fr.get('open_reason') or ''): bad.append(f'{p}: a window that stopped with ERROR is classed as observation gap')   # FE-214
    return bad


@pytest.mark.data
@pytest.mark.fe('FE-202')
@pytest.mark.fe('FE-204')
@pytest.mark.fe('FE-212')
@pytest.mark.fe('FE-214')
@pytest.mark.fe('FE-221')
def test_merged_result_files_keep_the_class_invariants():
    f = [os.path.join(RES, 'split', n) for n in ('comp_by_design_merged.json', 'verdict_classes_merged.json')]
    if not all(os.path.exists(x) for x in f): pytest.skip('results/method/split/comp_by_design_merged.json or verdict_classes_merged.json is absent')
    comp = json.load(open(f[0])); bad = check_merged(comp, json.load(open(f[1]))['classes'])
    assert not bad, bad[:10]
    assert any(c.get('duplicates') for c in comp.values()), 'no duplicate group in the merged result: the pooling checks ran on nothing'


def test_merged_file_check_catches_the_original_bugs():
    gate = lambda v, **k: dict(dislocation_friction=dict(verdict=v, **k))
    rec = lambda cls, v, dup=(), **k: dict(dict(verdict='pass' if cls == 'PASS' else 'open', gates=gate(v), windows={}, **{'class': cls}), **(dict(duplicates=list(dup)) if dup else {}), **k)
    cl = lambda comp: {c: [p for p in comp if comp[p]['class'] == c] for c in {x['class'] for x in comp.values()}}
    good = {'p082': rec('PASS', 'pass', ['p088']), 'p088': rec('PASS', 'pass', ['p082'])}
    assert not check_merged(good, cl(good))
    split = {'p082': rec('[數值]/unstable-window', 'pass', ['p088']), 'p088': rec('PASS', 'pass', ['p082'])}                 # FE-204
    unpooled = {'p077': rec('PASS', 'pass', ['p139']), 'p139': rec('DESIGN/x', 'fail', ['p077'])}                              # FE-221
    missed = {'p077': rec('PASS', 'pass', ['p139']), 'p139': rec('PASS', 'pass')}                                              # FE-221: one-sided group
    absent = {'p072': rec('PASS', 'open')}                                                                                     # FE-212
    obs = {'p066': dict(rec('[觀測]/friction-window', 'open'), gates=gate('open', open_reason='flexion stopped at 1.3 deg (negative jacobians); window(s) flexion did not reach'))}   # FE-214
    unst = {'p027': dict(rec('PASS', 'pass'), unstable_windows=['extension'])}                                                 # FE-202
    for wrong in (split, unpooled, missed, absent, obs, unst): assert check_merged(wrong, cl(wrong)), wrong


# ---- window replacement with provenance (PI pending item 72, 2026-12-22 「72 照建議」 = option 甲) ------------------------------------------------
# A tied window slot of one design takes the stored read-out of a named independent window (results/method/split/window_replacements.json; today
# p131 extension -> the independent window of the coverage run TIEDCOV). The rule text lives in human_study/al_v2/gap_1208/cyc8g_stage2/
# apply_window_replacement_rule.py until it is applied to the live collect_split.py; from then on SRC carries it.
import runpy
from _harness import P
_WR = runpy.run_path(os.path.join(P, 'human_study', 'al_v2', 'gap_1208', 'cyc8g_stage2', 'apply_window_replacement_rule.py'))
assert _WR['MARK'] in SRC, 'the window-replacement rule (live since 2026-12-23) is missing from collect_split.py'
WR_SRC = SRC


def _wr_twin(old, new):
    assert WR_SRC.count(old) == 1, f'the window-replacement rule no longer contains {old!r}: rewrite this twin'
    return WR_SRC.replace(old, new)


WR_OFF = _wr_twin("for _p, _ws in (json.load(open(_fwr)) if os.path.exists(_fwr) else {}).items():", "for _p, _ws in {}.items():")        # twin: the file is not read
WR_STALE_OK = _wr_twin("        if not (fresh(_f4, 'e04') and fresh(_f5, 'e05')): sys.exit(", "        if False: sys.exit(")                 # twin: a stale read-out is taken
WR_DUP_OK = _wr_twin("    if _p in dup: sys.exit(", "    if False: sys.exit(")                                                               # twin: a pooled design is not refused
WR_ANY_CASE = _wr_twin("        if _wn not in WIN or pid(_case) != _p or not valid(_case): sys.exit(", "        if False: sys.exit(")           # twin: the window of another design is accepted
WR_CASE = 'tied_cov_split/p131_gpu6/w_extension'


def put_replacement(root, design, wn, reached, peak, case=WR_CASE, mtime=None):
    """window_replacements.json with one slot, and the two stored read-outs it names (layout of methods/e04 / e05 result files)."""
    ev = os.path.join(root, 'evo'); d = os.path.join(ev, 'results', 'method', 'slipout', 'tiedcov'); os.makedirs(d, exist_ok=True)
    chk = dict(n_rows=10, n_invalid=0, monotonic=True, complete=True); rel = lambda m: f'results/method/slipout/tiedcov/x__{wn}.{m}.json'
    json.dump(dict(case='x', windows={wn: dict(target_reached=reached, M_at_target=1500.0 if reached else 900.0, mu_squeeze=0.014, one_face_slip_bound_mm=0.1,
                                               cage_translation_tied_mm=[0.0, 0.0, 0.0], window_check=chk)}), open(os.path.join(ev, rel('e04')), 'w'))
    json.dump(dict(sustained=0.02, windows={wn: dict(peak=peak, reached=reached, window_check=chk)}), open(os.path.join(ev, rel('e05')), 'w'))
    if mtime is not None:
        for m in ('e04', 'e05'): os.utime(os.path.join(ev, rel(m)), (mtime, mtime))
    out = os.path.join(ev, 'results', 'method', 'split'); os.makedirs(out, exist_ok=True)
    json.dump({'_note': 'test', design: {wn: dict(case=case, e04=rel('e04'), e05=rel('e05'), decision='test')}}, open(os.path.join(out, 'window_replacements.json'), 'w'))


def prop_window_replacement(src, root, listed, reached, peak):
    """p131: the extension window of its own run is unstable, the other five are fine; friction passed, 8 cycles steady. Without a listed slot the
    design stays [數值]/unstable-window. With the slot the class follows the replacement read-out alone: at the target and within the peak limit ->
    PASS; over the peak limit -> compression fail (a lower bound when the target was not reached); below the target -> open, but not 'unstable'.
    The record names the source and the decision."""
    wins = GOOD(); wins['extension'] = dict(reached=False, peak=0.4, n_invalid=2, monotonic=False, complete=False)
    put_run(root, 'physio_rot_split2', 'p131_gpu3', PRM, sus=0.02, wins=wins); put_friction(root, {'p131': 'pass'}); put_cycles(root, {'p131': 'steady'})
    if listed: put_replacement(root, 'p131', 'extension', reached, peak)
    c = run_collect_split(root, src)['p131']; got = (c['verdict'], c['class'])
    if not listed:
        assert got == ('open', '[數值]/unstable-window') and 'window_replacements' not in c, f'no listed slot: {got}'; return
    assert c['windows']['extension']['source'] == WR_CASE and c.get('window_replacements', {}).get('extension', {}).get('source') == WR_CASE, f'the record does not name the replacement: {c["windows"]["extension"].get("source")}, {c.get("window_replacements")}'
    assert not c.get('unstable_windows'), f'the replaced slot is still listed unstable: {c.get("unstable_windows")}'
    if peak > K.PEAK: want = ('fail', 'DESIGN/compression-peak' + ('' if reached else '-lowerbound'))
    elif reached: want = ('pass', 'PASS')
    else: want = None
    if want: assert got == want, f'replacement reached={reached} peak={peak}: {got}, rule gives {want}'
    else: assert got[0] == 'open' and got[1] != '[數值]/unstable-window', f'replacement below the target: {got}'


@given(listed=st.booleans(), reached=st.booleans(), peak=st.one_of(st.floats(0.0, 0.6, allow_nan=False), st.sampled_from([0.0613, 0.25, 0.2500001])))
@settings(max_examples=30)
def test_listed_slot_takes_the_named_independent_window(tmp_path, listed, reached, peak):
    with Box(tmp_path) as root: prop_window_replacement(WR_SRC, root, listed, reached, peak)


def prop_window_replacement_refusals(src, root, kind):
    """The program stops and writes nothing when the listed read-out is older than its read program ('stale'), when the design shares its evidence
    with another id ('dup'), or when the named window belongs to another design ('other')."""
    wins = GOOD(); wins['extension'] = dict(reached=False, peak=0.4, n_invalid=2, monotonic=False, complete=False)
    put_run(root, 'physio_rot_split2', 'p131_gpu3', PRM, sus=0.02, wins=wins)
    if kind == 'dup': put_run(root, 'physio_rot_split2', 'p132_gpu3', PRM, sus=0.02, wins=GOOD())
    put_read_programs(root, mtime=1000.0)
    put_replacement(root, 'p131', 'extension', True, 0.06, case='tied_cov_split/p140_gpu6/w_extension' if kind == 'other' else WR_CASE, mtime=500.0 if kind == 'stale' else None)
    try: run_collect_split(root, src); stopped = False
    except SystemExit: stopped = True
    assert stopped, f'{kind}: the program went on with a replacement it must refuse'
    assert not os.path.exists(os.path.join(root, 'evo', 'results', 'method', 'split', 'comp_by_design_merged.json')), 'a merged file was written before the stop'


@pytest.mark.parametrize('kind', ['stale', 'dup', 'other'])
def test_window_replacement_is_refused_when_its_evidence_is_not_sound(tmp_path, kind):
    with Box(tmp_path) as root: prop_window_replacement_refusals(WR_SRC, root, kind)


def test_window_replacement_properties_catch_their_twins(tmp_path):
    with Box(tmp_path) as root: assert_catches(prop_window_replacement, WR_OFF, root, True, True, 0.0613)
    for src, kind in ((WR_STALE_OK, 'stale'), (WR_DUP_OK, 'dup'), (WR_ANY_CASE, 'other')):
        with Box(tmp_path) as root: assert_catches(prop_window_replacement_refusals, src, root, kind)
