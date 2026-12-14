"""Guards next to the verdict path: pilot keys (h37 pilot_set / R7, h24 check), route-E coverage (h37 R19), estimator separation
(h37 R21), restart-window validity (h47 run), the friction coefficient of the round-2 scorer, the surrogate targets, the FEBio 4
search-radius conversion (h05 convert) and the refined FSU mesh.

Fixed errors behind these properties:
  FE-349  a process key that the settings class does not carry (follower_in_release in a physio_fric5 params file) passed the
          launch gate: h24 compared only the keys of common + class (DECISIONS 2026-11-09 / 11-10, audit 不符 #6);
  FE-479  the pilot-key guards tested truthiness, so window_max_ups = 0 (full Newton) slipped through (audit M2, 2026-11-21);
  FE-490  the mu 0.3 verdict sources sit in classes NAMED pilot (pilot_mu03r / Gr, later rN / GrN); R19 did not check them;
  FE-511  R21 (estimator separation) did not cover the label-side programs;
  FE-302  a restart window whose stderr reports dropped stiffness entries was not recorded as invalid (h47 resources.json);
  FE-483  ops/propose_round.py kept MU_REAL 0.35 after mu 0.3 became official;
  FE-424  the first surrogate run used |posterior| as the flexion target; flexion is judged on the any-direction translation;
  FE-101  the FEBio 4 conversion kept the relative sliding-elastic search_radius (FEBio <= 3) as an absolute length;
  FE-102  the refined bone mesh mapped attachment nodes to isolated gmsh points that belong to no element.

How the production code is reached
  h24 / h37 are imported (__main__ guard) and their path constants redirected to generated trees with the helpers of
  test_a4_launch_guards.py (imported as a module, not edited). h47 run() is taken with extract() through the same helpers.
  h05 executes at import: convert() is taken with extract(). surrogate_fit main() holds the target read inline: the one statement is
  located in the source (syntax tree) and executed on generated windows.
"""
import ast, json, os, re, xml.etree.ElementTree as ET
import pytest
from hypothesis import given, settings, strategies as st
from _harness import E, P, HS, extract, extract_source, assert_catches
import test_a4_launch_guards as a4

h24, h37, Box, status = a4.h24, a4.h37, a4.Box, a4.status
ON = st.sampled_from([0, 0.0, 1, True, '', [], 'x', 1e-4, {'a': 1}, [2.0, 2.5]])        # set: anything but None / False
OFF = st.sampled_from([None, False])


# ==================================================================================================================================
# FE-479: pilot_set
# ==================================================================================================================================
def prop_pilot_set(impl, k, v, present):
    prm = {k: v} if present else {'other': 1}
    want = present and v is not None and v is not False
    assert impl(prm, k) == want, f'pilot_set({prm}, {k!r}) = {impl(prm, k)}, expected {want}'


@pytest.mark.fe('FE-479')
@settings(max_examples=60)
@given(k=st.sampled_from(h37.PILOT_KEYS), v=ON | OFF, present=st.booleans())
def test_pilot_key_is_set_unless_absent_none_or_false(k, v, present):
    prop_pilot_set(h37.pilot_set, k, v, present)


# ==================================================================================================================================
# FE-349 / FE-479: h24 refuses a pilot / process key that the case's settings class does not carry
# ==================================================================================================================================
def prop_gate_refuses_stray_pilot_key(mod, root, monkeypatch, k, v):
    cd, prm = a4.preflight_tree(root, mod, monkeypatch)
    assert mod.check(cd)['ok'], 'a fresh build fails the preflight'
    json.dump(dict(prm, **{k: v}), open(cd + '_params.json', 'w'))
    r = mod.check(cd); stray = any(e.startswith('pilot / process option') and k in e for e in r['errors'])
    if v is None or v is False: assert not stray, f'{k} = {v!r} (off) reported as a pilot option: {r["errors"]}'
    else: assert not r['ok'] and stray, f'{k} = {v!r} in a production params file passed the gate: {r["errors"]} {r["warnings"]}'


