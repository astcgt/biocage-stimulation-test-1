"""Merge of the per-run results into design verdicts (biocage-evo/ops/collect_split.py) and the convergence comparison
(biocage-evo/ops/numconv_compare.py).

Fixed errors behind these properties:
  FE-163  run discovery looked only at p*_gpu* directories: 18 CPU-run cases were never evaluated;
  FE-164  verdicts were merged by hand: no source per value, runs of superseded sets not excluded;
  FE-165  the merge crashed when a design had no insertion state (sustained = None);
  FE-166  identical designs under two ids got different verdicts (p082 open, p088 PASS);
  FE-169  result files keep the case path under the old repository folder names;
  FE-178  a window that collapsed (states dropped, moment not monotonic or ramp not ended) counted as a compression lower bound;
  FE-177  a relative tolerance was applied to friction coefficients near zero;
  FE-795  pooled results of one design in the same run set were ordered by moment, not by the most conservative mu_squeeze (2026-12-08).
Both scripts do their work at module level (they scan the run tree and write result files when imported), so they are never
imported here. `run_block` executes the production statements of the merge with the three root paths E, R, OUT pointing into a
generated directory tree; the statements themselves are the production source. A buggy twin is the same source with ONE
assignment replaced by the original mistake (`patched`).
"""
import ast, json, os, tempfile
import pytest
from hypothesis import assume, given, settings, strategies as st
from _harness import E, RES, extract, extract_source, assert_catches

CS = os.path.join(E, 'ops', 'collect_split.py'); NC = os.path.join(E, 'ops', 'numconv_compare.py')
CS_SRC = open(CS, encoding='utf-8').read(); NC_SRC = open(NC, encoding='utf-8').read()
WIN = ('flexion', 'extension', 'LB_right', 'LB_left', 'AR_left', 'AR_right')
SETS_OK = ('physio_rot_split2', 'physio_rot_split3', 'physio_rot_split4')          # valid run sets, least preferred first
RANK = {s: i for i, s in enumerate(reversed(SETS_OK))}                              # split4 is preferred
SETS_BAD = ('physio_rot_split', 'physio_rot_invalid_curve', 'cases_invalid')        # superseded sets: never a source
SUS, PEAK = 0.15, 0.25                                                              # compression rule (decision 2026-10-31)
NORM = extract(CS, ['norm_case', 'OLD_R', 'R']); OLD_ROOTS = NORM.OLD_R; SIGNATURE = extract(CS, ['signature']).signature
WORDS = ('invalid', 'physio_test', 'facet_test', 'lb_test', 'physio_rot_facet', 'degr')   # must not occur in the temporary root


class NoProcess:
    """Stands in for the subprocess module: the code under test must not start a process."""
    def __getattr__(self, name): raise AssertionError(f'subprocess.{name} was used by the code under test')


def patched(src, name, expr):
    """Source text in which the single assignment `name = ...` gets the value `expr` (rebuilds an original mistake)."""
    tree = ast.parse(src); hits = 0
    for n in ast.walk(tree):
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id == name:
            n.value = ast.parse(expr, mode='eval').body; hits += 1
    assert hits == 1, f'{name}: expected one assignment in the production source, found {hits} (update the twin)'
    return ast.unparse(ast.fix_missing_locations(tree))


_CODE = {}                                               # compiled statement blocks, per source text


def run_block(src, filename, head, inject, first, last, allow_calls=()):
    """Execute the definitions `head`, then the top-level statements from index first(body) up to (not including) last(body)."""
    m = extract_source(src, head, inject=inject, filename=filename, allow_calls=allow_calls); ns = m._ns
    ns.update(inject); ns['subprocess'] = NoProcess()
    if (filename, src) not in _CODE:
        body = ast.parse(src, filename).body
        _CODE[filename, src] = [compile(ast.Module(body=[n], type_ignores=[]), filename, 'exec') for n in body[first(body):last(body)]]
    for code in _CODE[filename, src]: exec(code, ns)
    return ns


READ_FILES = ('methods/e04_dislocation.py', 'methods/e05_compression.py', 'methods/e03_mu_req.py', 'common/xplt.py')   # every program a tied read-out depends on


def is_dump(n): return isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and ast.unparse(n.value.func) == 'json.dump'


def aggregate(root, src=CS_SRC):
    """The merge of collect_split.py (everything after the evaluation batch, before the result dumps) on the tree under root."""
    assert not any(k in root for k in WORDS), f'temporary root {root} contains a word of the invalid-set list'
    e = os.path.join(root, 'evo'); inj = dict(E=e, R=os.path.join(root, 'al_v2') + '/', OUT=os.path.join(e, 'results/method/split'))
    os.makedirs(inj['OUT'], exist_ok=True)
    for b in READ_FILES:                                      # read programs of the sandbox, dated 1970: every generated read-out is fresh (item 34 (c), 2026-12-13)
        q = os.path.join(e, b); os.makedirs(os.path.dirname(q), exist_ok=True)
        if not os.path.exists(q): open(q, 'w').close(); os.utime(q, (0, 0))
    return run_block(src, CS, ['norm_case', 'OLD_R', 'WIN', 'SUS', 'PEAK', 'SETS', 'ended', 'wds', 'PROG', 'fresh'], inj, allow_calls=('ended', 'wds'),
                     first=lambda b: next(i for i, n in enumerate(b) if isinstance(n, ast.With)) + 1,
                     last=lambda b: next(i for i, n in enumerate(b) if is_dump(n)))


