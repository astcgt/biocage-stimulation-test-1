"""Capability scorecard logic (scripts/8_audit/h33_capability_audit.py).

Fixed errors behind these properties (ledger rows about the capability labels):
  - a label kept saying 'pass' after the code it depends on had been changed (evidence older than the component);
  - a 'reconfirmed' note was the only legitimate way to keep an old evidence date, and it must count;
  - a gap was shown as 'conditionally qualified' although no BOUNDED usage limit covered it (scope statements and exclusions
    do not bound an error, so they must never upgrade a row);
  - a capability was summarised better than its worst required check.
The scorecard is generated, so the rules live in h33: the tests run its classes on generated registries.
"""
import os, types
from datetime import datetime, timedelta
import pytest
from hypothesis import given, strategies as st
from hypothesis import settings as h_settings
from _harness import P, load_module, assert_catches

h33 = load_module(os.path.join(P, 'scripts', '8_audit', 'h33_capability_audit.py'))
T0 = datetime(2026, 11, 1, 12, 0, 0)
offsets = st.integers(-20 * 24 * 60, 20 * 24 * 60)                      # minutes around T0
states = st.sampled_from(['pass', 'partial', 'fail', 'not_run', 'deferred'])


def iso(minutes): return (T0 + timedelta(minutes=minutes)).isoformat(timespec='minutes')


def registry(component_minutes, restrictions=()):
    comp = h33.Component('C', 'component', ['unused'], _mtime=(T0 + timedelta(minutes=component_minutes)).timestamp())
    return types.SimpleNamespace(components={'C': comp}, restrictions={r.id: r for r in restrictions})


def check(state, evidence_minutes, reconfirmed_minutes=None):
    st_ = {'state': state, 'date': iso(evidence_minutes)}
    if reconfirmed_minutes is not None: st_['reconfirmed'] = {'date': iso(reconfirmed_minutes), 'note': 'checked'}
    return h33.Check('X-01', 'NUM', 'f', 'check', True, ['TIED'], ['C'], {'TIED': st_}, {})


# ---- evidence older than the code it depends on is never shown as current ----------------------------------------------------------
def prop_changed_component_makes_the_row_stale(result, state, evidence, reconfirmed, component):
    got, newer = result(check(state, evidence, reconfirmed), 'TIED', registry(component))
    last_checked = max(evidence, reconfirmed if reconfirmed is not None else evidence)
    changed_after = component > last_checked
    if state in ('pass', 'partial') and changed_after:
        assert got == 'stale' and newer == ['C'], f'evidence {evidence}, component changed at {component}: shown as {got}'
    else:
        assert got == state, f'state {state} shown as {got}'


@pytest.mark.fe('GUARD-H33-STALE')
@given(state=states, evidence=offsets, reconfirmed=st.none() | offsets, component=offsets)
def test_row_is_stale_exactly_when_its_component_changed_after_the_last_check(state, evidence, reconfirmed, component):
    if component in (evidence, reconfirmed): component += 1               # equal minutes: order undefined at this resolution
    prop_changed_component_makes_the_row_stale(lambda ck, g, reg: ck.result(g, reg), state, evidence, reconfirmed, component)


def test_stale_property_catches_labels_that_ignore_code_changes():
    twin_trust_label = lambda ck, g, reg: (ck.status[g]['state'], [])                       # before h33: the label was the truth
    assert_catches(prop_changed_component_makes_the_row_stale, twin_trust_label, 'pass', 0, None, 60)

    def twin_ignores_reconfirmation(ck, g, reg):                                             # a reconfirmed row shown stale forever
        s = ck.status[g]; newer = reg.components['C'].mtime() > h33.parse_date(s['date'])
        return ('stale', ['C']) if newer and s['state'] in ('pass', 'partial') else (s['state'], [])
    assert_catches(prop_changed_component_makes_the_row_stale, twin_ignores_reconfirmation, 'pass', 0, 120, 60)


# ---- only a bounded usage limit upgrades a gap -------------------------------------------------------------------------------------
def prop_only_a_bounded_limit_upgrades(verdict, state, rtype, covers, cfg_ok):
    r = h33.Restriction('R99', rtype, ['TIED'] if cfg_ok else ['FRIC'], ['X-01'] if covers else ['Y-02'], 'text')
    got = verdict(check(state, 0), 'TIED', registry(-60, [r]))
    bounded = rtype == 'bounded' and covers and cfg_ok
    want = {'deferred': '暫緩', 'pass': '合格'}.get(state) or ('有條件合格' if bounded else ('不合格' if state == 'fail' else '未評'))
    assert got == want, f'state {state}, restriction {rtype} (covers {covers}, config {cfg_ok}) shown as {got}, expected {want}'