@pytest.mark.fe('FE-349')
@pytest.mark.fe('FE-479')
@settings(max_examples=12)
@given(k=st.sampled_from([k for k in h37.PILOT_KEYS if k not in a4.LOCKED]), v=ON | OFF)
def test_preflight_refuses_a_pilot_key_the_class_does_not_carry(tmp_path, monkeypatch, k, v):
    with Box(tmp_path) as root: prop_gate_refuses_stray_pilot_key(h24, root, monkeypatch, k, v)


# ==================================================================================================================================
# FE-479: R7 settings-level check of the common settings
# ==================================================================================================================================
def prop_r7_flags_pilot_key_in_common(root, monkeypatch, k, v):
    a4.guard_tree(root, monkeypatch, {a4.CLS: dict(a4.LOCKED)})
    S = json.load(open(h37.SETTINGS)); S['common'][k] = v; json.dump(S, open(h37.SETTINGS, 'w'))
    got = status(h37.r7_pilot_keys, [])['R7-pilot-keys']
    assert got == ('FAIL' if (v is not None and v is not False) else 'PASS'), f'common {k} = {v!r}: R7 says {got}'


@pytest.mark.fe('FE-479')
# Fixed 2026-12-08: h37 r7_pilot_keys now tests the common settings with pilot_set (a falsy value such as 0 counts), like the classes.
@settings(max_examples=20)
@given(k=st.sampled_from(h37.PILOT_KEYS), v=st.sampled_from([0, 0.0, '', []]))
def test_r7_flags_a_falsy_pilot_value_in_the_common_settings(tmp_path, monkeypatch, k, v):
    with Box(tmp_path) as root: prop_r7_flags_pilot_key_in_common(root, monkeypatch, k, v)


@pytest.mark.fe('FE-479')
@settings(max_examples=20)
@given(k=st.sampled_from(h37.PILOT_KEYS), v=st.sampled_from([1, True, 'x', 1e-4]) | OFF)
def test_r7_flags_a_truthy_pilot_value_in_the_common_settings(tmp_path, monkeypatch, k, v):
    with Box(tmp_path) as root: prop_r7_flags_pilot_key_in_common(root, monkeypatch, k, v)


@pytest.mark.fe('FE-349')
@pytest.mark.fe('FE-479')
def test_pilot_key_properties_catch_the_original_gaps(tmp_path, monkeypatch):
    assert_catches(prop_pilot_set, lambda prm, k: bool(prm.get(k)), 'window_max_ups', 0, True)          # truthiness (before audit M2)
    class_keys_only = a4.h24_twin("        if stray: err.append(", "        if False: err.append(")                 # FE-349: only class keys compared
    with Box(tmp_path) as root: assert_catches(prop_gate_refuses_stray_pilot_key, class_keys_only, root, monkeypatch, 'follower_in_release', [2.0, 2.5])
    truthy = a4.h24_twin("_q.pilot_set(prm, k)", "prm.get(k)")
    with Box(tmp_path) as root: assert_catches(prop_gate_refuses_stray_pilot_key, truthy, root, monkeypatch, 'window_max_ups', 0)


# ==================================================================================================================================
# FE-490: every verdict-source set with a non-production law or drive is checked by a QA rule, whatever its class name
# ==================================================================================================================================
def unchecked_sets(sets, classes, route_e, law, fallback):
    out = []
    for s in sets:
        c = 'human_study/al_v2/%s/' % s; v = classes.get(c) or {}
        special = v.get('window_drive_mode') or any(str(x) != '0' for x in (v.get('restart_env') or {}).values())
        if special and c not in route_e and c not in law and c not in fallback: out.append(s)
        if v.get('window_drive_mode') and c not in route_e: out.append(s + ' (relative drive, not in R19)')
    return out