def twin(name, expr): return lambda root: aggregate(root, patched(CS_SRC, name, expr))


# ---- generated result trees --------------------------------------------------------------------------------------------------------
def run_dir(pid, c): return pid + (f'_gpu{c["gpu"]}' if c.get('gpu') else '')
def source(c): return f'{c["set"]}/{run_dir(c["pid"], c)}/w_{c["w"]}'
def marker(c): return (int(c['pid'][1:]) * 1000 + WIN.index(c['w']) * 10 + SETS_OK.index(c['set']) + 1) / 1e5      # unique mu per candidate


def candidates(d):
    """All (window, run set) results of one design id as flat records."""
    return [dict(c, pid=d['pid'], w=w, set=s, sus=d['sus'].get(s)) for w, by_set in d['win'].items() for s, c in by_set.items()]


def write_candidate(root, c, case_set=None):
    """One window result as the evaluation writes it: <tag>.e04.json (case path inside) and <tag>.e05.json (case path from the name)."""
    out = os.path.join(root, 'evo/results/method/split'); os.makedirs(out, exist_ok=True)
    s = case_set or c['set']; dd = run_dir(c['pid'], c); tag = ('' if s == 'physio_rot_split2' else s + '__') + dd + '__' + c['w']
    base = OLD_ROOTS[c['old']] if c.get('old') is not None else os.path.join(root, 'al_v2') + '/'
    chk = dict(n_rows=14, n_invalid=c['n_invalid'], monotonic=c['monotonic'], complete=c['complete'])
    e04 = dict(target_reached=c['reached'], M_at_target=1500.0 if c['reached'] else 900.0, mu_squeeze=marker(c) if not case_set else 0.5,
               one_face_slip_bound_mm=0.1, N_total=200.0, window_check=chk)
    json.dump(dict(case=f'{base}{s}/{dd}/w_{c["w"]}', windows={c['w']: e04}), open(os.path.join(out, tag + '.e04.json'), 'w'))
    json.dump(dict(sustained=c['sus'], windows={c['w']: dict(peak=c['peak'], reached=c['reached'], window_check=chk)}),
              open(os.path.join(out, tag + '.e05.json'), 'w'))


def write_tree(root, designs, decoys=(), same_design=()):
    """designs: [dict(pid, sus={set: value}, win={window: {set: candidate}})]; decoys: [(pid, window, superseded set)] with values
    that would win; same_design: ids that share their design-defining parameters (case.json)."""
    root = tempfile.mkdtemp(dir=root)
    for d in designs:
        for c in candidates(d): write_candidate(root, c)
    for pid, w, bad in decoys:
        write_candidate(root, dict(pid=pid, w=w, set='physio_rot_split2', sus=0.01, reached=True, peak=0.01, n_invalid=0, monotonic=True, complete=True), case_set=bad)
    for k, d in enumerate(designs):
        cd = os.path.join(root, 'al_v2', SETS_OK[0], d['pid']); os.makedirs(cd, exist_ok=True)
        tag = 0 if d['pid'] in same_design else k + 1
        prm = dict(cage_npz=f'meshes/cage_A_linear_fdm_d0.{50 + tag}.npz', E_hard=1500.0, E_soft=20.0 + tag, theta=30, sig_hard=40.0, sig_soft=5.0,
                   nu_soft=0.45, cage_mat='uncoupled', physio_rot_rad=0.03 + 0.001 * k, solver='gpu' if k % 2 else 'cpu')
        json.dump(dict(params=prm), open(os.path.join(cd, 'case.json'), 'w'))
    return root


def oracle(members):
    """Tied-screening verdict of one design from the results of all its ids. Rule (decisions 2026-10-31, 11-02, 11-03): per window a
    result that reached the target beats one that did not, then the preferred run set; the insertion state comes from the preferred
    set that has one; sustained > 15 % or a peak > 25 % fails; a window with dropped states that is not monotonic or did not end in
    a valid state, and did not reach the target, is unstable: its peak is no lower bound."""
    cs = [c for d in members for c in candidates(d)]
    if not cs: return None
    key = lambda c: (c['reached'], -RANK[c['set']])
    e4 = {w: max((c for c in cs if c['w'] == w), key=key) for w in {c['w'] for c in cs}}
    e5 = {w: max((c for c in cs if c['w'] == w and c['peak'] is not None), key=key) for w in {c['w'] for c in cs if c['peak'] is not None}}
    with_sus = [c for c in cs if c['sus'] is not None]; sus = min(with_sus, key=lambda c: RANK[c['set']])['sus'] if with_sus else None
    unstable = sorted(w for w, c in e5.items() if c['n_invalid'] > 0 and not (c['monotonic'] and c['complete']) and not c['reached'])
    fail = (sus is not None and sus > SUS) or any(c['peak'] > PEAK for w, c in e5.items() if w not in unstable)
    verdict = 'fail' if fail else ('pass' if sus is not None and all(w in e5 and e5[w]['reached'] for w in WIN) else 'open')
    return dict(verdict=verdict, sus=sus, unstable=unstable, e4=e4, e5=e5)