@pytest.mark.fe('GUARD-H33-BOUNDED')
@given(state=states, rtype=st.sampled_from(['bounded', 'exclusion', 'scope']), covers=st.booleans(), cfg_ok=st.booleans())
def test_only_a_bounded_usage_limit_on_this_check_and_configuration_upgrades_it(state, rtype, covers, cfg_ok):
    prop_only_a_bounded_limit_upgrades(lambda ck, g, reg: ck.verdict(g, reg), state, rtype, covers, cfg_ok)


def test_bounded_property_catches_any_restriction_upgrading_a_gap():
    def twin_any_restriction(ck, g, reg):
        s = ck.status[g]['state']
        if s == 'pass': return '合格'
        return '有條件合格' if any(ck.id in x.covers for x in reg.restrictions.values()) else ('不合格' if s == 'fail' else '未評')
    assert_catches(prop_only_a_bounded_limit_upgrades, twin_any_restriction, 'fail', 'scope', True, True)
    assert_catches(prop_only_a_bounded_limit_upgrades, twin_any_restriction, 'partial', 'bounded', True, False)


# ---- a capability is never better than its worst required check --------------------------------------------------------------------
@pytest.mark.fe('GUARD-H33-WORST')
@given(vs=st.lists(st.sampled_from(h33.ORDER), min_size=1, max_size=8))
def test_summary_is_the_worst_member(vs):
    w = h33.worst(vs)
    assert w in vs and all(h33.ORDER.index(v) <= h33.ORDER.index(w) for v in vs)


def test_worst_property_catches_a_best_of_summary():
    def prop(worst, vs):
        w = worst(vs); assert all(h33.ORDER.index(v) <= h33.ORDER.index(w) for v in vs)
    assert_catches(prop, lambda vs: min(vs, key=h33.ORDER.index), ['合格', '不合格'])


# ---- a configuration stopped by a PI decision is shown as stopped, with its last verdict kept (2026-12-08) -----------------------------
def prop_suspended_configuration_is_shown_as_suspended(verdict, vs, suspended):
    """A suspended configuration is never shown as n/a, as passing, or as its bare last verdict; a configuration in use is unchanged."""
    cks = [h33.Check(f'X-{k:02d}', 'NUM', 'f', 'check', True, ['TIED'], [], {'TIED': {'state': s, 'date': iso(0)}}, {}) for k, s in enumerate(vs)]
    cap = h33.Capability('NUM', '[數值]', 'n', 'primary', 'q', {'f': h33.Facet('f', 'facet', 'q', cks)})
    reg = types.SimpleNamespace(components={}, restrictions={}, configs={'TIED': {'suspended': {'date': '2026-11-05', 'text': 'stopped'}} if suspended else {}})
    got = verdict(cap, 'TIED', reg); last = h33.worst([c.verdict('TIED', reg) for c in cks])
    if suspended: assert got.startswith('暫停') and last in got and got != last, f'suspended configuration shown as {got!r} (last verdict {last})'
    else: assert got == last, f'configuration in use shown as {got!r}, worst check {last}'


@pytest.mark.fe('GUARD-H33-SUSPENDED')
@given(vs=st.lists(states, min_size=1, max_size=5), suspended=st.booleans())
def test_suspended_configuration_keeps_its_last_verdict_and_says_so(vs, suspended):
    prop_suspended_configuration_is_shown_as_suspended(lambda cap, g, reg: cap.verdict(g, reg), vs, suspended)


def test_suspended_property_catches_a_plain_or_a_hidden_verdict():
    plain = lambda cap, g, reg: h33.worst([f.verdict(g, reg) for f in cap.facets.values()])          # before 2026-12-08: shown as 不合格
    assert_catches(prop_suspended_configuration_is_shown_as_suspended, plain, ['fail'], True)
    assert_catches(prop_suspended_configuration_is_shown_as_suspended, lambda cap, g, reg: 'n/a', ['fail'], True)   # hiding the rows


# ---- today's registry --------------------------------------------------------------------------------------------------------------
@pytest.mark.data
@pytest.mark.fe('GUARD-H33-REGISTRY')
def test_todays_registry_has_no_structural_error():
    reg = h33.Registry()
    assert not reg.errors, reg.errors[:10]
    for r in reg.restrictions.values():
        assert r.covers, f'{r.id} covers no check'