@pytest.mark.data
@pytest.mark.fe('FE-490')
def test_every_verdict_source_with_route_e_law_is_checked_by_r19():
    fc = os.path.join(E, 'ops', 'fric_compare.py')
    if not os.path.exists(fc) or not os.path.exists(h37.SETTINGS): pytest.skip('fric_compare.py or current_settings.json is absent')
    SETS = extract(fc, ['SETS']).SETS; C = json.load(open(h37.SETTINGS))['classes']
    assert not unchecked_sets(SETS, C, h37.ROUTE_E, h37.LAW_CLASSES, h37.FALLBACK_CLASSES), unchecked_sets(SETS, C, h37.ROUTE_E, h37.LAW_CLASSES, h37.FALLBACK_CLASSES)
    before = {k: v for k, v in h37.ROUTE_E.items() if 'pilot_mu03' not in k}                   # R19 before audit D-20261121-S1
    assert unchecked_sets(SETS, C, before, h37.LAW_CLASSES, h37.FALLBACK_CLASSES), 'the check would not have caught the pilot-named verdict sources'


# ==================================================================================================================================
# FE-511: R21 covers the verdict programs, the read-out methods and the label program
# ==================================================================================================================================
OPS = ('ops/fric_compare.py', 'ops/collect_split.py', 'ops/mu_req_field.py', 'ops/e07_batch.py', 'ops/law_shift.py')
LABEL = ('P/scripts/8_audit/h33_capability_audit.py',) + tuple('biocage-evo/methods/e0%d_x.py' % i for i in range(3, 8))
MENTION = ('results/surrogate', 'results/round2', 'propose_round', 'surrogate_fit')


def r21_tree(root, monkeypatch, dirty):
    a4.guard_tree(root, monkeypatch, {})
    for rel in tuple('biocage-evo/' + f for f in OPS) + LABEL:
        f = os.path.join(root, rel); os.makedirs(os.path.dirname(f), exist_ok=True)
        open(f, 'w').write('import json\nX = 1\n' + (f"SRC = '../{dirty[rel]}/x.json'\n" if rel in dirty else ''))
    vf = os.path.join(root, 'biocage-evo/results/method/fric/verdicts.json'); os.makedirs(os.path.dirname(vf))
    json.dump({'_meta': {}, 'p001': dict(windows=dict(flexion=dict(usable=False)))}, open(vf, 'w'))


def prop_r21_flags_every_program(check, root, monkeypatch, dirty):
    r21_tree(root, monkeypatch, dirty); got = check()
    assert got == ('WARN' if dirty else 'PASS'), f'R21 says {got}; estimator outputs mentioned in {sorted(dirty)}'


def twin_r21_ops_only():
    """R21 before the extension: the verdict programs in ops/ only."""
    evo = os.path.join(os.path.dirname(h37.P), 'biocage-evo')
    hits = [f for f in OPS if re.search('|'.join(MENTION), open(os.path.join(evo, f)).read())]
    return 'WARN' if hits else 'PASS'


@pytest.mark.fe('FE-511')
@settings(max_examples=40)
@given(dirty=st.dictionaries(st.sampled_from(tuple('biocage-evo/' + f for f in OPS) + LABEL), st.sampled_from(MENTION), max_size=2))
def test_r21_flags_estimator_outputs_in_any_verdict_or_label_program(tmp_path, monkeypatch, dirty):
    with Box(tmp_path) as root: prop_r21_flags_every_program(lambda: status(h37.r21_surrogate_separation)['R21-estimator-separation'], root, monkeypatch, dirty)


@pytest.mark.fe('FE-511')
def test_r21_property_catches_the_ops_only_check(tmp_path, monkeypatch):
    with Box(tmp_path) as root: assert_catches(prop_r21_flags_every_program, twin_r21_ops_only, root, monkeypatch, {LABEL[0]: 'results/surrogate'})