# ---- the properties, written once -------------------------------------------------------------------------------------------------
def prop_tied_screening(agg, root, groups):
    """groups: {design id: [the design records judged together]}. The merge never raises; every design gets the verdict of the
    rule; a missing insertion state is never a pass; an unstable window is no lower bound; every value names its source run, which
    is the run the rule selects and never a run of a superseded set; a second merge of the same files gives the same tables."""
    try: ns = agg(root); again = agg(root)
    except AssertionError: raise
    except Exception as ex: raise AssertionError(f'the merge raised {ex!r}')
    comp, best = ns['comp'], ns['best']
    assert json.dumps([comp, best, ns['lists'], ns['classes']], sort_keys=True) == json.dumps([again[k] for k in ('comp', 'best', 'lists', 'classes')], sort_keys=True), \
        'two merges of the same files differ'
    for pid, members in groups.items():
        want = oracle(members)
        if want is None:
            assert pid not in best and pid not in comp, f'{pid}: a design without a valid result got a record'; continue
        c = comp[pid]; tied = c['gates']['tied_screening']
        assert tied['verdict'] == want['verdict'], f'{pid}: verdict {tied["verdict"]} ({tied["cls"]}), rule gives {want["verdict"]}'
        assert c.get('sustained') == want['sus'], f'{pid}: sustained {c.get("sustained")} is not the value of the preferred set ({want["sus"]})'
        if want['sus'] is None:
            assert tied['verdict'] != 'pass' and pid not in ns['lists']['both'], f'{pid}: a missing insertion state counts as a pass'
            if want['verdict'] == 'open': assert tied['cls'] == '[觀測]/integrity', f'{pid}: not classed as not evaluated ({tied["cls"]})'
        assert sorted(c.get('unstable_windows', [])) == want['unstable'], f'{pid}: unstable windows {c.get("unstable_windows")} != {want["unstable"]}'
        if want['unstable'] and want['verdict'] == 'open' and want['sus'] is not None:
            assert tied['cls'] == '[數值]/unstable-window', f'{pid}: an unstable window is classed {tied["cls"]}'
        for w, cand in want['e4'].items():
            b = best[pid][w]
            assert b['source'] == source(cand) and b['mu_squeeze'] == marker(cand), f'{pid} {w}: value from {b["source"]}, rule selects {source(cand)}'
        for w, cand in want['e5'].items():
            assert c['windows'][w]['source'] == source(cand), f'{pid} {w}: compression from {c["windows"][w]["source"]}, rule selects {source(cand)}'
        srcs = [b['source'] for b in best[pid].values()] + [v['source'] for v in c['windows'].values()] + ([c['source']] if c.get('sustained') is not None else [])
        assert all(s.split('/')[0] in SETS_OK for s in srcs), f'{pid}: a value comes from outside the valid run sets: {srcs}'


def prop_same_design_same_verdict(agg, root, ids):
    """Ids with the same design-defining parameters are one design: same verdict and class, and each record names the others."""
    comp = agg(root)['comp']; tied = {p: comp[p]['gates']['tied_screening'] for p in ids}
    assert len({json.dumps(t, sort_keys=True) for t in tied.values()}) == 1, f'identical designs judged differently: {tied}'
    for p in ids: assert sorted(comp[p].get('duplicates', [])) == sorted(q for q in ids if q != p), f'{p}: duplicates {comp[p].get("duplicates")}'


def prop_every_ended_window_found(agg, root, dirs):
    """dirs: [(run set, run dir, window, log state, has xplt)]. Every window dir with a terminated log and an xplt is found."""
    ns = agg(root); found = sorted(os.path.relpath(w, ns['R']) for w in ns['wds'])
    want = sorted(f'{s}/{dd}/w_{w}' for s, dd, w, log, xp in dirs if log in ('normal', 'error') and xp)
    assert found == want, f'window dirs found {found} != ended window dirs {want}'


def prop_old_folder_names(norm, current, tail):
    for old in OLD_ROOTS: assert norm(old + tail) == current + tail, f'old folder name not mapped to the current one: {norm(old + tail)}'
    assert norm(current + tail) == current + tail and norm(norm(OLD_ROOTS[0] + tail)) == current + tail


def prop_signature_is_the_design(sig, root, prm, other, changed):
    """Two case files give the same signature if and only if their design-defining parameters are equal."""
    a, b = (os.path.join(root, n) for n in ('a.json', 'b.json'))
    json.dump(dict(params=dict(prm, physio_rot_rad=0.03, solver='cpu')), open(a, 'w'))
    json.dump(dict(params=dict(prm, physio_rot_rad=0.033, solver='gpu', **({changed: other} if changed else {}))), open(b, 'w'))
    same = changed is None or other == prm[changed]
    assert (sig(a) == sig(b)) == same, f'signature equality {sig(a) == sig(b)} although design parameters are {"equal" if same else "different"}'