# ---- goals (2026-12-22): every question the PI wants answered is hosted by a check ---------------------------------------------------
def mini_registry(path, goals, status=None):
    import json
    d = {'configs': {'TIED': {'name': 't'}}, 'components': {}, 'restrictions': {},
         'capabilities': {'NUM': {'label': '[數值]', 'name': 'n', 'priority': 'primary', 'question': 'q', 'facets': {'f': {'name': 'f', 'question': 'q'}}}},
         'checks': [{'id': 'X-01', 'cap': 'NUM', 'facet': 'f', 'required': True, 'configs': ['TIED'], 'name': 'c', 'method': 'm', 'threshold': 't', 'depends': [],
                     'status': {'TIED': status or {'state': 'pass', 'date': iso(0)}}}], 'goals': {'items': goals}}
    open(path, 'w', encoding='utf-8').write(json.dumps(d, indent=1, ensure_ascii=False) + '\n'); return path


def prop_goal_needs_a_host(goal_errors, tmp, hosts, not_a_check):
    """A goal is accepted exactly when it names at least one existing check, or is declared not to be a check (and then names none)."""
    g = {'id': 'G1', 'text': 'question', 'hosts': hosts}
    if not_a_check: g['not_a_check'] = 'priority statement'
    errs = goal_errors(mini_registry(os.path.join(tmp, 'reg.json'), [g]))
    ok = (bool(hosts) and all(h == 'X-01' for h in hosts) and not not_a_check) or (not hosts and not_a_check)
    assert bool(errs) == (not ok), f'hosts {hosts}, not_a_check {not_a_check}: errors {errs}'


@pytest.mark.fe('GUARD-H33-GOALS')
@h_settings(max_examples=30, deadline=None)
@given(hosts=st.lists(st.sampled_from(['X-01', 'X-99']), max_size=3), not_a_check=st.booleans())
def test_a_goal_without_a_hosting_check_is_a_registry_error(tmp_path_factory, hosts, not_a_check):
    tmp = str(tmp_path_factory.mktemp('goals'))
    real = lambda path: [e for e in h33.Registry(path).errors if e.startswith('goal')]
    prop_goal_needs_a_host(real, tmp, hosts, not_a_check)


def test_goal_property_catches_a_registry_that_ignores_goals(tmp_path):
    assert_catches(prop_goal_needs_a_host, lambda path: [], str(tmp_path), [], False)          # before 2026-12-22: no goal list, a question nobody hosts went unseen
    assert_catches(prop_goal_needs_a_host, lambda path: [], str(tmp_path), ['X-99'], False)


@pytest.mark.fe('GUARD-H33-GOALS')
def test_scorecard_shows_each_goal_with_its_hosts_and_the_progress_count(tmp_path):
    reg = h33.Registry(mini_registry(str(tmp_path / 'reg.json'), [{'id': 'G1', 'text': 'how far does it slip', 'hosts': ['X-01'], 'answer': 'a'}]))
    txt = h33.render(reg)
    assert '| G1 | how far does it slip' in txt and 'X-01 TIED:合格' in txt
    assert reg.progress() == {('NUM', 'TIED'): {'合格': 1}} and '| [數值] | TIED | 1 | 1 | 0 | 0 | 0 | — |' in txt


# ---- reconfirm (2026-12-22): the date comes from the clock and the earlier note is kept ---------------------------------------------
def prop_reconfirm(reconfirm, tmp):
    """After a reconfirm the cell carries a date not older than the call, the new note, and the earlier note; state and evidence date do not move."""
    import json, time
    old = {'state': 'pass', 'date': iso(0), 'reconfirmed': {'date': iso(5), 'note': 'EARLIER NOTE'}}
    path = mini_registry(os.path.join(tmp, 'reg.json'), [], dict(old)); t0 = time.strftime('%Y-%m-%dT%H:%M')
    reconfirm(path, 'X-01', 'TIED', 'numbers checked against file F')
    st_ = json.load(open(path, encoding='utf-8'))['checks'][0]['status']['TIED']
    assert st_['state'] == 'pass' and st_['date'] == iso(0), 'state or evidence date moved'
    assert st_['reconfirmed']['date'] >= t0, f"date {st_['reconfirmed']['date']} is older than the call {t0}"
    assert 'numbers checked against file F' in st_['reconfirmed']['note'] and 'EARLIER NOTE' in st_['reconfirmed']['note'], 'the earlier note was dropped'


