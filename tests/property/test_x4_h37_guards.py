"""Quality-check guards of the verdict path (scripts/8_audit/h37_qa_check.py: R8, R9, R10, R13, R19 and the set coverage).

Fixed errors / standing rules behind these properties (QA_SYSTEM.md rows 25-28; QA audits 2026-11-05, 2026-11-21):
  FE-633  R13 returned PASS with no message when the pNNN_params.json file was missing: a missing input must be FAIL (unverifiable),
          never PASS (the pre-fix R13 is taken from git, commit 27de671^, as the buggy twin);
  FE-729  R8: a builder edit that changes a production deck must be found at once: the golden rebuild must be byte-identical;
  FE-730  R9: the cage material map must not be homogenised: one FEBio element block per cage material block of the element map;
  FE-731  R10: a decision entry or a gate-file change after the last audit must show the audit as due;
  FE-715  since mu 0.3 became official, the official verdict sets have 'pilot' in their names and the guards skipped them by name:
          every set that holds a verdict window must be scanned by a class-level integrity check whatever its name.

How the production code is reached
  h37_qa_check.py has a __main__ guard and is imported (through test_a4_launch_guards.py, whose tree helpers are reused). Its path
  constants are redirected with monkeypatch to a generated tree under pytest's temporary directory; the builder that R8 calls is a
  stand-in script in that tree. Nothing outside the temporary directory is written.
"""
import ast, glob, hashlib, json, os, re, sys, tempfile, time
import numpy as np
import pytest
from hypothesis import given, settings, strategies as st
from _harness import E, P, HS, RES, extract, extract_source, git_source, assert_catches
import test_a4_launch_guards as LG

h37, status, Box = LG.h37, LG.status, LG.Box


# ====================================================================================================================================
# FE-633  a missing input is FAIL, never a silent PASS (R13 params file, R9 element map)
# ====================================================================================================================================
def r13_before_fix(monkeypatch_p):
    src = git_source(P, '27de671^', 'scripts/8_audit/h37_qa_check.py')
    if src is None: return None
    f = extract_source(src, ['r13_window_amplitude'], inject=dict(rep=h37.rep), filename='h37_qa_check.py@27de671^')
    def run(dirs):
        f._ns['P'] = h37.P; del h37.R[:]; f.r13_window_amplitude(dirs); out = {c: s for c, s, _ in h37.R}; del h37.R[:]
        return out['R13-window-amplitude']
    return run


@pytest.mark.fe('FE-633')
def test_missing_params_file_is_a_failure_and_the_property_catches_the_silent_pass(tmp_path, monkeypatch):
    now = dict(flexion=0.126, extension=0.161)
    prod = lambda dirs: status(h37.r13_window_amplitude, dirs)['R13-window-amplitude']
    for run_dir in ('p139', 'p139_gpu2'):
        with Box(tmp_path) as root: LG.prop_window_amplitude(prod, root, monkeypatch, now, now, None, run_dir, has_params=False)
    twin = r13_before_fix(monkeypatch)
    if twin is None: pytest.skip('git cannot give the pre-fix h37 (commit 27de671^)')
    with Box(tmp_path) as root: LG.prop_window_amplitude(twin, root, monkeypatch, now, now, None, 'p139_gpu2', has_params=True)    # twin is otherwise R13
    with Box(tmp_path) as root: assert_catches(LG.prop_window_amplitude, twin, root, monkeypatch, now, now, None, 'p139_gpu2', False)


# ====================================================================================================================================
# FE-730  R9: one FEBio element block per cage material block (no homogenisation)
# ====================================================================================================================================
def put_case(cd, npz_blocks, feb_blocks):
    os.makedirs(cd, exist_ok=True)
    if npz_blocks is not None: np.savez(os.path.join(cd, 'cage_elems.npz'), block=np.array([b for b in npz_blocks for _ in range(3)]))
    els = ''.join(f'<Elements type="hex8" name="{b}"/>' for b in feb_blocks)
    open(os.path.join(cd, 'case.feb'), 'w').write(f'<febio_spec version="4.0"><Geometry>{els}</Geometry></febio_spec>')


