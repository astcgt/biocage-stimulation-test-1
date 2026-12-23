"""Re-read of the F13FRIC runs, study F13FRIC2 (../biocage-evo/results/method/fric/F13FRIC2_PREREGISTRATION.md; PI pending item 88).

Rules behind these properties (pre-registration of 2026-12-23):
  gate R     the reference comparison file (ops/fric_compare.py run with the F13FRIC window folders of the four designs withheld) may differ from
             the old live file only in tied comparison fields, and only where the new value is the tied merge's value. Anything else (a friction
             field, a missing or a new row) makes the reference invalid.
  gate 2R    after the normal run every row of a design other than the four equals the reference row in every field (difference 0), and every
             other-design verdict is equal. The stale-reference case of the first read must be caught by this gate, not excused.
  withhold   ops/fric_compare.py leaves folders out only when FRIC_COMPARE_WITHHOLD is set, and then refuses to write the live result folder.

How the production code is reached: ops/f13fric2_read.py is imported (it has a __main__ guard and runs nothing at import). The withhold refusal
is checked by starting ops/fric_compare.py with the variable set; the program stops before it reads or writes a result.
"""
import copy, itertools, os, subprocess, sys
import pytest
from _harness import E

sys.path.insert(0, os.path.join(E, 'ops'))
import f13fric2_read as F2


def row(s, d, w, **k):
    return dict(set=s, design=d, case_dir=d, window=w, u_h_at_rom=0.3, post_at_rom=0.2, tied_mu_squeeze=0.02, tied_slip_bound_mm=0.1, tied_translation_mm=0.05, tied_source='a', **k)


OLD = [row('s1', 'p131', 'extension'), row('s1', 'p131', 'flexion'), row('s1', 'p048', 'extension'), row('s2', 'p010', 'flexion'), row('s2', 'p027', 'flexion')]
MERGE = dict(p131=dict(extension=dict(mu_squeeze=0.014, one_face_slip_bound_mm=0.147, cage_translation_tied_mm=[0.03, 0.04, 9.0], source='b')))
UP = dict(OLD[0], tied_mu_squeeze=0.014, tied_slip_bound_mm=0.147, tied_translation_mm=0.05, tied_source='b')
REF = [UP] + OLD[1:]
LIVE = REF + [row('pilot_mu03GrN', p, w) for p in F2.DESIGNS for w in ('extension', 'flexion')]
VERD = dict(p131=dict(verdict='pass'), p010=dict(verdict='grey'), p048=dict(verdict='open'), _meta=dict(n=1))


def test_program_selftest_passes():
    assert F2.selftest()


def test_reference_brought_up_to_date_by_the_tied_merge_is_valid():
    g = F2.gate_r(REF, OLD, MERGE)
    assert g['ok'] and [x['row'] for x in g['rows_brought_up_to_date']] == ['s1 p131 p131 extension'] and F2.gate_r(OLD, OLD, MERGE)['ok']


@pytest.mark.parametrize('i,field', list(itertools.product(range(len(OLD)), ('u_h_at_rom', 'post_at_rom', 'window_law'))))
def test_reference_with_a_changed_friction_field_is_not_valid(i, field):
    ref = copy.deepcopy(REF); ref[i][field] = 'x' if field == 'window_law' else ref[i][field] + 1e-9
    assert not F2.gate_r(ref, OLD, MERGE)['ok']


@pytest.mark.parametrize('field', F2.TIED)
def test_reference_with_a_tied_value_that_is_not_the_merge_value_is_not_valid(field):
    ref = copy.deepcopy(REF); ref[0][field] = 'c' if field == 'tied_source' else ref[0][field] * 1.001
    assert not F2.gate_r(ref, OLD, MERGE)['ok']
    ref = copy.deepcopy(REF); ref[3][field] = 'c' if field == 'tied_source' else 0.5         # a design without an entry in the merge: nothing may change
    assert not F2.gate_r(ref, OLD, MERGE)['ok']


def test_reference_with_a_missing_or_a_new_row_is_not_valid():
    assert not F2.gate_r(REF[1:], OLD, MERGE)['ok'] and not F2.gate_r(REF + [row('pilot_mu03GrN', 'p048', 'flexion')], OLD, MERGE)['ok']


def test_gate_2r_passes_when_only_the_four_designs_changed():
    live = copy.deepcopy(LIVE); live[2]['u_h_at_rom'] = 0.9                                   # p048, one of the four
    assert F2.gate_2r(REF, live, VERD, dict(VERD, p048=dict(verdict='pass'), p003=dict(verdict='fail'), _meta=dict(n=2)))['ok']


@pytest.mark.parametrize('i,field', [(i, f) for i in (0, 1, 3) for f in ('u_h_at_rom', 'post_at_rom') + F2.TIED])
def test_gate_2r_catches_one_changed_field_of_another_design(i, field):
    live = copy.deepcopy(LIVE); live[i][field] = 'c' if field == 'tied_source' else live[i][field] + 1e-9
    g = F2.gate_2r(REF, live, VERD, VERD); assert not g['ok'] and g['n_rows_that_differ'] == 1


def test_gate_2r_catches_the_stale_reference_of_the_first_read():
    """The first read compared against a file older than the tied merge: the six p131 rows differed in the tied fields. With that reference the
    gate must fail again; the remedy is a fresh reference, not a gate that looks away from the tied fields."""
    assert not F2.gate_2r(OLD, LIVE, VERD, VERD)['ok']


def test_gate_2r_catches_rows_and_verdicts():
    assert not F2.gate_2r(REF, LIVE[1:], VERD, VERD)['ok'] and not F2.gate_2r(REF, LIVE + [row('s9', 'p010', 'extension')], VERD, VERD)['ok']
    assert not F2.gate_2r(REF, LIVE, VERD, dict(VERD, p010=dict(verdict='pass')))['ok'] and not F2.gate_2r(REF, LIVE, VERD, {k: v for k, v in VERD.items() if k != 'p131'})['ok']