def _h33_reconfirm(path, cid, cfg, note):
    keep = h33.REG; h33.REG = path
    try: assert h33.main(['reconfirm', cid, cfg, note]) == 0
    finally: h33.REG = keep


@pytest.mark.fe('GUARD-H33-RECONFIRM')
def test_reconfirm_stamps_the_clock_and_keeps_the_earlier_note(tmp_path):
    prop_reconfirm(_h33_reconfirm, str(tmp_path))


def test_reconfirm_property_catches_a_typed_date_and_a_replaced_note(tmp_path):
    import json
    def by_hand(path, cid, cfg, note, date=iso(6), keep=False):          # 2026-12-21: 02:40 typed while the evidence file was written at 02:42; old notes replaced
        d = json.load(open(path, encoding='utf-8')); st_ = d['checks'][0]['status'][cfg]
        st_['reconfirmed'] = {'date': date, 'note': note + (st_['reconfirmed']['note'] if keep else '')}; open(path, 'w', encoding='utf-8').write(json.dumps(d))
    assert_catches(prop_reconfirm, lambda *a: by_hand(*a, keep=True), str(tmp_path))                                  # typed (old) date
    import time
    assert_catches(prop_reconfirm, lambda *a: by_hand(*a, date=time.strftime('%Y-%m-%dT%H:%M')), str(tmp_path))      # note replaced


# ---- R21 (2026-12-08): the designs named as "flag uncertain" are the designs the data put inside the measured mesh band -------------
def prop_band_designs_are_named(text, shear, band, line=3.0):
    """Every design whose shear read-out lies within the measured relative mesh spread of the flag line is named in the usage limit,
    and no design outside it is named as uncertain."""
    import re
    lo, hi = line / (1 + band), line / (1 - band); want = sorted(p for p, v in shear.items() if v is not None and lo <= v <= hi)
    part = text.split('(2)')[1].split('(3)')[0]; named = sorted(set(re.findall(r'p\d{3}', part)))
    assert named == want, f'usage limit names {named}; the data put {want} inside {lo:.2f}..{hi:.2f} MPa'


@pytest.mark.data
@pytest.mark.fe('GUARD-R21-BAND')
def test_r21_names_exactly_the_designs_inside_the_measured_mesh_band():
    import json
    reg = json.load(open(os.path.join(P, 'human_study', 'platform_capabilities.json'))); E = os.path.join(os.path.dirname(P), 'biocage-evo', 'results', 'method')
    band = json.load(open(os.path.join(E, 'numconv', 'num16_multi.json')))['summary_verdict_like']['p99']['max_abs_rel']
    shear = {p: x.get('shear_req_p99_MPa') for p, x in json.load(open(os.path.join(E, 'fric', 'e07_verdicts.json')))['designs'].items()}
    text = reg['restrictions']['R21']['text']
    assert f'band = {band:.3f}' in text, f'R21 does not carry the measured band {band:.3f}'
    prop_band_designs_are_named(text, shear, band)


def test_band_property_catches_a_design_left_out_and_a_design_added():
    text = 'x (2) p001, p002 (3) y'; shear = dict(p001=3.0, p002=2.6, p003=9.0)
    prop_band_designs_are_named(text, shear, 0.19)
    assert_catches(prop_band_designs_are_named, 'x (2) p001 (3) y', shear, 0.19)
    assert_catches(prop_band_designs_are_named, 'x (2) p001, p002, p003 (3) y', shear, 0.19)


# ---- an open finding blocks the rows on its evidence path (DECISIONS 2026-12-08 09:5x; audit D-20261208-26) -------------------------
def prop_open_finding_blocks_its_rows(findings, state_of):
    """No row named in the 'blocks' list of an OPEN finding is in state 'pass' (it may be partial under a usage limit, or fail)."""
    bad = [(f['id'], c, g) for f in findings if f.get('date') == 'OPEN' for c, g in f.get('blocks', []) if state_of(c, g) == 'pass']
    assert not bad, f'rows still "pass" behind an open finding: {bad}'