# ---- strategies ---------------------------------------------------------------------------------------------------------------------
flag = st.booleans()
cand = st.fixed_dictionaries(dict(reached=flag, peak=st.sampled_from([None, 0.05, PEAK, PEAK + 1e-7, 0.4]), n_invalid=st.sampled_from([0, 0, 2]),
                                  monotonic=flag, complete=flag, old=st.sampled_from([None, None, 0, 1]), gpu=st.sampled_from([None, None, 1, 3])))
CLEAN = dict(reached=True, peak=0.05, n_invalid=0, monotonic=True, complete=True, old=None, gpu=None)


@st.composite
def design(draw, pid, sets=SETS_OK):
    """Half of the designs start as a clean pass in one run set; then some (window, run set) results are replaced by arbitrary ones."""
    s0 = draw(st.sampled_from(sets)); win = {w: {s0: dict(CLEAN)} for w in WIN} if draw(flag) else {}
    for w, by_set in draw(st.dictionaries(st.sampled_from(WIN), st.dictionaries(st.sampled_from(sets), cand, min_size=1), max_size=4)).items():
        win.setdefault(w, {}).update(by_set)
    sus = draw(st.dictionaries(st.sampled_from(sets), st.sampled_from([None, 0.05, SUS, SUS + 1e-7, 0.3]), max_size=len(sets)))
    return dict(pid=pid, sus=dict({s0: 0.05}, **sus), win=win)


# ---- production code must satisfy the properties -----------------------------------------------------------------------------------
@pytest.mark.fe('FE-164')
@pytest.mark.fe('FE-165')
@pytest.mark.fe('FE-178')
@pytest.mark.fe('FE-163')
@pytest.mark.fe('FE-169')
@settings(max_examples=100)
@given(data=st.data(), n=st.integers(1, 3))
def test_merged_verdicts_follow_the_rule_and_name_their_sources(tmp_path, data, n):
    """Limits exactly on and just above 15 % / 25 %, missing insertion states and peaks, missing windows, dropped states, runs in
    CPU and _gpuN directories, case paths under old folder names, and results of superseded sets that would win if they counted."""
    designs = [data.draw(design(f'p{k + 1:03d}')) for k in range(n)]
    decoys = data.draw(st.lists(st.tuples(st.sampled_from([d['pid'] for d in designs]), st.sampled_from(WIN), st.sampled_from(SETS_BAD)), max_size=3, unique=True))
    prop_tied_screening(aggregate, write_tree(tmp_path, designs, decoys), {d['pid']: [d] for d in designs})


@pytest.mark.fe('FE-166')
@settings(max_examples=40)
@given(data=st.data())
def test_same_design_under_two_ids_gets_one_verdict(tmp_path, data):
    """The two ids ran in different run sets (first and later pass), so the pooled evidence has one preferred result per window."""
    a = data.draw(design('p082', sets=SETS_OK[:1])); b = data.draw(design('p088', sets=SETS_OK[1:])); c = data.draw(design('p090'))
    assume(a['win'] or b['win'])                                                     # a design without any result has no record
    root = write_tree(tmp_path, [a, b, c], same_design=('p082', 'p088'))
    prop_same_design_same_verdict(aggregate, root, ['p082', 'p088'])
    prop_tied_screening(aggregate, root, {'p082': [a, b], 'p088': [a, b], 'p090': [c]})


@pytest.mark.fe('FE-166')
# Fixed 2026-12-08 (PI pending item 26 = 甲): equal-preference candidates are ordered by the most conservative value, then the case path.
def test_same_design_same_run_set_gets_one_verdict(tmp_path):
    a = dict(pid='p082', sus={SETS_OK[0]: 0.05}, win={w: {SETS_OK[0]: dict(CLEAN, peak=0.249)} for w in WIN})
    b = dict(pid='p088', sus={SETS_OK[0]: 0.05}, win={w: {SETS_OK[0]: dict(CLEAN, peak=0.251)} for w in WIN})
    prop_same_design_same_verdict(aggregate, write_tree(tmp_path, [a, b], same_design=('p082', 'p088')), ['p082', 'p088'])


@pytest.mark.fe('FE-166')
@given(prm=st.fixed_dictionaries(dict(cage_npz=st.sampled_from(['meshes/cage_A_linear_fdm_d0.50.npz', 'old/cage_B_radial_mix_d0.80.npz']), E_hard=st.sampled_from([900.0, 1500.0]),
                                      E_soft=st.sampled_from([10.0, 40.0]), theta=st.sampled_from([0, 30]), sig_hard=st.just(40.0), sig_soft=st.just(5.0),
                                      nu_soft=st.sampled_from([0.3, 0.45]), cage_mat=st.sampled_from(['uncoupled', 'coupled']))),
       changed=st.sampled_from([None, 'E_hard', 'E_soft', 'theta', 'nu_soft', 'cage_mat']), other=st.sampled_from([900.0, 10.0, 0, 0.3, 'coupled', 77]))
def test_design_signature_ignores_run_settings_only(tmp_path, prm, changed, other):
    prop_signature_is_the_design(SIGNATURE, str(tmp_path), prm, other, changed)


