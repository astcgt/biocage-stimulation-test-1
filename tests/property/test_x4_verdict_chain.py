"""Verdict chain, second pass (biocage-evo/ops/collect_split.py, ops/fric_compare.py result files, ops/e07_batch.py).

Fixed errors behind these properties (QA audits 2026-11-04 .. 2026-11-13, DECISIONS 2026-11-05 04:10 items 1, 2, 4):
  FE-608  the radial-mix exclusion was the LAST link of the first-cause chain: of 32 radial-mix designs only 14 carried the class
          DESIGN/radial-mix-excluded, 11 were counted as dislocation-friction and 2 as interface-shear (PI 2026-11-05 item 2: the
          design-level exclusion applies first, regardless of the later gates);
  FE-616  restriction R03 ('real-friction results must not eliminate or pass any design') stayed worded as active while friction
          results eliminated designs; the fix: R03 superseded by a dated PI decision, every friction verdict file carries _meta.provisional;
  FE-662  designs that inherit a replicate's verdict kept the donor-less not-computable keys at top level (soft_face_locking True
          next to friction_check pass);
  FE-666  window_drive existed only in compare.json, not in the window rows of verdicts.json, and the snap disclosure was missing;
  FE-721  the insertion value of a window metric was read from the t 0 state instead of the seated state at t 3.5.

How the production code is reached
  collect_split.py and e07_batch.py work at import; their statements are executed in the sandboxes of test_a4_split_classes.py and
  test_a4_interface_shear.py (imported here as helper modules, nothing of them is changed). The other rows are invariants of the
  result files on disk, each with an in-memory counter-example that the check must reject.
"""
import json, os, re
import pytest
from hypothesis import given, settings, strategies as st
from _harness import E, P, HS, RES, assert_catches
import test_a4_split_classes as SPL
import test_a4_interface_shear as SHR

FRIC = os.path.join(RES, 'fric')


# ====================================================================================================================================
# FE-608  collect_split: the design-level exclusion is the first cause after the tied screening
# ====================================================================================================================================
MESH = {('radial', 'mix'): 'cage_B_radial_mix_d0.800.npz', ('axial', 'mix'): 'cage_A_axial_mix_d0.800.npz',
        ('radial', 'interleave'): 'cage_B_radial_interleave_d1.200.npz', ('axial', 'interleave'): 'cage_A_axial_interleave_d0.800.npz'}
EXCL = 'DESIGN/radial-mix-excluded'


def put_shear(root, table):
    d = os.path.join(root, 'evo', 'results', 'method', 'fric'); os.makedirs(d, exist_ok=True)
    json.dump(dict(designs={p: dict(verdict=k, reasons=['flexion@ROM 3.4 MPa'] if k == 'fail' else [], windows={}) for p, k in table.items() if k},
                   meta=dict(threshold_MPa=3.0, provisional='PI 2026-11-04: provisional')), open(os.path.join(d, 'e07_verdicts.json'), 'w'))


def prop_exclusion_first(src, root, combo, tied, friction, shear):
    """One design; tied in pass / open / fail (window evidence), friction and shear checks of any outcome. An excluded combination that
    is not a tied-screening fail must carry the exclusion class whatever the later gates say; a non-excluded one never carries it."""
    wins = SPL.GOOD()
    if tied == 'open': wins['AR_left'] = dict(reached=False, peak=0.1)
    SPL.put_run(root, 'physio_rot_split2', 'p101_gpu1', dict(SPL.PRM, cage_npz='human_study/al/meshes/' + MESH[combo]), sus=0.20 if tied == 'fail' else 0.10, wins=wins)
    SPL.put_friction(root, {'p101': friction}); put_shear(root, {'p101': shear})
    c = SPL.run_collect_split(root, src)['p101']
    assert c['gates']['tied_screening']['verdict'] == tied, f'generated tied screening {tied}, record says {c["gates"]["tied_screening"]}'
    excluded = combo == ('radial', 'mix')
    assert (c['gates']['design_rule']['verdict'] == 'excluded') == excluded, c['gates']['design_rule']
    if excluded and tied != 'fail':
        assert (c['class'], c['verdict']) == (EXCL, 'fail'), f'{combo}, tied {tied}, friction {friction}, shear {shear}: first cause {c["class"]} ({c["verdict"]}), the exclusion applies first'
    else:
        assert c['class'] != EXCL, f'{combo}, tied {tied}: class {c["class"]}'