# ==================================================================================================================================
# FE-302: a restart window is valid exactly when no stiffness entry was dropped
# ==================================================================================================================================
def prop_window_valid_iff_no_drops(src, root, stderr_text, window):
    p, build, run = a4.h47_functions(src, root); s = a4.source_run(p, dict(E_soft=5.0, physio_rot_rad={window: 0.161}))
    cd = os.path.join(p, 'human_study/al_v2/pilot_holdH/p062_sm'); build(cd, s, [])
    open(os.path.join(cd, 'w_' + window, 'case.log'), 'w').write(' N O R M A L   T E R M I N A T I O N\n')
    def popen(cmd, cwd=None, env=None, stdout=None, stderr=None):
        stderr.write(stderr_text); stderr.close(); return a4.types.SimpleNamespace(wait=lambda: 0, returncode=0)
    ns = run.__globals__; ns['subprocess'] = a4.types.SimpleNamespace(run=a4.subprocess.run, DEVNULL=a4.subprocess.DEVNULL, Popen=popen)
    run(cd, 3, 2, window)
    res = json.load(open(os.path.join(cd, 'resources' + ('' if window == 'extension' else '_' + window) + '.json')))
    n = stderr_text.count('CRSSparseMatrix::add')
    assert res.get('profile_drops') == n and res.get('valid') is (n == 0), f'{n} dropped entries in stderr: resources {res.get("profile_drops")}, valid {res.get("valid")}'


LINE = st.sampled_from(['CRSSparseMatrix::add: entry (12, 40) outside the profile\n', 'warning: matrix is singular\n', 'cuDSS: factorization done\n', 'CRSSparseMatrix::add\n'])


@pytest.mark.fe('FE-302')
@settings(max_examples=8)
@given(lines=st.lists(LINE, max_size=6), window=st.sampled_from(['extension', 'flexion']))
def test_restart_window_is_valid_iff_no_stiffness_entry_was_dropped(tmp_path, lines, window):
    with Box(tmp_path) as root: prop_window_valid_iff_no_drops(a4.H47_SRC, root, ''.join(lines), window)


@pytest.mark.fe('FE-302')
def test_window_validity_property_catches_the_unrecorded_drops(tmp_path):
    old = a4.mutant(a4.H47_SRC, ', profile_drops=drops, valid=(drops == 0)', '')
    with Box(tmp_path) as root: assert_catches(prop_window_valid_iff_no_drops, old, root, 'CRSSparseMatrix::add: entry outside\n' * 3, 'extension')


# ==================================================================================================================================
# FE-483: every scorer with a literal friction coefficient uses the official one
# ==================================================================================================================================
def literal_mu(src):
    """MU_REAL of a program: (value of its top-level literal assignment, True if a top-level try block re-reads it) or None."""
    val, reread = None, False
    for n in ast.parse(src).body:
        if isinstance(n, ast.Assign):
            for t in n.targets:
                names = [t] if isinstance(t, ast.Name) else (t.elts if isinstance(t, ast.Tuple) else [])
                for i, e in enumerate(names):
                    if isinstance(e, ast.Name) and e.id == 'MU_REAL':
                        v = n.value if isinstance(t, ast.Name) else n.value.elts[i]
                        if isinstance(v, ast.Constant): val = v.value
        if isinstance(n, ast.Try) and any(isinstance(x, ast.Name) and x.id == 'MU_REAL' and isinstance(x.ctx, ast.Store) for x in ast.walk(n)): reread = True
    return None if val is None else (val, reread)


def prop_scorers_use_the_official_mu(sources, mu_official):
    bad = {f: m[0] for f, m in ((f, literal_mu(s)) for f, s in sources.items()) if m and not m[1] and m[0] != mu_official}
    assert not bad, f'programs that score with a friction coefficient other than the official {mu_official}: {bad}'