def duplicate_conflicts(comp):
    """Pairs of merged records that are marked as the same design but carry different verdicts, or are marked on one side only."""
    bad = []
    for p, c in comp.items():
        for q in c.get('duplicates', []):
            if q not in comp or p not in comp[q].get('duplicates', []): bad.append((p, q, 'not mutual'))
            elif c['verdict'] != comp[q]['verdict'] or c['gates']['tied_screening']['verdict'] != comp[q]['gates']['tied_screening']['verdict']:
                bad.append((p, q, c['verdict'], comp[q]['verdict']))
    return bad


@pytest.mark.data
@pytest.mark.fe('FE-166')
def test_merged_table_gives_identical_designs_one_verdict():
    f = os.path.join(RES, 'split', 'comp_by_design_merged.json')
    if not os.path.exists(f): pytest.skip('no merged table biocage-evo/results/method/split/comp_by_design_merged.json')
    comp = json.load(open(f)); bad = duplicate_conflicts(comp)
    assert any(c.get('duplicates') for c in comp.values()), 'the merged table marks no duplicate design at all (the AL set has 12 groups)'
    assert not bad, f'identical designs with different verdicts in the merged table: {bad[:6]}'
    g = lambda v: dict(tied_screening=dict(verdict=v))
    assert duplicate_conflicts(dict(p082=dict(verdict='open', duplicates=['p088'], gates=g('open')), p088=dict(verdict='pass', duplicates=['p082'], gates=g('pass'))))


@pytest.mark.fe('FE-163')
@settings(max_examples=60)
@given(dirs=st.lists(st.tuples(st.sampled_from(SETS_OK), st.sampled_from(['p011', 'p011_gpu0', 'p062', 'p062_gpu3', 'p140_gpu12']), st.sampled_from(WIN),
                               st.sampled_from(['normal', 'error', 'running', 'none']), flag), max_size=8, unique_by=lambda t: t[:3]))
def test_ended_window_dirs_found_with_or_without_gpu_suffix(tmp_path, dirs):
    root = tempfile.mkdtemp(dir=tmp_path)
    for s, dd, w, log, xp in dirs:
        wd = os.path.join(root, 'al_v2', s, dd, 'w_' + w); os.makedirs(wd)
        if log != 'none':
            open(os.path.join(wd, 'case.log'), 'w').write('time step 12\n' + {'normal': ' N O R M A L   T E R M I N A T I O N\n', 'error': ' E R R O R   T E R M I N A T I O N\n', 'running': ''}[log])
        if xp: open(os.path.join(wd, 'case.xplt'), 'w').write('x')
    prop_every_ended_window_found(aggregate, root, dirs)


@pytest.mark.fe('FE-169')
@given(tail=st.text(alphabet='abcpw_/0123456789', max_size=40))
def test_old_folder_names_map_to_the_current_folder(tail):
    prop_old_folder_names(NORM.norm_case, NORM.R, tail)


@pytest.mark.data
@pytest.mark.fe('FE-169')
def test_run_tree_path_in_the_merge_scripts_exists():
    r1, r2 = NORM.R, extract(NC, ['R']).R
    assert r1 == r2 and os.path.isdir(r1), f'hard-coded run tree path does not exist or differs between the scripts: {r1} / {r2}'
    assert not any(os.path.exists(o) for o in OLD_ROOTS), 'an old repository folder name exists again'


# ---- convergence comparison: absolute floor of the relative mu tolerance (FE-177) -------------------------------------------------
NC_SET = 'numconv_pen05'                                 # one comparison set with a relative tolerance
MU_ABS, NC_TOL = (lambda m: (m.MU_ABS, m.SETS[NC_SET][1]))(extract(NC, ['MU_ABS', 'SETS']))     # both limits are read from the code under test


def compare(root, src=NC_SRC):
    """The comparison of numconv_compare.py (from the baseline load to the result dump) on the tree under root -> its `rows`."""
    e = os.path.join(root, 'evo'); inj = dict(E=e, R=os.path.join(root, 'al_v2') + '/', OUT=os.path.join(e, 'results/method/numconv'), design='p062')
    is_base = lambda n: isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id == 'base'
    ns = run_block(src, NC, ['MU_ABS', 'WIN', 'SETS', 'ended', 'evaluate'], inj, allow_calls=('ended',),
                   first=lambda b: next(i for i, n in enumerate(b) if is_base(n)), last=lambda b: next(i for i, n in enumerate(b) if is_dump(n)))
    return ns['rows']


def write_comparison(root, pairs):
    """pairs: {window: (baseline mu, comparison-run mu)}; slip bound and sustained compression are equal in both runs."""
    root = tempfile.mkdtemp(dir=root); e = os.path.join(root, 'evo/results/method'); rd = os.path.join(root, 'al_v2', NC_SET, 'p062')
    os.makedirs(os.path.join(e, 'split')); os.makedirs(os.path.join(e, 'numconv'))
    for w, (mu_b, mu_r) in pairs.items():
        os.makedirs(os.path.join(rd, 'w_' + w))
        for d in (rd, os.path.join(rd, 'w_' + w)): open(os.path.join(d, 'case.log'), 'w').write(' N O R M A L   T E R M I N A T I O N\n')
        for f, mu in ((os.path.join(e, 'split', f'p062__{w}'), mu_b), (os.path.join(e, 'numconv', f'{NC_SET}__p062__{w}'), mu_r)):
            json.dump(dict(windows={w: dict(target_reached=True, mu_squeeze=mu, one_face_slip_bound_mm=0.2, N_total=200.0)}), open(f + '.e04.json', 'w'))
            json.dump(dict(sustained=0.1, windows={w: dict(peak=0.1)}), open(f + '.e05.json', 'w'))
    return root