BUG_EXCLUSION_LAST = lambda: SPL.mutant("    classes.setdefault(c['class'], []).append(p)",
                                        "    if exc and c['verdict'] != 'fail': move('fail', 'DESIGN/radial-mix-excluded', exc)\n    classes.setdefault(c['class'], []).append(p)").replace(
    "        if exc:\n            move('fail', 'DESIGN/radial-mix-excluded', exc)\n", "        if False:\n            pass\n")


@pytest.mark.fe('FE-608')
@settings(max_examples=40)
@given(combo=st.sampled_from(sorted(MESH)), tied=st.sampled_from(['pass', 'pass', 'open', 'fail']),
       friction=st.sampled_from([None, 'pass', 'fail', 'grey', 'open', 'open+error']), shear=st.sampled_from([None, 'pass', 'fail', 'open']))
def test_exclusion_is_the_first_cause_after_the_tied_screening(tmp_path, combo, tied, friction, shear):
    with SPL.Box(tmp_path) as root: prop_exclusion_first(SPL.SRC, root, combo, tied, friction, shear)


@pytest.mark.fe('FE-608')
def test_exclusion_property_catches_the_exclusion_applied_last(tmp_path):
    bug = BUG_EXCLUSION_LAST()
    assert bug.count("if False:\n            pass") == 1, 'collect_split.py changed the exclusion block: rewrite this buggy twin'
    with SPL.Box(tmp_path) as root: assert_catches(prop_exclusion_first, bug, root, ('radial', 'mix'), 'pass', 'fail', None)    # counted as dislocation-friction
    with SPL.Box(tmp_path) as root: assert_catches(prop_exclusion_first, bug, root, ('radial', 'mix'), 'pass', 'fail', 'fail')  # shear exceeded too


def check_exclusion_records(comp):
    bad = []; n = 0
    for p, c in comp.items():
        g = c.get('gates') or {}
        if (g.get('design_rule') or {}).get('verdict') != 'excluded': continue
        n += 1
        if (g.get('tied_screening') or {}).get('verdict') != 'fail' and c.get('class') != EXCL: bad.append(f'{p}: excluded, tied {g["tied_screening"]}, class {c.get("class")}')
        if (g.get('tied_screening') or {}).get('verdict') == 'fail' and c.get('class') == EXCL: bad.append(f'{p}: tied fail hidden under the exclusion')
    return bad, n


@pytest.mark.data
@pytest.mark.fe('FE-608')
def test_merged_file_puts_every_excluded_design_in_the_exclusion_class():
    f = os.path.join(RES, 'split', 'comp_by_design_merged.json')
    if not os.path.exists(f): pytest.skip('results/method/split/comp_by_design_merged.json is absent')
    bad, n = check_exclusion_records(json.load(open(f)))
    assert not bad, bad[:8]
    assert n >= 1, 'no excluded design in the merged file: the check ran on nothing'
    rec = lambda tied, cls: dict(gates=dict(design_rule=dict(verdict='excluded'), tied_screening=dict(verdict=tied)), **{'class': cls})
    assert check_exclusion_records({'p014': rec('pass', 'DESIGN/dislocation-friction')})[0]          # the 2026-11-04 state
    assert not check_exclusion_records({'p014': rec('pass', EXCL), 'p002': rec('fail', 'DESIGN/compression-sustained')})[0]