@pytest.mark.data
@pytest.mark.fe('FE-483')
def test_every_scorer_uses_the_official_friction_coefficient():
    vf = os.path.join(E, 'results', 'method', 'fric', 'verdicts.json')
    if not os.path.exists(vf): pytest.skip('verdicts.json is absent')
    mu = json.load(open(vf))['_meta']['mu_official']
    files = [os.path.join(E, d, f) for d in ('ops', 'methods') if os.path.isdir(os.path.join(E, d)) for f in sorted(os.listdir(os.path.join(E, d))) if f.endswith('.py')]
    src = {os.path.relpath(f, E): open(f, encoding='utf-8', errors='ignore').read() for f in files}
    assert 'ops/propose_round.py' in src and literal_mu(src['ops/propose_round.py']), 'propose_round.py no longer defines MU_REAL: adapt the test'
    prop_scorers_use_the_official_mu(src, mu)
    old = src['ops/propose_round.py'].replace('MU_REAL, BETA', 'MU_REAL, BETA', 1).replace(', 0.3, 0.3, 0.8,', ', 0.35, 0.3, 0.8,', 1)    # before PI 2026-11-22 item 17
    assert literal_mu(old)[0] == 0.35
    assert_catches(prop_scorers_use_the_official_mu, {'ops/propose_round.py': old}, mu)


# ==================================================================================================================================
# FE-424: the surrogate target of each window is the quantity the verdict judges there
# ==================================================================================================================================
SF = os.path.join(E, 'ops', 'surrogate_fit.py')


def surrogate_targets(src):
    """(the (window, evaluation point, name) tuple of the friction targets, the compiled statement that reads a window's value)."""
    tree = ast.parse(src); loops = [n for n in ast.walk(tree) if isinstance(n, ast.For) and 'post_ext' in ast.unparse(n.iter)]
    assert len(loops) == 1, 'surrogate_fit.py changed its target loop: adapt the test'
    vals = [n for n in ast.walk(loops[0]) if isinstance(n, ast.Assign) and ast.unparse(n.targets[0]) == 'val']
    assert len(vals) == 1, 'surrogate_fit.py changed its target read: adapt the test'
    return ast.literal_eval(loops[0].iter), compile(ast.Module(body=[vals[0]], type_ignores=[]), SF, 'exec')


def judged(w, wn):
    """What the verdict (fric_compare) judges at the window's evaluation point: flexion the any-direction translation (limit 1 mm),
    extension the signed posterior translation (limits 0.45 / 0.55 mm)."""
    at = '1p5Nm' if w['eval_point'] == '1.5Nm' else 'rom'
    return w['u_h_at_' + at] if wn == 'flexion' else w['post_at_' + at]


def prop_surrogate_target_is_the_judged_quantity(src, w_values):
    targets, stmt = surrogate_targets(src)
    assert {wn for wn, _, _ in targets} == {'flexion', 'extension'}
    for wn, ev, name in targets:
        w = dict(w_values, eval_point=ev); ns = dict(w=w, wn=wn, abs=abs); exec(stmt, ns)
        assert ns['val'] == judged(w, wn), f'target {name} ({wn} at {ev}) reads {ns["val"]}, the verdict judges {judged(w, wn)}'


vals4 = st.fixed_dictionaries({k: st.floats(-1.5, 1.5).map(lambda x: round(x, 4)) for k in ('u_h_at_1p5Nm', 'post_at_1p5Nm', 'u_h_at_rom', 'post_at_rom')}).filter(lambda d: len(set(d.values())) == 4)


@pytest.mark.fe('FE-424')
@settings(max_examples=40)
@given(w=vals4)
def test_surrogate_target_is_the_quantity_the_verdict_judges(w):
    prop_surrogate_target_is_the_judged_quantity(open(SF, encoding='utf-8').read(), w)


@pytest.mark.fe('FE-424')
def test_surrogate_target_property_catches_the_posterior_flexion_target():
    src = open(SF, encoding='utf-8').read()
    first_run = a4.mutant(src, "val = w['u_h_at_1p5Nm'] if wn == 'flexion' else w['post_at_rom']", "val = abs(w['post_at_1p5Nm'] if wn == 'flexion' else w['post_at_rom'])")
    assert_catches(prop_surrogate_target_is_the_judged_quantity, first_run, dict(u_h_at_1p5Nm=0.8, post_at_1p5Nm=-0.3, u_h_at_rom=0.9, post_at_rom=0.4))