def prop_mu_tolerance_has_an_absolute_floor(cmp, root, pairs):
    """A change of mu is inside the tolerance when it is small in absolute terms (<= MU_ABS) or small in relative terms (<= 5 %)."""
    rec = next(r for r in cmp(root) if r['set'] == NC_SET)
    for w, (mu_b, mu_r) in pairs.items():
        want = abs(mu_r - mu_b) <= MU_ABS or abs(mu_r / mu_b - 1) <= NC_TOL
        assert rec['windows'][w]['within_tol'] == want, f'{w}: mu {mu_b} -> {mu_r} judged {"inside" if rec["windows"][w]["within_tol"] else "outside"} the tolerance'
    assert rec['verdict'] == ('pass' if all(abs(r - b) <= MU_ABS or abs(r / b - 1) <= NC_TOL for b, r in pairs.values()) else 'fail')


mu_pair = st.one_of(                                     # (baseline mu, comparison mu), in units of the limits of the code under test
    st.tuples(st.floats(0.4, 4.0), st.floats(-0.98, 0.98)).map(lambda t: (t[0] * MU_ABS, max(0.02, t[0] + t[1]) * MU_ABS)),          # tiny mu, small absolute change
    st.tuples(st.floats(4.0, 60.0), st.floats(1.02, 20.0), st.sampled_from([1, -1])).map(lambda t: (t[0] * MU_ABS, (abs(t[0] + t[2] * t[1]) + 0.02) * MU_ABS)),
    st.tuples(st.floats(0.4, 60.0), st.floats(-0.98, 0.98)).map(lambda t: (t[0] * MU_ABS, t[0] * MU_ABS * (1 + t[1] * NC_TOL))))    # small relative change


@pytest.mark.fe('FE-177')
@settings(max_examples=60)
@given(mus=st.lists(mu_pair, min_size=6, max_size=6))
def test_small_absolute_mu_change_is_inside_the_tolerance(tmp_path, mus):
    pairs = dict(zip(WIN, mus)); prop_mu_tolerance_has_an_absolute_floor(compare, write_comparison(tmp_path, pairs), pairs)


# ---- most conservative pick among pooled results of the same preferred run set (FE-795) ---------------------------------------------
# Audit D-20261208-13 (2026-12-08): the first version of item 26 ordered equal-preference e04 candidates by |M_at_target|, not by the
# slip-out quantity mu_squeeze that mu_req_field.py reads. Old key, the buggy twin below:
E04_KEY_OLD = "key=lambda c: (bool(c[0]['target_reached']), -c[2], abs(c[0].get('M_at_target') or 0), c[1]))"
E04_KEY_NEW = ("key=lambda c: (bool(c[0]['target_reached']), -c[2], c[0].get('mu_squeeze') if c[0].get('mu_squeeze') is not None else float('-inf'),\n"
               "                                               abs(c[0].get('M_at_target') or 0), c[1]))")


def write_pooled_pair(tmp_path, vals):
    """p082 and p088: one design, both in the same (preferred) run set, every window reached. vals: {pid: (M_at_target, mu_squeeze)}."""
    a, b = (dict(pid=p, sus={SETS_OK[0]: 0.05}, win={w: {SETS_OK[0]: dict(CLEAN)} for w in WIN}) for p in ('p082', 'p088'))
    root = write_tree(tmp_path, [a, b], same_design=('p082', 'p088')); out = os.path.join(root, 'evo/results/method/split')
    for p, (m, mu) in vals.items():
        for w in WIN:
            f = os.path.join(out, f'{p}__{w}.e04.json'); j = json.load(open(f)); j['windows'][w].update(M_at_target=m, mu_squeeze=mu)
            json.dump(j, open(f, 'w'))
    return root


def prop_pooled_pick_is_most_conservative(agg, root, vals):
    """Every id of the pooled design carries, per window, the largest mu_squeeze of the pooled equal-preference results."""
    best = agg(root)['best']; want = max(mu for _, mu in vals.values())
    for p in vals:
        for w in WIN: assert best[p][w]['mu_squeeze'] == want, f'{p} {w}: mu_squeeze {best[p][w]["mu_squeeze"]}, most conservative is {want}'


@pytest.mark.fe('FE-795')
@settings(max_examples=25)
@given(m=st.tuples(st.floats(1000, 2000), st.floats(1000, 2000)), mu=st.tuples(st.floats(0.01, 0.5), st.floats(0.01, 0.5)))
def test_pooled_same_set_pick_is_most_conservative(tmp_path_factory, m, mu):
    vals = {'p082': (m[0], mu[0]), 'p088': (m[1], mu[1])}
    prop_pooled_pick_is_most_conservative(aggregate, write_pooled_pair(tmp_path_factory.mktemp('pool'), vals), vals)