def prop_one_block_per_material(check, root, phis, layout):
    """phis: distinct material values of the element map; layout: how the deck stores them."""
    mats = [f'cage_mix_{v:.2f}' for v in phis]; bone = ['C3_cortical', 'C4_cancellous', 'cage_biodisc']
    feb = {'one per material': mats, 'homogenised': ['cage_all'], 'one missing': mats[1:], 'renamed': [m.replace('mix', 'mixed') for m in mats],
           'no element map': mats}[layout]
    cd = os.path.join(root, 'p101'); put_case(cd, None if layout == 'no element map' else mats, bone + feb)
    want = 'PASS' if layout == 'one per material' else 'FAIL'
    assert check([cd]) == want, f'R9 says {check([cd])} for {len(phis)} materials stored as {layout}'


r9 = lambda dirs: status(h37.r9_blocks, dirs)['R9-material-blocks']


@pytest.mark.fe('FE-730')
@pytest.mark.fe('FE-633')
@settings(max_examples=40)
@given(phis=st.lists(st.sampled_from([0.0, 0.25, 0.5, 0.75, 1.0]), min_size=1, max_size=5, unique=True),
       layout=st.sampled_from(['one per material', 'one per material', 'homogenised', 'one missing', 'renamed', 'no element map']))
def test_material_map_is_never_homogenised(tmp_path, phis, layout):
    if layout == 'one missing' and len(phis) == 1: layout = 'homogenised'
    with Box(tmp_path) as root: prop_one_block_per_material(r9, root, phis, layout)


@pytest.mark.fe('FE-730')
def test_block_property_catches_a_deck_nobody_checks(tmp_path):
    with Box(tmp_path) as root: assert_catches(prop_one_block_per_material, lambda dirs: 'PASS', root, [0.0, 0.5, 1.0], 'homogenised')


@pytest.mark.data
@pytest.mark.fe('FE-730')
def test_production_samples_keep_one_block_per_material():
    """Two production cases (the first two physio_fric3 case directories with an element map, sorted): the element map and the deck agree block by block."""
    dirs = [d for d in sorted(glob.glob(os.path.join(HS, 'al_v2', 'physio_fric3', 'p*'))) if os.path.exists(os.path.join(d, 'cage_elems.npz'))][:2]
    if not dirs: pytest.skip('no physio_fric3 production case with cage_elems.npz')
    assert r9(dirs) == 'PASS'
    for cd in dirs:
        blocks = set(str(b) for b in np.load(os.path.join(cd, 'cage_elems.npz'), allow_pickle=True)['block'])
        assert len(blocks) >= 1


# ====================================================================================================================================
# FE-729  R8: the golden case rebuilt with the current builder is byte-identical
# ====================================================================================================================================
BUILDER = '''import sys, os, json, numpy as np
p = json.load(open(sys.argv[1])); d = sys.argv[2]; os.makedirs(d, exist_ok=True)
mats = ['cage_mix_%.2f' % v for v in p['phis']]
np.savez(os.path.join(d, 'cage_elems.npz'), block=np.array(mats))
els = ''.join('<Elements type="hex8" name="%s"/>' % m for m in mats)
open(os.path.join(d, 'case.feb'), 'w').write('<febio_spec><Geometry>%s</Geometry><Material E_soft="%r"/>DRIFT</febio_spec>' % (els, p['E_soft']))
'''