# ==================================================================================================================================
# FE-101: FEBio <= 3 relative search radius -> FEBio 4 absolute length
# ==================================================================================================================================
h05 = extract(os.path.join(P, 'scripts', '1_validation', 'h05_prepare_c0c7.py'), ['convert'])
CTYPES = ['sliding-tension-compression', 'sliding-elastic', 'tied-elastic', 'sliding-node-on-facet']


def deck(contacts):
    r = ET.Element('febio_spec'); ET.SubElement(r, 'Material'); c = ET.SubElement(r, 'Contact')
    for k, (typ, sr) in enumerate(contacts):
        e = ET.SubElement(c, 'contact', type=typ, name=f'c{k}')
        if sr is not None: ET.SubElement(e, 'search_radius').text = repr(sr)
    return r


def prop_search_radius_absolute(convert, contacts, L):
    r = deck(contacts); convert(r, L); convert(r, L)                     # a second pass must not convert again
    for (typ, sr), e in zip(contacts, r.iter('contact')):
        got = e.find('search_radius')
        if typ == 'sliding-tension-compression':
            assert e.get('type') == 'sliding-elastic'
            if sr is not None: assert abs(float(got.text) - sr * L) <= 1e-5 * sr * L, f'relative radius {sr} x model size {L} = {sr * L}, written {got.text}'
        else:
            assert e.get('type') == typ and (sr is None or float(got.text) == sr), f'{typ}: changed by the conversion'


@pytest.mark.fe('FE-101')
@settings(max_examples=60)
@given(contacts=st.lists(st.tuples(st.sampled_from(CTYPES), st.none() | st.floats(0.001, 0.2)), min_size=1, max_size=5), L=st.floats(20.0, 400.0))
def test_relative_search_radius_becomes_an_absolute_length(contacts, L):
    prop_search_radius_absolute(h05.convert, contacts, L)


@pytest.mark.fe('FE-101')
def test_search_radius_property_catches_the_type_only_conversion():
    def type_only(root, L):
        for c in root.iter('contact'):
            if c.get('type') == 'sliding-tension-compression': c.set('type', 'sliding-elastic')
    assert_catches(prop_search_radius_absolute, type_only, [('sliding-tension-compression', 0.01)], 145.71)
    info = os.path.join(HS, 'fsu', 'C34_fsu_refined.json')
    if os.path.exists(info): assert abs(json.load(open(info))['herron_ref_length_mm'] - 145.71) < 0.01      # the model size h14 passes to convert()


# ==================================================================================================================================
# FE-102: every node of a surface or node set of the production FSU belongs to an element
# ==================================================================================================================================
def orphan_refs(root):
    geo = root.find('Geometry'); used = set()
    for eb in geo.findall('Elements'):
        for e in eb: used.update(int(v) for v in e.text.split(','))
    refs = {}
    for s in geo.findall('Surface') + geo.findall('NodeSet'):
        ids = {int(v) for f in s for v in (f.text or f.get('id', '')).split(',') if v.strip()} if s.tag == 'Surface' else {int(n.get('id')) for n in s}
        if ids - used: refs[s.get('name')] = sorted(ids - used)[:5]
    return refs


@pytest.mark.data
@pytest.mark.fe('FE-102')
def test_refined_fsu_surfaces_reference_only_element_nodes():
    f = os.path.join(HS, 'fsu', 'C34_fsu_refined.feb')
    if not os.path.exists(f): pytest.skip('human_study/fsu/C34_fsu_refined.feb is absent')
    root = ET.parse(f).getroot(); bad = orphan_refs(root)
    assert not bad, f'surfaces / node sets with nodes of no element: {bad}'
    geo = root.find('Geometry'); s = next(x for x in geo.findall('Surface') if len(x))                    # counter-example: an isolated point in a surface
    nid = max(int(n.get('id')) for n in geo.find('Nodes')) + 1; ET.SubElement(geo.find('Nodes'), 'node', id=str(nid)).text = '0,0,0'
    s[0].text = ','.join([str(nid)] + s[0].text.split(',')[1:])
    assert s.get('name') in orphan_refs(root)