@pytest.mark.data
@pytest.mark.fe('GUARD-OPEN-FINDING-BLOCKS')
def test_no_row_behind_an_open_finding_is_marked_pass():
    import json
    reg = json.load(open(os.path.join(P, 'human_study', 'platform_capabilities.json'))); by = {c['id']: c for c in reg['checks']}
    rows = json.load(open(os.path.join(P, 'human_study', 'qa', 'FIXED_ERRORS.json')))['rows']
    import glob, re
    xf = set()                                             # findings kept as strict expected failures in this suite
    for t in glob.glob(os.path.join(P, 'tests', 'property', 'test_*.py')):
        xf |= set(re.findall(r"@pytest\.mark\.fe\('([^']+)'\)\n@pytest\.mark\.xfail\(strict=True", open(t).read()))
    assert xf, 'the scan for strict expected failures found nothing: the check would be empty'   # 2026-12-13: FE-796 is fixed; any strict expected failure proves the scan works
    live = [f for f in rows if f.get('status') == 'open' or f['id'] in xf]   # no fix yet, or a strict-xfail finding
    missing = [f['id'] for f in live if 'blocks' not in f]
    assert not missing, f'open findings without a blocks list (say which label rows they block, or give an empty list): {missing}'
    prop_blocks_entries_name_rows(live, {c: set(by[c]['status']) for c in by})
    prop_open_finding_blocks_its_rows([dict(f, date='OPEN') for f in live], lambda c, g: by[c]['status'][g]['state'])


# FE-798: an entry of a 'blocks' list is a [check, configuration] pair that names a row of the register (not a text such as 'NUM-15 FRIC')
def prop_blocks_entries_name_rows(findings, rows):
    """rows: check id -> set of configurations that have a status."""
    bad = [(f['id'], b) for f in findings for b in f.get('blocks', []) if not (isinstance(b, (list, tuple)) and len(b) == 2 and b[0] in rows and b[1] in rows[b[0]])]
    assert not bad, f"'blocks' entries that are not a [check, configuration] pair of the register: {bad}"


@pytest.mark.fe('FE-798')
def test_blocks_entry_written_as_text_is_caught():
    rows = {'A-1': {'TIED', 'FRIC'}}
    prop_blocks_entries_name_rows([dict(id='FE-X', blocks=[['A-1', 'FRIC']]), dict(id='FE-Y', blocks=[])], rows)
    assert_catches(prop_blocks_entries_name_rows, [dict(id='FE-X', blocks=['A-1 FRIC'])], rows)        # the error of 2026-12-09
    assert_catches(prop_blocks_entries_name_rows, [dict(id='FE-X', blocks=[['A-1', 'GPUFE']])], rows)   # a configuration the row does not have
    assert_catches(prop_blocks_entries_name_rows, [dict(id='FE-X', blocks=[['A-9', 'TIED']])], rows)    # a check that does not exist


def test_open_finding_property_catches_a_row_left_at_pass():
    f = [dict(id='FE-X', date='OPEN', blocks=[['A-1', 'TIED']]), dict(id='FE-Y', date='2026-12-01', blocks=[['A-2', 'TIED']])]
    prop_open_finding_blocks_its_rows(f, lambda c, g: 'partial' if c == 'A-1' else 'pass')
    assert_catches(prop_open_finding_blocks_its_rows, f, lambda c, g: 'pass')


# ---- depends_exclude (2026-12-14): a component that matters for one config only does not make the other config stale -----------------
def two_config_check(exclude):
    st_ = {'state': 'pass', 'date': iso(0)}
    raw = dict(depends_exclude={'FRIC': ['C']} if exclude else {}, depends_exclude_reason={'FRIC': 'reason'} if exclude else {})
    return h33.Check('X-02', 'NUM', 'f', 'check', True, ['TIED', 'FRIC'], ['C'], {'TIED': dict(st_), 'FRIC': dict(st_)}, raw)


@given(component=st.integers(1, 20 * 24 * 60))
@h_settings(max_examples=20)
def test_depends_exclude_applies_to_its_config_only(component):
    ck = two_config_check(True); reg = registry(component)
    assert ck.result('FRIC', reg) == ('pass', []), 'the excluded component still makes FRIC stale'
    assert ck.result('TIED', reg)[0] == 'stale', 'the exclusion leaked into the other config'


def test_depends_exclude_control_without_exclusion_is_stale():
    """Control: the same check without the exclusion is stale in both configs, so the test above measures the exclusion."""
    ck = two_config_check(False); reg = registry(60)
    assert ck.result('FRIC', reg)[0] == 'stale' and ck.result('TIED', reg)[0] == 'stale'