def prop_golden_rebuild(check, root, monkeypatch, prm, drift):
    p = os.path.join(root, 'P'); os.makedirs(os.path.join(p, 'human_study'), exist_ok=True)
    clean = os.path.join(p, 'clean_builder.py'); open(clean, 'w').write(BUILDER.replace('DRIFT', ''))
    edited = os.path.join(p, 'h14.py'); open(edited, 'w').write(BUILDER.replace('DRIFT', drift))
    pj = os.path.join(p, 'human_study', 'golden_params.json'); json.dump(prm, open(pj, 'w'))
    ref = os.path.join(root, 'ref'); import subprocess; subprocess.run([sys.executable, clean, pj, ref], check=True)
    md5 = hashlib.md5(open(os.path.join(ref, 'case.feb'), 'rb').read()).hexdigest()           # recorded when the golden case was built
    for k, v in dict(P=p, H14=edited, GOLDEN=dict(params='human_study/golden_params.json', md5=md5, note='test')).items(): monkeypatch.setattr(h37, k, v)
    monkeypatch.setattr(tempfile, 'tempdir', root)
    want = 'PASS' if drift == '' else 'FAIL'
    assert check() == want, f'R8 says {check()} for a builder edit {drift!r}'


r8 = lambda: status(h37.r8_golden)['R8-golden-rebuild']


@pytest.mark.fe('FE-729')
@settings(max_examples=6)
@given(prm=st.fixed_dictionaries(dict(E_soft=st.sampled_from([1.5, 5.0, 12.0]), phis=st.lists(st.sampled_from([0.0, 0.5, 1.0]), min_size=1, max_size=3, unique=True))),
       drift=st.sampled_from(['', '', ' ', '<Control window_static="1"/>']))
def test_builder_edit_that_changes_the_golden_deck_fails(tmp_path, monkeypatch, prm, drift):
    with Box(tmp_path) as root: prop_golden_rebuild(r8, root, monkeypatch, prm, drift)


@pytest.mark.fe('FE-729')
def test_golden_property_catches_a_builder_nobody_rebuilds(tmp_path, monkeypatch):
    with Box(tmp_path) as root: assert_catches(prop_golden_rebuild, lambda: 'PASS', root, monkeypatch, dict(E_soft=5.0, phis=[0.0, 1.0]), '<Control window_static="1"/>')


# ====================================================================================================================================
# FE-731  R10: a decision entry or a gate-file change after the last audit shows the audit as due
# ====================================================================================================================================
T_LAST = time.mktime(time.strptime('2026-11-21 20:56', '%Y-%m-%d %H:%M'))
fmt = lambda off: time.strftime('%Y-%m-%d %H:%M', time.localtime(T_LAST + 60 * off))


def prop_audit_due(check, root, monkeypatch, gates, heads, items):
    """gates: [minutes after the last audit] of the gate files; heads: [(minutes, is a PI decision)] of DECISIONS.md headings;
    items: register item statuses."""
    p = os.path.join(root, 'P'); qa = os.path.join(p, 'human_study', 'qa'); os.makedirs(qa)
    names = []
    for i, off in enumerate(gates):
        f = os.path.join(p, f'gate_{i}.py'); open(f, 'w').write('x = 1\n'); os.utime(f, (T_LAST + 60 * off, T_LAST + 60 * off)); names.append(f'gate_{i}.py')
    json.dump(dict(meta=dict(last_llm_audit=fmt(0), gate_files=names), items=[dict(id=f'I{i}', status=s) for i, s in enumerate(items)]), open(os.path.join(qa, 'QA_SPEC.json'), 'w'))
    txt = '# log\n' + ''.join(f'## {fmt(off)} — ' + ('PI DECISIONS on the pending items' if pi else 'isolation pilots: density effect') + '\ntext\n' for off, pi in heads)
    open(os.path.join(p, 'human_study', 'DECISIONS.md'), 'w').write(txt)
    monkeypatch.setattr(h37, 'P', p); monkeypatch.setattr(h37, 'QA', qa)
    due = any(off > 0 for off in gates) or any(off > 0 and pi for off, pi in heads)
    got = check()
    assert got['R10-llm-audit-due'] == ('WARN' if due else 'PASS'), f'audit due {due} (gates {gates}, headings {heads}): R10 says {got["R10-llm-audit-due"]}'
    assert got['R10-register'] == ('FAIL' if any(s in ('unmapped', '不符') for s in items) else 'PASS'), f'register {items}: {got["R10-register"]}'