@pytest.mark.fe('FE-795')
def test_most_conservative_pick_property_catches_the_moment_order(tmp_path):
    assert CS_SRC.count(E04_KEY_NEW) == 1, 'e04 key of collect_split.py changed: update E04_KEY_NEW / the twin'
    old = lambda root: aggregate(root, CS_SRC.replace(E04_KEY_NEW, E04_KEY_OLD))
    vals = {'p082': (1600.0, 0.10), 'p088': (1500.0, 0.20)}          # larger moment, smaller mu: the old order took the smaller mu
    assert_catches(prop_pooled_pick_is_most_conservative, old, write_pooled_pair(tmp_path, vals), vals)


# ---- the properties must catch the original bugs -----------------------------------------------------------------------------------
@pytest.mark.fe('FE-163')
@pytest.mark.fe('FE-164')
@pytest.mark.fe('FE-165')
@pytest.mark.fe('FE-166')
@pytest.mark.fe('FE-169')
@pytest.mark.fe('FE-177')
@pytest.mark.fe('FE-178')
def test_properties_catch_the_original_bugs(tmp_path):
    clean = lambda pid, s=SETS_OK[0], **kw: dict(pid=pid, sus={s: 0.05}, win={w: {s: dict(CLEAN, **kw)} for w in WIN})
    one = lambda d: ({d['pid']: [d]},)
    # FE-165: no insertion state -> the comparison `sus > SUS` raised
    d = dict(clean('p049'), sus={})
    assert_catches(prop_tied_screening, twin('fail', 'sus > SUS or any(x > PEAK for x in pk)'), write_tree(tmp_path, [d]), *one(d))
    # FE-178: p027 extension collapsed (states dropped, not monotonic, target not reached) with a peak above the limit
    d = clean('p027'); d['win']['extension'][SETS_OK[0]].update(reached=False, n_invalid=2, monotonic=False, peak=0.4)
    assert_catches(prop_tied_screening, twin('unstable', '[]'), write_tree(tmp_path, [d]), *one(d))
    # FE-178 (evening rule): dropped states at the end of the ramp, moment still monotonic
    d = clean('p082'); d['win']['AR_left'][SETS_OK[0]].update(reached=False, n_invalid=2, complete=False, peak=0.4)
    late = "[w for w, v in c['windows'].items() if (v.get('window_check') or {}).get('n_invalid', 0) > 0 and not (v.get('window_check') or {}).get('monotonic', True) and not v.get('reached')]"
    assert_catches(prop_tied_screening, twin('unstable', late), write_tree(tmp_path, [d]), *one(d))
    # FE-164: a run of the superseded split v1 set that reached the target beats the valid run that did not
    d = clean('p033', reached=False)
    assert_catches(prop_tied_screening, twin('INVALID', '()'), write_tree(tmp_path, [d], decoys=[('p033', 'flexion', 'physio_rot_split')]), *one(d))
    # FE-169: case path under the folder name used before 2026-11-01
    d = clean('p062', old=0)
    assert_catches(prop_tied_screening, twin('OLD_R', '()'), write_tree(tmp_path, [d]), *one(d))
    # FE-166: p082 open (one window below the target), p088 pass in the second pass; no pooling before 2026-11-03
    a, b = clean('p082'), clean('p088', SETS_OK[1]); a['win']['AR_left'][SETS_OK[0]]['reached'] = False
    assert_catches(prop_same_design_same_verdict, twin('dup', '{}'), write_tree(tmp_path, [a, b], same_design=('p082', 'p088')), ['p082', 'p088'])
    full = lambda f: json.dumps(json.load(open(f)).get('params', {}), sort_keys=True)          # before 2026-11-04: the whole parameter dict
    prm = dict(cage_npz='meshes/cage_A_linear_fdm_d0.50.npz', E_hard=1500.0, E_soft=20.0, theta=30, sig_hard=40.0, sig_soft=5.0, nu_soft=0.45, cage_mat='uncoupled')
    assert_catches(prop_signature_is_the_design, full, str(tmp_path), prm, None, None)
    # FE-163: only p*_gpu* directories were looked at
    root = tempfile.mkdtemp(dir=tmp_path); dirs = [(SETS_OK[0], 'p011', 'flexion', 'normal', True)]
    wd = os.path.join(root, 'al_v2', SETS_OK[0], 'p011', 'w_flexion'); os.makedirs(wd)
    open(os.path.join(wd, 'case.log'), 'w').write(' N O R M A L   T E R M I N A T I O N\n'); open(os.path.join(wd, 'case.xplt'), 'w').write('x')
    gpu_only = "[w for s in SETS for w in sorted(glob.glob(R + s + '/p*_gpu*/w_*')) if ended(w + '/case.log') and os.path.exists(w + '/case.xplt')]"
    assert_catches(prop_every_ended_window_found, twin('wds', gpu_only), root, dirs)
    assert_catches(prop_old_folder_names, lambda case: case, NORM.R, 'physio_rot_split2/p062/w_flexion')
    # FE-177: a near-zero mu (p062 extension 0.0134 -> 0.0145, +8 %) judged by the relative tolerance alone
    pairs = {w: (2 * MU_ABS, 2.9 * MU_ABS) for w in WIN}
    assert_catches(prop_mu_tolerance_has_an_absolute_floor, lambda root: compare(root, patched(NC_SRC, 'MU_ABS', '0.0')), write_comparison(tmp_path, pairs), pairs)