# ====================================================================================================================================
# FE-616  restrictions and the provisional mark of the friction verdicts
# ====================================================================================================================================
def check_restrictions(restrictions, decision_dates):
    """A restriction marked superseded must cite a dated PI decision that exists in the decision log."""
    bad = []
    for rid, r in restrictions.items():
        txt = r.get('text', '') + ' ' + ' '.join(r.get('refs', []))
        if not re.search(r'已取代|superseded|不再生效', txt, flags=re.I): continue
        dates = re.findall(r'PI (\d{4}-\d{2}-\d{2})', txt)
        if not dates or not any(d in decision_dates for d in dates): bad.append(f'{rid}: marked superseded without a dated PI decision of the log ({dates})')
    return bad


def check_provisional(verd, shear):
    bad = []
    if not str((verd.get('_meta') or {}).get('provisional') or '').strip(): bad.append('verdicts.json: _meta.provisional missing')
    if not str((shear.get('meta') or {}).get('provisional') or '').strip(): bad.append('e07_verdicts.json: meta.provisional missing')
    return bad


@pytest.mark.data
@pytest.mark.fe('FE-616')
def test_superseded_restriction_cites_its_decision_and_friction_verdicts_are_provisional():
    reg = os.path.join(HS, 'platform_capabilities.json'); fv = os.path.join(FRIC, 'verdicts.json'); sv = os.path.join(FRIC, 'e07_verdicts.json')
    for f in (reg, fv, sv, os.path.join(HS, 'DECISIONS.md')):
        if not os.path.exists(f): pytest.skip(f'{os.path.basename(f)} is absent')
    dates = set(re.findall(r'^## (\d{4}-\d{2}-\d{2})', open(os.path.join(HS, 'DECISIONS.md'), errors='ignore').read(), flags=re.M))
    restr = json.load(open(reg))['restrictions']
    assert not check_restrictions(restr, dates), check_restrictions(restr, dates)
    assert check_restrictions({'R03': dict(text='superseded by PI', refs=['T01'])}, dates), 'the check accepts a superseded mark without a decision'
    assert any(re.search(r'已取代|superseded', r['text'], flags=re.I) for r in restr.values()), 'no superseded restriction: the check ran on nothing'
    assert not check_provisional(json.load(open(fv)), json.load(open(sv))), check_provisional(json.load(open(fv)), json.load(open(sv)))
    assert check_provisional({'_meta': {}}, {'meta': {'provisional': 'x'}}), 'the check accepts a friction verdict file without the provisional mark'


# ====================================================================================================================================
# FE-662 / FE-666  verdict records: no not-computable key next to a decided verdict; provenance of every window row
# ====================================================================================================================================
NOT_COMPUTABLE = ('soft_face_locking', 'soft_face_locking_evidence', 'soft_face_locking_note', 'first_increment_pattern', 'computability', 'open_reason')


def check_decided_without_nc_flag(verd):
    return [f'{p}: verdict {d["verdict"]} with top-level {[k for k in NOT_COMPUTABLE if d.get(k)]}' for p, d in verd.items()
            if not p.startswith('_') and d.get('verdict') in ('pass', 'grey', 'fail') and any(d.get(k) for k in NOT_COMPUTABLE)]


def check_field_rows(rows):
    return [f'{r["design"]}: soft_face_locking {r["soft_face_locking"]} with friction_check {r["friction_check"]}' for r in rows
            if str(r.get('soft_face_locking')).strip().lower() == 'true' and r.get('friction_check') in ('pass', 'grey', 'fail', 'exceeded', 'within')]