r10 = lambda: status(h37.r10_register)
offs = st.integers(-3000, 3000).filter(lambda x: x != 0)


@pytest.mark.fe('FE-731')
@settings(max_examples=40)
@given(gates=st.lists(offs, max_size=3), heads=st.lists(st.tuples(offs, st.booleans()), max_size=4),
       items=st.lists(st.sampled_from(['符合', '符合', 'unmapped', '不符', 'partial']), max_size=4))
def test_audit_is_due_after_any_decision_or_gate_change(tmp_path, monkeypatch, gates, heads, items):
    with Box(tmp_path) as root: prop_audit_due(r10, root, monkeypatch, gates, heads, items)


@pytest.mark.fe('FE-731')
def test_due_property_catches_a_decision_without_a_code_check(tmp_path, monkeypatch):
    nothing = lambda: {'R10-llm-audit-due': 'PASS', 'R10-register': 'PASS'}                        # before the register: nothing flagged
    with Box(tmp_path) as root: assert_catches(prop_audit_due, nothing, root, monkeypatch, [], [(30, True)], [])     # evaluation-point decision logged
    with Box(tmp_path) as root: assert_catches(prop_audit_due, nothing, root, monkeypatch, [], [], ['不符'])
    def decisions_only():                                                                             # gate-file changes ignored
        out = r10(); spec = json.load(open(os.path.join(h37.QA, 'QA_SPEC.json')))
        txt = open(os.path.join(h37.P, 'human_study', 'DECISIONS.md')).read()
        out['R10-llm-audit-due'] = 'WARN' if 'PI DECISIONS' in txt and any(fmt(o) in txt for o in range(1, 3001)) else 'PASS'
        return out
    with Box(tmp_path) as root: assert_catches(prop_audit_due, decisions_only, root, monkeypatch, [45], [], [])


@pytest.mark.fe('FE-794')
@settings(max_examples=30)
@given(dec=st.integers(-30, 30))
def test_decision_heading_with_an_approximate_time_counts(tmp_path, monkeypatch, dec):
    """FE-794 (2026-12-08): '## 2026-11-21 21:0x PI: ...' after an audit at 20:56 of the same day must make the audit due. The
    heading's ten-minute block is read as its latest minute (conservative). dec = ten-minute blocks after the audit's block."""
    with Box(tmp_path) as root:
        p = os.path.join(root, 'P'); qa = os.path.join(p, 'human_study', 'qa'); os.makedirs(qa)
        json.dump(dict(meta=dict(last_llm_audit=fmt(0), gate_files=[]), items=[]), open(os.path.join(qa, 'QA_SPEC.json'), 'w'))
        t = T_LAST + 600 * dec; hh = time.strftime('%Y-%m-%d %H:%M', time.localtime(t)); head = hh[:-1] + 'x'
        open(os.path.join(p, 'human_study', 'DECISIONS.md'), 'w').write(f'# log\n## {head} PI: 「都依照建議」\ntext\n')
        monkeypatch.setattr(h37, 'P', p); monkeypatch.setattr(h37, 'QA', qa)
        latest = head.replace('x', '9'); due = latest > fmt(0)
        got = r10()['R10-llm-audit-due']
        assert got == ('WARN' if due else 'PASS'), f'heading {head}, audit {fmt(0)}: due {due}, R10 says {got}'