# ---- FE-796 (found 2026-12-08, fixed 2026-12-13: PI pending item 34): a stored tied read-out is never older than its read program ----
# Before the fix the caches were keyed by file existence: results/method/e05/*.json (272 files, 2026-10-31) and e04_rot/*.json (158 files) were never read
# again after the rule change of 2026-11-02 / 11-03 (374 of 610 tied window peaks; p039 extension stored 0.234 = pass, fresh 0.268 with the target not reached).
# Fix: all stale files read again (ops/reread_tied_cache.py); collect_split.py reads a stale split-window file again and stops on a stale whole-run file.
SHARED = ('methods/e03_mu_req.py', 'common/xplt.py')          # imported by both read programs: state filter, interpolation, result-file reader (audit D-20261213-19)
READ_PROGRAM = {'e05': ('methods/e05_compression.py',) + SHARED, 'e04_rot': ('methods/e04_dislocation.py',) + SHARED,
                'split/e04': ('methods/e04_dislocation.py',) + SHARED, 'split/e05': ('methods/e05_compression.py',) + SHARED}
NOT_A_READ_OUT = ('best_by_design.json', 'failed_runs_lastJ.json', 'by_design.json', 'verdict_lists.json')   # aggregates / the hand-kept failed-run record: not written by a read program


def prop_cache_is_not_older_than_the_rule(lister, rule_time):
    """Every cached read-out the verdict chain takes as it is was written after the last change of its read program."""
    files = lister(); old = [f for f, m in files if m < rule_time]
    assert not old, f'{len(old)} of {len(files)} cached tied read-outs are older than their read program (first: {os.path.basename(old[0])})'


@pytest.mark.data
@pytest.mark.fe('FE-796')
def test_tied_caches_are_not_older_than_their_read_program():
    import glob
    def one(sub, pat): return [(f, os.path.getmtime(f)) for f in sorted(glob.glob(os.path.join(RES, sub, pat))) if os.path.basename(f) not in NOT_A_READ_OUT]
    groups = {'e05': one('e05', '*__*.json'), 'e04_rot': one('e04_rot', '*.json'), 'split/e04': one('split', '*.e04.json'), 'split/e05': one('split', '*.e05.json')}
    for k, files in groups.items():
        assert len(files) > 100, f'{k}: the read-out cache was not found: the check would be empty'
        prop_cache_is_not_older_than_the_rule(lambda: files, max(os.path.getmtime(os.path.join(E, q)) for q in READ_PROGRAM[k]))
    prog = extract(CS, ['PROG']).PROG                         # the merge and this test must name the same read programs
    assert set(prog['e04']) == set(READ_PROGRAM['e04_rot']) and set(prog['e05']) == set(READ_PROGRAM['e05']), f'collect_split.py PROG {prog} differs from the list of this test'


def prop_merge_refuses_a_stale_read_out(aggr, root, kind):
    """A stored read-out older than its read program never reaches the merged verdict: the merge stops and writes nothing."""
    e = os.path.join(root, 'evo'); later = os.path.getmtime(os.path.join(e, 'results/method/split')) + 3600
    for b in READ_FILES:
        p = os.path.join(e, b); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').close(); os.utime(p, (later, later) if os.path.basename(b).startswith(kind) else (0, 0))
    try: aggr(root)
    except SystemExit as ex: assert 'STALE READ-OUT CACHE' in str(ex.code), f'the merge stopped for another reason: {ex.code}'
    else: raise AssertionError(f'the merge took read-outs older than the {kind} read program')


def no_freshness_rule(root):
    """The merge as it was before 2026-12-13: a stored read-out is taken whatever its date."""
    src = CS_SRC
    for m in ('e04', 'e05'):
        old = f"    if not fresh(f, '{m}'): stale.append(f); continue\n"; assert src.count(old) == 1, 'collect_split.py changed its freshness check: rewrite this buggy twin'; src = src.replace(old, '')
    return aggregate(root, src)


@pytest.mark.fe('FE-796')
@pytest.mark.parametrize('kind', ['e04', 'e05', 'e03', 'xplt'])
def test_merge_stops_on_a_read_out_older_than_its_read_program(tmp_path, kind):
    d = dict(pid='p062', sus={SETS_OK[0]: 0.05}, win={w: {SETS_OK[0]: dict(CLEAN)} for w in WIN})
    prop_merge_refuses_a_stale_read_out(aggregate, write_tree(tmp_path, [d]), kind)
    assert_catches(prop_merge_refuses_a_stale_read_out, no_freshness_rule, write_tree(tmp_path, [d]), kind)
    aggregate(write_tree(tmp_path, [d]))                                             # control: with read programs older than the read-outs the merge runs


def test_cache_age_property_catches_a_cache_read_before_the_rule():
    assert_catches(prop_cache_is_not_older_than_the_rule, lambda: [('new.json', 20.0), ('old.json', 5.0)], 10.0)
    prop_cache_is_not_older_than_the_rule(lambda: [('new.json', 20.0)], 10.0)