@pytest.mark.data
@pytest.mark.fe('FE-662')
def test_no_decided_design_carries_a_not_computable_flag():
    import csv
    files = [os.path.join(FRIC, 'verdicts.json'), os.path.join(FRIC, 'verdicts_mu035_2026-11-20.json')]
    files = [f for f in files if os.path.exists(f)]
    if not files: pytest.skip('no friction verdict file')
    n = 0
    for f in files:
        verd = json.load(open(f)); n += sum(1 for p, d in verd.items() if not p.startswith('_') and d.get('verdict') in ('pass', 'grey', 'fail'))
        assert not check_decided_without_nc_flag(verd), (os.path.basename(f), check_decided_without_nc_flag(verd)[:6])
    assert n > 20, f'only {n} decided records: the check ran on almost nothing'
    fld = os.path.join(RES, 'mu_req_field.csv')
    if os.path.exists(fld): assert not check_field_rows(list(csv.DictReader(open(fld)))), check_field_rows(list(csv.DictReader(open(fld))))[:6]
    inh = dict(verdict='pass', verdict_source='replicate p068', soft_face_locking=['flexion'], soft_face_locking_note='x')    # p050 before the fix
    assert check_decided_without_nc_flag({'p050': inh}) and not check_decided_without_nc_flag({'p050': dict(verdict='pass', own=dict(soft_face_locking=['flexion']))})
    assert check_field_rows([dict(design='p050', soft_face_locking='True', friction_check='pass')])


WINDOW_FIELDS = ('set', 'case_dir', 'window_drive', 'insertion_process')


def check_window_provenance(verd):
    bad = []
    if not str((verd.get('_meta') or {}).get('window_drive_disclosure') or '').strip(): bad.append('_meta.window_drive_disclosure missing')
    for p, d in verd.items():
        if p.startswith('_'): continue
        for w, x in (d.get('windows') or {}).items():
            miss = [k for k in WINDOW_FIELDS if x.get(k) in (None, '')]
            if miss: bad.append(f'{p} {w}: {miss}')
    return bad


@pytest.mark.data
@pytest.mark.fe('FE-666')
def test_every_verdict_window_row_carries_its_provenance():
    f = os.path.join(FRIC, 'verdicts.json')
    if not os.path.exists(f): pytest.skip('results/method/fric/verdicts.json is absent')
    verd = json.load(open(f)); bad = check_window_provenance(verd)
    assert not bad, bad[:8]
    n = sum(len(d.get('windows') or {}) for p, d in verd.items() if not p.startswith('_'))
    assert n > 100, f'{n} window rows: the check ran on almost nothing'
    row = dict(set='physio_fric5', case_dir='p062_gpu1', insertion_process='production', window_drive=None)
    assert check_window_provenance({'_meta': dict(window_drive_disclosure='snap'), 'p062': dict(windows=dict(flexion=row))})     # 2026-11-13: compare.json only
    assert check_window_provenance({'_meta': {}, 'p062': dict(windows=dict(flexion=dict(row, window_drive='absolute')))})       # disclosure missing


# ====================================================================================================================================
# FE-721  e07_batch: the insertion value is the state at t 3.5, never the t 0 state (property of test_a4_interface_shear.py)
# ====================================================================================================================================
INS = "v[int(np.argmin(np.abs(t - 3.5)))]"


@pytest.mark.fe('FE-721')
def test_insertion_value_property_catches_the_t0_state(tmp_path):
    assert SHR.SRC.count(INS) == 1, 'e07_batch.py no longer selects the insertion state this way: rewrite this buggy twin'
    with SHR.Box(tmp_path) as root: SHR.prop_rom_shear_uses_valid_states(SHR.SRC, root, 3.0, 1.0, set(), SHR.TIMES[8], 99.0)       # production holds
    for bug in (SHR.SRC.replace(INS, 'v[0]'), SHR.SRC.replace(INS, 'v[int(np.argmin(np.abs(t - 0.0)))]')):                              # first state = t 0
        with SHR.Box(tmp_path) as root: assert_catches(SHR.prop_rom_shear_uses_valid_states, bug, root, 3.0, 1.0, set(), SHR.TIMES[8], 99.0)