@pytest.mark.fe('FE-794')
def test_approximate_time_property_catches_the_date_only_reading(tmp_path, monkeypatch):
    def date_only():
        spec = json.load(open(os.path.join(h37.QA, 'QA_SPEC.json'))); last = spec['meta']['last_llm_audit']
        txt = open(os.path.join(h37.P, 'human_study', 'DECISIONS.md')).read()
        heads = re.findall(r'^## (\d{4}-\d{2}-\d{2}(?: \d{2}:\d{2})?)[^\n]*PI[ :：][^\n]*$', txt, flags=re.M)
        return {'R10-llm-audit-due': 'WARN' if [h for h in heads if h > last[:len(h)]] else 'PASS'}
    def prop(check, dec):
        with Box(tmp_path) as root:
            p = os.path.join(root, 'P'); qa = os.path.join(p, 'human_study', 'qa'); os.makedirs(qa)
            json.dump(dict(meta=dict(last_llm_audit=fmt(0), gate_files=[]), items=[]), open(os.path.join(qa, 'QA_SPEC.json'), 'w'))
            head = time.strftime('%Y-%m-%d %H:%M', time.localtime(T_LAST + 600 * dec))[:-1] + 'x'
            open(os.path.join(p, 'human_study', 'DECISIONS.md'), 'w').write(f'# log\n## {head} PI: 「都依照建議」\ntext\n')
            monkeypatch.setattr(h37, 'P', p); monkeypatch.setattr(h37, 'QA', qa)
            assert check()['R10-llm-audit-due'] == 'WARN', f'heading {head} after the audit {fmt(0)} not flagged'
    assert_catches(prop, date_only, 2)


# ====================================================================================================================================
# FE-715  every set that holds a verdict window is scanned by a class-level integrity check, whatever its name
# ====================================================================================================================================
FC = os.path.join(E, 'ops', 'fric_compare.py')


def r7_sets():
    fn = next(n for n in ast.parse(open(os.path.join(P, 'scripts', '8_audit', 'h37_qa_check.py'), encoding='utf-8').read()).body
              if isinstance(n, ast.FunctionDef) and n.name == 'r7_pilot_keys')
    tup = [ast.literal_eval(c.iter) for c in ast.walk(fn) if isinstance(c, ast.comprehension) and isinstance(c.iter, ast.Tuple)]
    assert tup, 'r7_pilot_keys no longer lists its production sets as a literal: adapt this test'
    return set(tup[0])


def scanned_sets(route_e, law, fallback, r7):
    cls = lambda k: k.rstrip('/').split('/')[-1]
    return {cls(k) for k in route_e} | {cls(k) for k in law} | {cls(k) for k in fallback} | {s for s in r7 if 'pilot' not in s}   # R7 skips 'pilot' names


def check_set_coverage(verd, sets, scanned, req=('flexion', 'extension')):
    used = {x['set'] for p, d in verd.items() if not p.startswith('_') for w, x in (d.get('windows') or {}).items() if w in req and x.get('set')}
    return [f'set {s} decides required windows but no class-level h37 check scans it' for s in sorted(used) if s not in scanned], used, [s for s in used if s not in sets]


@pytest.mark.data
@pytest.mark.fe('FE-715')
def test_every_verdict_set_is_scanned_whatever_its_name():
    f = os.path.join(RES, 'fric', 'verdicts.json')
    if not os.path.exists(f): pytest.skip('results/method/fric/verdicts.json is absent')
    fc = extract(FC, ['SETS', 'SMALL_STEP_SETS', 'G56_SETS']); sets = tuple(fc.SETS) + tuple(fc.SMALL_STEP_SETS) + tuple(fc.G56_SETS); verd = json.load(open(f))   # 2026-12-17: small-step slots (pending item 39 b) are verdict sources too; 2026-12-18: G56 slots (item 56)
    scanned = scanned_sets(h37.ROUTE_E, h37.LAW_CLASSES, h37.FALLBACK_CLASSES, r7_sets())
    bad, used, foreign = check_set_coverage(verd, sets, scanned)
    assert not foreign, f'verdict windows from sets outside fric_compare SETS: {foreign}'
    assert not bad, bad
    assert any('pilot' in s for s in used), 'no pilot-named verdict set today: the name-independence was not exercised'
    old = {k: v for k, v in h37.ROUTE_E.items() if 'pilot_mu03' not in k}                       # R19 before 2026-11-21: pilot names skipped
    assert check_set_coverage(verd, sets, scanned_sets(old, h37.LAW_CLASSES, h37.FALLBACK_CLASSES, r7_sets()))[0], 'the check accepts the pre-fix guard list'