def test_study_verdict_rule():
    assert [F2.study_verdict(True, n) for n in range(5)] == ['不通過', '不通過', '通過', '通過', '通過'] and all(F2.study_verdict(False, n) == '作廢' for n in range(5))


def test_withheld_run_refuses_the_live_result_folder():
    r = subprocess.run([sys.executable, os.path.join(E, 'ops', 'fric_compare.py'), '1'], env=dict(os.environ, FRIC_COMPARE_WITHHOLD='pilot_mu03GrN/p048'), capture_output=True, text=True, timeout=100)
    assert r.returncode != 0 and 'refused' in (r.stderr + r.stdout)


def test_steps_refuse_out_of_order_or_twice():
    src = open(os.path.join(E, 'ops', 'f13fric2_read.py'), encoding='utf-8').read()
    live = src[src.index('def live():'):src.index('def final():')]
    for need in ("'live' in o", "gate_R']['ok']", 'F13FRIC2_GO', "tied_merge_sha256", "live_compare_sha256"): assert need in live and live.index(need) < live.index('subprocess.run'), need
    ref = src[src.index('def reference():'):src.index('def live():')]; assert ref.index('os.path.exists(F2)') < ref.index('build_mirror()') and 'f13fric_before' in ref


# ---- note 1 of the pre-registration (2026-12-23): the live step reads the F13FRIC windows anew; a per-window read file left by an earlier read is
# ---- not an input. The chain programs reuse such a file when it exists, so the live step must refuse while one stands in a live result folder.
SUB = ('fric', 'fric/e07', 'fric/compression_under_friction_cache', 'obs01')


def _method(tmp_path, names):
    m = tmp_path / 'method'
    for d in SUB: (m / d).mkdir(parents=True)
    for d, n in names: (m / d / n).write_text('{}')
    return str(m)


@pytest.mark.parametrize('d', SUB)
@pytest.mark.parametrize('s', F2.F13_SETS)
@pytest.mark.parametrize('p', F2.DESIGNS)
def test_a_left_over_read_file_of_an_f13fric_window_is_found(tmp_path, d, s, p):
    pre = 'FRIC__' if d == 'obs01' else ''
    m = _method(tmp_path, [(d, f'{pre}{s}__{p}__extension.e04.json')])
    assert len(F2.stale_read_files(m)) == 1


def test_read_files_of_other_sets_and_designs_are_not_counted(tmp_path):
    m = _method(tmp_path, [('fric', 'pilot_mu03GrN__p131__extension.e04.json'), ('fric', 'pilot_mu03Gr__p048__extension.e04.json'), ('fric/e07', 'physio_fric5__p003__flexion.json'),
                           ('obs01', 'FRIC__pilot_g56Gr__p027__flexion.e06.json'), ('fric', 'p048__extension.e04.json')])
    assert F2.stale_read_files(m) == []


def test_the_evidence_folder_is_not_a_live_folder(tmp_path):
    m = _method(tmp_path, []); ev = os.path.join(m, 'fric', 'f13fric_void_1223', 'results', 'method', 'fric'); os.makedirs(ev)
    open(os.path.join(ev, 'pilot_mu03GrN__p048__extension.e04.json'), 'w').write('{}')
    assert F2.stale_read_files(m) == []


def test_the_live_folders_hold_no_left_over_read_file_before_the_live_step():
    # The live step itself writes read files of these windows (ops/fric_compare.py reads them anew), so the property holds only until it is made.
    import json
    if os.path.exists(F2.F2) and 'live' in json.load(open(F2.F2)): pytest.skip('the live step was made: its own read files stand in the live folders')
    assert F2.stale_read_files() == []


def _live_setup(tmp_path, monkeypatch, stale):
    import json
    out = tmp_path / 'fric'; out.mkdir(); (out / 'F13FRIC2_GO').write_text('answer and date')
    f2 = out / 'f13fric2.json'; f2.write_text(json.dumps(dict(reference=dict(gate_R=dict(ok=True), tied_merge_sha256='-', live_compare_sha256='-'))))
    calls = []
    monkeypatch.setattr(F2, 'OUT', str(out)); monkeypatch.setattr(F2, 'F2', str(f2)); monkeypatch.setattr(F2, 'stale_read_files', lambda method=None: list(stale))
    monkeypatch.setattr(F2.subprocess, 'run', lambda *a, **k: calls.append(a) or (_ for _ in ()).throw(AssertionError('the comparison program was started')))
    return out, f2, calls


@pytest.mark.parametrize('n', [1, 47])
def test_live_step_refuses_while_a_left_over_read_file_stands(tmp_path, monkeypatch, n):
    out, f2, calls = _live_setup(tmp_path, monkeypatch, ['f%d' % i for i in range(n)]); before = f2.read_bytes()
    with pytest.raises(SystemExit) as x: F2.live()
    assert 'reads the windows anew' in str(x.value) and str(n) in str(x.value)
    assert calls == [] and f2.read_bytes() == before and not (out / 'f13fric2_before').exists()


def test_live_step_passes_the_left_over_check_when_no_such_file_stands(tmp_path, monkeypatch):
    # control of the test above: with no left-over file the same setup is refused by the NEXT condition (the tied merge check), not by this one
    out, f2, calls = _live_setup(tmp_path, monkeypatch, [])
    with pytest.raises(SystemExit) as x: F2.live()
    assert 'reads the windows anew' not in str(x.value) and 'tied merge changed' in str(x.value) and calls == []