# ====================================================================================================================================
# R26 (2026-12-22)  the stored slip-out sheet equals a rebuild with the current program (QA D-20261218-20, D-20261217-20 reopened 2026-12-21)
# ====================================================================================================================================
@pytest.mark.data
@pytest.mark.fe('GUARD-H37-R26')
def test_slipout_sheet_rule_passes_today_and_catches_the_program_that_read_the_superseded_cycle_record(tmp_path):
    """Live data. The stored sheet must equal a rebuild; the program as it was before evo commit 841e1f4 (it showed the production-parent
    8-cycle record for designs whose class comes from the process-G record) must be reported with the designs that carry a process-G record."""
    sheet = os.path.join(E, 'results', 'method', 'slipout', 'slipout_sheet.json')
    if not os.path.exists(sheet): pytest.skip('no slip-out sheet')
    keep = list(h37.R)
    try:
        now = h37.r26_slipout_sheet()
        assert now is not None and not (now['json'] or now['holdout'] or now['csv']), f'the stored slip-out sheet differs from a rebuild: {now}'
        old = git_source(E, '841e1f4^', 'ops/slipout_sheet.py')
        if old is None: pytest.skip('git cannot give the pre-fix program')
        f = tmp_path / 'slipout_sheet_before_fix.py'; f.write_text(old, encoding='utf-8')
        got = h37.r26_slipout_sheet(str(f)); last = h37.R[-1]
        assert got is not None, f'the pre-fix program could not be run against today\'s inputs: {last[2]}'
        comp = json.load(open(os.path.join(E, 'results', 'method', 'split', 'comp_by_design_merged.json')))
        with_g = sorted(p for p, c in comp.items() if c.get('cycles_8_G') or c.get('cycles_8_fix'))
        assert last[0] == 'R26-slipout-sheet' and last[1] == 'FAIL', f'the pre-fix program was not reported: {last[:2]}'
        assert with_g and set(with_g) <= set(got['json']), f'designs with a process-G or fix-step record {with_g}; reported {got["json"]}'
    finally:
        h37.R[:] = keep


# ====================================================================================================================================
# QA D-20261217-20 (reopened 2026-12-23)  the 8-cycle parent in the slip-out sheet is the insertion process of the run that gave the record
# ====================================================================================================================================
def sheet_rows(script):
    import runpy
    g = runpy.run_path(script, run_name='parent_check'); g['build'].__globals__.update(E=E, OUT=os.path.join(E, 'results', 'method', 'slipout'))
    return g['build']()[0]


def parent_mismatches(rows):
    """Designs whose stated 8-cycle parent differs from the insertion process in the input record (case.json) of the run folder that gave
    the record. Returns (mismatches, rows checked per process). R26 cannot see this error: it only compares the stored sheet with a rebuild."""
    c8 = json.load(open(os.path.join(E, 'results', 'method', 'e10', 'cyc8m03_summary.json')))['designs']
    fdt = os.path.join(E, 'results', 'method', 'e10', 'cyc8dt_summary.json'); cdt = json.load(open(fdt))['designs'] if os.path.exists(fdt) else {}
    bad, n = [], {True: 0, False: 0}      # n: rows checked per insertion process (True = process G)
    for r in rows:
        m = r.get('repeated_motion') or {}; src = m.get('source') or ''; p = r['design']
        if src.startswith('CYC8M03'): cands = [os.path.dirname(os.path.join(P, c8[p]['window']))]
        elif src.startswith('CYC8DT'): cands = sorted(glob.glob(os.path.join(HS, 'al_v2', cdt[p]['set'], p + '_gpu*'))) + [os.path.join(HS, 'al_v2', cdt[p]['set'], p)]
        else: continue
        cj = next((os.path.join(d, 'case.json') for d in cands if os.path.exists(os.path.join(d, 'case.json'))), None)
        if cj is None: continue
        is_g = (json.load(open(cj)).get('params') or {}).get('insertion_process') == 'G'; n[is_g] += 1
        if is_g != str(m.get('parent') or '').startswith('process-G'): bad.append(p)
    return sorted(bad), n


@pytest.mark.data
@pytest.mark.fe('GUARD-SHEET-PARENT')
def test_sheet_states_the_insertion_process_of_the_run_that_gave_each_cycle_record(tmp_path):
    """Live data. Every row with a CYC8M03 / CYC8DT record: parent text = insertion process of that run folder. The program as it was at
    evo commit 811ff5c (it wrote the production parent for every such row) must be caught with p121, whose class comes from that record."""
    script = os.path.join(E, 'ops', 'slipout_sheet.py')
    if not os.path.exists(os.path.join(E, 'results', 'method', 'e10', 'cyc8m03_summary.json')): pytest.skip('no 8-cycle summary')
    bad, n = parent_mismatches(sheet_rows(script))
    if min(n.values()) < 3: pytest.skip(f'too few run folders of the 8-cycle records are readable here (process G {n[True]}, production {n[False]})')
    assert not bad, f'8-cycle parent text differs from the run input for {bad} (rows checked: process G {n[True]}, production {n[False]})'
    stored = json.load(open(os.path.join(E, 'results', 'method', 'slipout', 'slipout_sheet.json')))['rows']
    assert not parent_mismatches(stored)[0], f'the stored sheet states a wrong 8-cycle parent: {parent_mismatches(stored)[0]}'
    old = git_source(E, '811ff5c', 'ops/slipout_sheet.py')
    if old is None: pytest.skip('git cannot give the pre-fix program')
    f = tmp_path / 'slipout_sheet_811ff5c.py'; f.write_text(old, encoding='utf-8')
    obad, _ = parent_mismatches(sheet_rows(str(f)))
    assert 'p121' in obad and len(obad) >= 5, f'the pre-fix program was not caught: {obad}'


# ====================================================================================================================================
# R27 (2026-12-23)  stale capability cells are listed at every run (QA D-20261215-13, third reopening: 24 cells were stale and unlisted)
# ====================================================================================================================================
@pytest.mark.fe('GUARD-H37-R27')
def test_stale_capability_cells_are_reported(monkeypatch):
    """The rule's list = the registry's own stale cells; a registry whose every cell is stale gives WARN with every cell, an unreadable one FAIL."""
    sys.path.insert(0, os.path.join(P, 'scripts', '8_audit')); import h33_capability_audit as h33
    reg = h33.Registry(h33.REG); want = [f'{cid} [{cfg}]' for cid, c in reg.checks.items() for cfg in c.configs if (c.result(cfg, reg) or ('',))[0] == 'stale']
    keep = list(h37.R)
    try:
        got = h37.r27_label_stale(); assert got == want and h37.R[-1][1] == ('WARN' if want else 'PASS'), (got, want, h37.R[-1][:2])
        monkeypatch.setattr(h33.Check, 'result', lambda self, cfg, reg: ('stale', ['X']) if cfg in self.configs else None)
        allc = h37.r27_label_stale(); assert h37.R[-1][1] == 'WARN' and len(allc) == sum(len(c.configs) for c in reg.checks.values()) > 50, h37.R[-1]
        monkeypatch.setattr(h33, 'Registry', lambda *a: (_ for _ in ()).throw(ValueError('broken registry')))
        assert h37.r27_label_stale() is None and h37.R[-1][1] == 'FAIL', h37.R[-1]
    finally:
        h37.R[:] = keep
