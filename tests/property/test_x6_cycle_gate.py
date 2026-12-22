"""8-cycle necessary condition of PASS in the merged verdicts (biocage-evo/ops/collect_split.py, PI 2026-12-08 item 20 option A, applied
2026-12-11 with pending item 42 「依照建議」).

Fixed error behind these properties:
  FE-799  the pass list and the computable-rate label ignored the 8-cycle condition: after the 8-cycle runs CYC8M03 (7 of 25 PASS designs
          computed all 8 cycles, 4 of them ratcheting) the pass list still held all 25 designs (audit QA_AUDIT_2026-12-11, D-20261211-6 / -7).

Rule (pre-registration results/method/e10/CYC8M03_PREREGISTRATION.md): a design that passes the single-motion gates stays PASS only when its
8 cycles are complete and the state is steady or settling; complete + ratcheting -> DESIGN/cyclic-ratcheting (fail); not complete ->
[數值]/cycles-not-computable (open, a numerical problem); no 8-cycle record -> [觀測]/cycles-not-run (open: no pass by absence).
Rule added PI 2026-12-14 (pending item 45 option (a), 「全部依照建議」): a complete steady / settling record whose largest in-plane translation
at any cycle peak (max_inplane_mm) exceeds 1.0 mm -> DESIGN/cyclic-displacement-limit (fail); without that field -> [觀測]/cycles-displacement-not-read
(open: no pass by absence).
  FE-801  the 8-cycle gate read only the last two cycle-to-cycle changes: p105 moved 0.77 -> 4.36 mm posterior over 8 cycles, ended 'settling'
          and stayed on the pass list (pending item 45).
Rules added PI 2026-12-14 (「如果會碰到這種收斂問題的設計都是不合格的設計，那就不需要解決，直接貼不合格標籤，但是如果這個收斂問題是會在合格設計出現，
就需要解決並確定數值穩定與正確」): a stopped series with a COMPUTED peak (converged state within 0.05 s of the peak time) above 1.0 mm in any
direction -> DESIGN/cyclic-displacement-limit-lowerbound (fail); a complete small-step run (CYC8DT) replaces a stopped series only when the
extension peaks both runs computed (at least 2) agree within U = 0.031 mm.
  FE-802  stopped 8-cycle series were all left open as 'numerical' although 11 of 15 had already computed a peak above the 1.0 mm limit
          (10 in the production run, p065 in the small-step run), and p094's complete small-step series was not used.
  FE-803  (audit 2026-12-14b, D-20261214-12 / -16) the FE-802 fix let a replaced small-step series PASS p094, which the CYC8DT pre-registration
          forbids and the PI rule does not allow before stability is confirmed; the agreement compared only the extension posterior translation;
          a computed over-limit peak of a stopped record was ignored when a pooled duplicate was complete. Now: a replaced record can fail a
          design but not pass it ([數值]/cycles-pass-not-confirmed, open); agreement needs every common peak, posterior and any-direction, within U;
          an over-limit computed peak of any pooled record fails the group.
The production statements run in the sandbox of test_a4_split_classes.py; the buggy twin is the production source with the gate switched off.
"""
import json, os
import pytest
from hypothesis import given, settings, strategies as st
from _harness import RES, assert_catches
from test_a4_split_classes import SRC, PRM, GOOD, Box, put_run, put_friction, put_cycles, run_collect_split, mutant

WANT = {'steady': ('pass', 'PASS'), 'settling': ('pass', 'PASS'), 'ratcheting': ('fail', 'DESIGN/cyclic-ratcheting'),
        None: ('open', '[數值]/cycles-not-computable'), 'absent': ('open', '[觀測]/cycles-not-run')}
GATE_OFF = mutant("    if c['verdict'] == 'pass' and p in lists['both'] and not use_g8:\n        rat = ", "    if False:\n        rat = ")


def prop_cycle_gate(src, root, state):
    """One design that passes the tied screening and the friction check; its 8-cycle state decides whether it stays PASS."""
    put_run(root, 'physio_rot_split2', 'p036_gpu3', PRM, sus=0.10, wins=GOOD()); put_friction(root, {'p036': 'pass'})
    put_cycles(root, {} if state == 'absent' else {'p036': state})
    c = run_collect_split(root, src)['p036']
    assert (c['verdict'], c['class']) == WANT[state], f'8-cycle state {state}: {c["verdict"]} {c["class"]}, rule gives {WANT[state]}'
    if state != 'absent': assert c.get('cycles_8', {}).get('complete') == (state is not None), f'cycles_8 record {c.get("cycles_8")}'


@pytest.mark.fe('FE-799')
@given(state=st.sampled_from(['steady', 'settling', 'ratcheting', None, 'absent']))
@settings(max_examples=10)
def test_pass_needs_steady_or_settling_8_cycles(tmp_path, state):
    with Box(tmp_path) as root: prop_cycle_gate(SRC, root, state)


@pytest.mark.fe('FE-799')
def test_cycle_gate_property_catches_the_original_bug(tmp_path):
    for state in ('ratcheting', None, 'absent'):
        with Box(tmp_path) as root: assert_catches(prop_cycle_gate, GATE_OFF, root, state)


G8_CLASS = {'通過': 'PASS', '算不出': '[數值]/cycles-not-computable', '持續累積': 'DESIGN/cyclic-ratcheting', '超過位移限值': 'DESIGN/cyclic-displacement-limit',
            '超過位移限值（下界）': 'DESIGN/cyclic-displacement-limit-lowerbound', '不重現': '[數值]/pass-not-reproduced', '位移未讀': '[觀測]/cycles-displacement-not-read'}


def check_cycles(comp):
    """Problems in comp_by_design_merged.json (empty list = every class agrees with the design's 8-cycle record)."""
    bad = []
    for p, c in comp.items():
        g = c.get('cycles_8_G')
        if g:   # CYC8G / CYC8G2 (PI pending items 68 b and 69; QA D-20261221-6): the process-G record decides the class of a G56-switched design
            want = G8_CLASS.get(g.get('verdict'))
            if c.get('class') != want: bad.append(f'{p}: class {c.get("class")} but the process-G 8-cycle verdict {g.get("verdict")} gives {want}')
            if g.get('verdict') == '持續累積' and g.get('state') != 'ratcheting': bad.append(f'{p}: ratcheting verdict, state {g.get("state")}')
            if want and 'displacement-limit' in want and not (g.get('max_inplane_mm') or 0) > 1.0: bad.append(f'{p}: displacement-limit class without a peak over 1.0 mm, record {g}')
            if want == 'PASS' and not (g.get('max_inplane_mm') is not None and g['max_inplane_mm'] <= 1.0): bad.append(f'{p}: PASS with process-G peak {g.get("max_inplane_mm")} mm')
            continue
        r = c.get('cycles_8') or {}
        if c.get('class') == 'PASS' and not (r.get('complete') and r.get('state') in ('steady', 'settling')): bad.append(f'{p}: PASS with 8-cycle record {r or None}')
        if c.get('class') == 'DESIGN/cyclic-ratcheting' and not (r.get('complete') and r.get('state') == 'ratcheting'): bad.append(f'{p}: ratcheting class, record {r}')
        if c.get('class') == '[數值]/cycles-not-computable' and r.get('complete') is not False: bad.append(f'{p}: not-computable class, record {r}')
        if c.get('class') == 'DESIGN/cyclic-displacement-limit-lowerbound' and not (r.get('complete') is False and r.get('over_limit_peaks')) and not any(
                (x.get('over_limit_peaks')) for x in [r]): bad.append(f'{p}: lower-bound class without a computed peak over 1.0 mm, record {r}')
        if c.get('class') == 'PASS' and r.get('small_step') and not r.get('confirmed_by_replicate'): bad.append(f'{p}: PASS on a small-step record that replaced a stopped production series {r["small_step"]} (audit D-20261214-12: not confirmed)')
        if c.get('class') == '[數值]/cycles-pass-not-confirmed' and not (r.get('small_step') or {}).get('agree'): bad.append(f'{p}: pass-not-confirmed class without an agreeing small-step record, record {r}')
        if c.get('class') == 'PASS' and not (r.get('max_inplane_mm') is not None and r['max_inplane_mm'] <= 1.0): bad.append(f'{p}: PASS with 8-cycle peak in-plane {r.get("max_inplane_mm")} mm (limit 1.0, PI 2026-12-14 item 45 (a))')
    return bad


@pytest.mark.data
@pytest.mark.fe('FE-799')
def test_merged_pass_list_applies_the_8_cycle_condition():
    f = os.path.join(RES, 'split', 'comp_by_design_merged.json')
    if not os.path.exists(f): pytest.skip('results/method/split/comp_by_design_merged.json is absent')
    comp = json.load(open(f)); bad = check_cycles(comp)
    assert not bad, bad[:10]
    assert any(c.get('cycles_8') for c in comp.values()), 'no design carries an 8-cycle record: the check ran on nothing'


@pytest.mark.fe('FE-799')
def test_merged_cycle_check_catches_the_original_bug():
    kept = {'p067': {'class': 'PASS', 'cycles_8': dict(complete=True, state='ratcheting')}, 'p065': {'class': 'PASS', 'cycles_8': dict(complete=False, state=None)}}
    assert {b.split(':')[0] for b in check_cycles(kept)} == {'p067', 'p065'}
    assert not check_cycles({'p036': {'class': 'PASS', 'cycles_8': dict(complete=True, state='steady', max_inplane_mm=0.64)}})
    assert len(check_cycles({'p105': {'class': 'PASS', 'cycles_8': dict(complete=True, state='settling', max_inplane_mm=4.36)}})) == 1


LIMIT_OFF = mutant("        elif ok8 and any((recs[q].get('max_inplane_mm') or 0) > CYC_INPLANE_LIMIT for q in ok8):", "        elif False:")
ABSENT_OFF = mutant("        elif ok8 and any(recs[q].get('max_inplane_mm') is None for q in ok8):", "        elif False:")   # twin: a missing read-out passes


def prop_cycle_displacement_limit(src, root, state, inplane):
    """A steady or settling design stays PASS only while every cycle peak is within 1.0 mm in any direction (PI 2026-12-14 item 45 (a))."""
    put_run(root, 'physio_rot_split2', 'p036_gpu3', PRM, sus=0.10, wins=GOOD()); put_friction(root, {'p036': 'pass'})
    put_cycles(root, {'p036': state}, inplane={'p036': inplane})
    c = run_collect_split(root, src)['p036']
    want = ('open', '[觀測]/cycles-displacement-not-read') if inplane == 'absent' else (('fail', 'DESIGN/cyclic-displacement-limit') if inplane > 1.0 else ('pass', 'PASS'))
    assert (c['verdict'], c['class']) == want, f'{state}, max in-plane {inplane}: {c["verdict"]} {c["class"]}, rule gives {want}'
    if inplane != 'absent': assert c['cycles_8']['max_inplane_mm'] == inplane, f'cycles_8 record {c["cycles_8"]}'


@pytest.mark.fe('FE-801')
@given(state=st.sampled_from(['steady', 'settling']), inplane=st.one_of(st.floats(0.0, 6.0, allow_nan=False), st.sampled_from([1.0, 1.0000001, 0.9999999, 'absent'])))
@settings(max_examples=25)
def test_every_cycle_peak_within_1mm_any_direction(tmp_path, state, inplane):
    with Box(tmp_path) as root: prop_cycle_displacement_limit(SRC, root, state, inplane)


@pytest.mark.fe('FE-801')
def test_cycle_displacement_property_catches_the_original_bug(tmp_path):
    with Box(tmp_path) as root: assert_catches(prop_cycle_displacement_limit, LIMIT_OFF, root, 'settling', 4.356)
    with Box(tmp_path) as root: assert_catches(prop_cycle_displacement_limit, ABSENT_OFF, root, 'steady', 'absent')


def test_cycle_displacement_ratcheting_keeps_its_own_class(tmp_path):
    """Control: a ratcheting design with a large in-plane peak keeps the ratcheting class (the limit is checked after ratcheting)."""
    with Box(tmp_path) as root:
        put_run(root, 'physio_rot_split2', 'p036_gpu3', PRM, sus=0.10, wins=GOOD()); put_friction(root, {'p036': 'pass'})
        put_cycles(root, {'p036': 'ratcheting'}, inplane={'p036': 4.0})
        c = run_collect_split(root, SRC)['p036']
        assert (c['verdict'], c['class']) == ('fail', 'DESIGN/cyclic-ratcheting'), (c['verdict'], c['class'])


# ---- FE-802: stopped series (PI 2026-12-14) ------------------------------------------------------------------------------------------
def put_cycles_raw(root, prod, small=None):
    """cyc8m03_summary.json and cyc8dt_summary.json with the records given (fields as written by ops/cyc8m03_summary.py / cyc8dt_summary.py)."""
    d = os.path.join(root, 'evo', 'results', 'method', 'e10'); os.makedirs(d, exist_ok=True)
    json.dump(dict(designs=prod), open(os.path.join(d, 'cyc8m03_summary.json'), 'w'))
    if small is not None: json.dump(dict(designs=small), open(os.path.join(d, 'cyc8dt_summary.json'), 'w'))


def series(n, complete, base=0.5, step=0.01, inplane=0.6, dt_state=0.0, over_at=None, pk_base=0.3):
    pp = [round(base + step * i, 4) for i in range(n)]
    pk = [dict(cycle=i + 1, window=w, t_nominal=(4.0 if w == 'flexion' else 5.0) + 2 * i, t_state=(4.0 if w == 'flexion' else 5.0) + 2 * i + dt_state,
               inplane_mm=(inplane if over_at == (i, w) else pk_base)) for i in range(n) for w in ('flexion', 'extension')]
    return dict(complete=complete, state='steady' if complete else None, state_reference=None, peaks_done=n, t_end=19.5 if complete else 3.5 + 2 * n + 0.4,
                peak_posterior_mm=pp, changes_mm=[step] * (n - 1), last_ratio=None, route='general insertion (rN)',
                max_inplane_mm=max([inplane if over_at else pk_base] + [pk_base]), peaks_inplane=pk)


LB_OFF = mutant("        elif any(x.get('over_limit_peaks') for x in recs.values()):", "        elif False:")


def prop_stopped_series_peak(src, root, inplane, dt_state, in_small):
    """A stopped series: a computed peak above 1.0 mm (production or small-step run) proves the fail; otherwise the series stays not computable."""
    put_run(root, 'physio_rot_split2', 'p036_gpu3', PRM, sus=0.10, wins=GOOD()); put_friction(root, {'p036': 'pass'})
    if in_small: put_cycles_raw(root, {'p036': series(0, False)}, {'p036': series(2, False, inplane=inplane, dt_state=dt_state, over_at=(1, 'extension'))})
    else: put_cycles_raw(root, {'p036': series(3, False, inplane=inplane, dt_state=dt_state, over_at=(1, 'flexion'))})
    c = run_collect_split(root, src)['p036']
    want = ('fail', 'DESIGN/cyclic-displacement-limit-lowerbound') if inplane > 1.0 and abs(dt_state) <= 0.05 else ('open', '[數值]/cycles-not-computable')
    assert (c['verdict'], c['class']) == want, f'stopped series, peak {inplane} mm at +{dt_state} s ({"small-step" if in_small else "production"}): {c["verdict"]} {c["class"]}, rule gives {want}'


@pytest.mark.fe('FE-802')
@given(inplane=st.one_of(st.floats(0.0, 4.0, allow_nan=False), st.sampled_from([1.0, 1.0000001])), dt_state=st.sampled_from([0.0, 0.01, 0.05, 0.2]), in_small=st.booleans())
@settings(max_examples=25)
def test_stopped_series_with_a_computed_peak_over_1mm_fails(tmp_path, inplane, dt_state, in_small):
    with Box(tmp_path) as root: prop_stopped_series_peak(SRC, root, inplane, dt_state, in_small)


@pytest.mark.fe('FE-802')
def test_stopped_series_property_catches_the_original_bug(tmp_path):
    with Box(tmp_path) as root: assert_catches(prop_stopped_series_peak, LB_OFF, root, 1.36, 0.0, False)
    with Box(tmp_path) as root: assert_catches(prop_stopped_series_peak, LB_OFF, root, 1.74, 0.0, True)


AGREE_OFF = mutant("agree=bool(k >= CYC_AGREE_MIN and max(dv) <= CYC_AGREE_U and len(di) >= CYC_AGREE_MIN and max(di) <= CYC_AGREE_U))", "agree=True)")
POSTERIOR_ONLY = mutant("agree=bool(k >= CYC_AGREE_MIN and max(dv) <= CYC_AGREE_U and len(di) >= CYC_AGREE_MIN and max(di) <= CYC_AGREE_U))",
                        "agree=bool(k >= CYC_AGREE_MIN and max(dv) <= CYC_AGREE_U))")   # FE-803 twin: the FE-802 agreement (extension posterior only)
CONFIRM_OFF = mutant("        elif ok8 and all((recs[q].get('small_step') or {}).get('agree') and not recs[q].get('confirmed_by_replicate') for q in ok8):", "        elif False:")   # FE-803 twin: a replaced record passes
LB_NOT_POOLED = mutant("        elif any(x.get('over_limit_peaks') for x in recs.values()):", "        elif not ok8 and any(x.get('over_limit_peaks') for x in recs.values()):")   # FE-803 twin


def prop_small_step_replaces(src, root, diff, n_common, diff_in=0.0, confirmed=None):
    """A complete small-step series replaces a stopped production series only when every common peak agrees within U (extension posterior
    and any-direction translation, at least 2 of each); a replaced in-limit record does not pass: [數值]/cycles-pass-not-confirmed (FE-803)."""
    put_run(root, 'physio_rot_split2', 'p036_gpu3', PRM, sus=0.10, wins=GOOD()); put_friction(root, {'p036': 'pass'})
    prod, small = series(n_common, False, base=0.5 + diff, pk_base=round(0.3 + diff_in, 4)), series(8, True)
    put_cycles_raw(root, {'p036': prod}, {'p036': small})
    if confirmed is not None:   # CYC8DTR read-out (ops/cyc8dtr_read.py): confirmed only for the verdict 通過
        json.dump(dict(designs={'p036': dict(confirmed=confirmed, verdict='通過' if confirmed else '不通過')}), open(os.path.join(root, 'evo', 'results', 'method', 'e10', 'cyc8dtr.json'), 'w'))
    c = run_collect_split(root, src)['p036']
    d = max(abs(a - b) for a, b in zip(prod['peak_posterior_mm'], small['peak_posterior_mm']))   # the difference as stored (4 decimals)
    di = abs(round(0.3 + diff_in, 4) - 0.3)
    agree = n_common >= 2 and d <= 0.031 and di <= 0.031
    want = (('pass', 'PASS') if confirmed else ('open', '[數值]/cycles-pass-not-confirmed')) if agree else ('open', '[數值]/cycles-not-computable')
    assert (c['verdict'], c['class']) == want, f'small-step series, {n_common} common peaks, difference {diff} / {diff_in} mm: {c["verdict"]} {c["class"]}, rule gives {want}'
    if want[1] != '[數值]/cycles-not-computable': assert c['cycles_8']['source'].startswith('CYC8DT') and c['cycles_8']['small_step']['agree'], c['cycles_8']


@pytest.mark.fe('FE-802')
@pytest.mark.fe('FE-803')
@given(diff=st.one_of(st.floats(0.0, 0.2, allow_nan=False), st.sampled_from([0.031, 0.0311])), n_common=st.sampled_from([1, 2, 7]),
       diff_in=st.one_of(st.just(0.0), st.floats(0.0, 0.2, allow_nan=False), st.sampled_from([0.031, 0.0311])), confirmed=st.sampled_from([None, False, True]))
@settings(max_examples=40)
def test_complete_small_step_series_replaces_only_when_it_agrees(tmp_path, diff, n_common, diff_in, confirmed):
    with Box(tmp_path) as root: prop_small_step_replaces(SRC, root, diff, n_common, diff_in, confirmed)


@pytest.mark.fe('FE-802')
def test_small_step_property_catches_the_original_bug(tmp_path):
    with Box(tmp_path) as root: assert_catches(prop_small_step_replaces, AGREE_OFF, root, 0.12, 7)


@pytest.mark.fe('FE-803')
def test_small_step_property_catches_the_fe802_bugs(tmp_path):
    with Box(tmp_path) as root: assert_catches(prop_small_step_replaces, CONFIRM_OFF, root, 0.013, 7)          # p094: replaced record passed
    with Box(tmp_path) as root: assert_catches(prop_small_step_replaces, POSTERIOR_ONLY, root, 0.0, 7, 0.08)   # flexion / any-direction not compared
    with Box(tmp_path) as root: assert_catches(prop_small_step_replaces, CONFIRM_OFF, root, 0.013, 7, 0.0, False)   # a failed replicate does not confirm


def prop_pooled_over_limit(src, root, inplane):
    """Two identical designs (pooled): one complete in-limit series, one stopped series with a computed peak; a peak above 1.0 mm fails both."""
    for q, g in (('p036', 'p036_gpu3'), ('p037', 'p037_gpu5')): put_run(root, 'physio_rot_split2', g, PRM, sus=0.10, wins=GOOD())
    put_friction(root, {'p036': 'pass', 'p037': 'pass'})
    put_cycles_raw(root, {'p036': series(8, True), 'p037': series(3, False, inplane=inplane, over_at=(1, 'flexion'))})
    comp = run_collect_split(root, src)
    assert comp['p036'].get('duplicates') == ['p037'], f'sandbox did not pool the pair: {comp["p036"].get("duplicates")}'
    want = ('fail', 'DESIGN/cyclic-displacement-limit-lowerbound') if inplane > 1.0 else ('pass', 'PASS')
    for q in ('p036', 'p037'):
        assert (comp[q]['verdict'], comp[q]['class']) == want, f'{q}: pooled stopped peak {inplane} mm: {comp[q]["verdict"]} {comp[q]["class"]}, rule gives {want}'


@pytest.mark.fe('FE-803')
@given(inplane=st.one_of(st.floats(0.0, 3.0, allow_nan=False), st.sampled_from([1.0, 1.0000001])))
@settings(max_examples=15)
def test_pooled_stopped_peak_over_1mm_fails_the_group(tmp_path, inplane):
    with Box(tmp_path) as root: prop_pooled_over_limit(SRC, root, inplane)


@pytest.mark.fe('FE-803')
def test_pooled_property_catches_the_fe802_bug(tmp_path):
    with Box(tmp_path) as root: assert_catches(prop_pooled_over_limit, LB_NOT_POOLED, root, 1.3)


# ---- audit 2026-12-14c (D-20261214-37, test gaps) -------------------------------------------------------------------------------------
REPLICATE_OFF = mutant("    if not r['complete']: lb += over_limit_peaks(cyc8dtr.get(q), 'CYC8DTR')", "    pass")   # twin: replicate peaks ignored


def put_replicate(root, design, peaks, confirmed=False):
    json.dump(dict(designs={design: dict(confirmed=confirmed, verdict='通過' if confirmed else '不通過', peaks_inplane=peaks)}),
              open(os.path.join(root, 'evo', 'results', 'method', 'e10', 'cyc8dtr.json'), 'w'))


def prop_replicate_peak(src, root, inplane):
    """A computed peak of the CYC8DTR replicate above 1.0 mm fails the design (pre-registration: FE-802 rule); otherwise it stays not confirmed."""
    put_run(root, 'physio_rot_split2', 'p036_gpu3', PRM, sus=0.10, wins=GOOD()); put_friction(root, {'p036': 'pass'})
    put_cycles_raw(root, {'p036': series(7, False)}, {'p036': series(8, True)})
    put_replicate(root, 'p036', series(5, False, inplane=inplane, over_at=(4, 'flexion'))['peaks_inplane'])
    c = run_collect_split(root, src)['p036']
    want = ('fail', 'DESIGN/cyclic-displacement-limit-lowerbound') if inplane > 1.0 else ('open', '[數值]/cycles-pass-not-confirmed')
    assert (c['verdict'], c['class']) == want, f'replicate peak {inplane} mm: {c["verdict"]} {c["class"]}, rule gives {want}'


@pytest.mark.fe('FE-803')
@given(inplane=st.one_of(st.floats(0.0, 3.0, allow_nan=False), st.sampled_from([1.0, 1.0000001])))
@settings(max_examples=15)
def test_replicate_peak_over_1mm_fails(tmp_path, inplane):
    with Box(tmp_path) as root: prop_replicate_peak(SRC, root, inplane)


@pytest.mark.fe('FE-803')
def test_replicate_property_catches_the_missing_path(tmp_path):
    with Box(tmp_path) as root: assert_catches(prop_replicate_peak, REPLICATE_OFF, root, 1.4)


def test_pooled_native_complete_and_unconfirmed_replacement_pass(tmp_path):
    """A pooled group with one native complete in-limit series and one unconfirmed small-step replacement passes on the native series."""
    with Box(tmp_path) as root:
        for g in ('p036_gpu3', 'p037_gpu5'): put_run(root, 'physio_rot_split2', g, PRM, sus=0.10, wins=GOOD())
        put_friction(root, {'p036': 'pass', 'p037': 'pass'})
        put_cycles_raw(root, {'p036': series(8, True), 'p037': series(7, False)}, {'p037': series(8, True)})
        comp = run_collect_split(root, SRC)
        for q in ('p036', 'p037'): assert (comp[q]['verdict'], comp[q]['class']) == ('pass', 'PASS'), (q, comp[q]['verdict'], comp[q]['class'])


def test_computed_fail_wins_over_a_missing_field(tmp_path):
    """A complete record without max_inplane_mm plus a pooled stopped record with a computed peak over 1.0 mm: the group fails (computed
    evidence first); without the over-limit peak it stays open (no pass by absence)."""
    for over, want in ((1.3, ('fail', 'DESIGN/cyclic-displacement-limit-lowerbound')), (0.5, ('open', '[觀測]/cycles-displacement-not-read'))):
        with Box(tmp_path) as root:
            for g in ('p036_gpu3', 'p037_gpu5'): put_run(root, 'physio_rot_split2', g, PRM, sus=0.10, wins=GOOD())
            put_friction(root, {'p036': 'pass', 'p037': 'pass'})
            full = series(8, True); full['max_inplane_mm'] = None
            put_cycles_raw(root, {'p036': full, 'p037': series(3, False, inplane=over, over_at=(1, 'flexion'))})
            comp = run_collect_split(root, SRC)
            for q in ('p036', 'p037'): assert (comp[q]['verdict'], comp[q]['class']) == want, (over, q, comp[q]['verdict'], comp[q]['class'])


# ---- NUMSTAB (pre-registration biocage-evo results/method/fric/NUMSTAB_PREREGISTRATION.md, verdict 不通過 read 2026-12-17) ----------------
NUMSTAB_OFF = mutant("    if c['verdict'] == 'pass' and p in lists['both'] and p in numstab_unstable and not use_g8:", "    if False:")   # twin: the NUMSTAB result is ignored


def prop_numstab(src, root, stable, gate2_ok):
    """A PASS design whose same-input replicate was not stable (numstab.json design_stable false, gate 2 passed) leaves the pass list:
    [數值]/pass-not-reproduced (open). Stable, absent, or a read-out whose gate 2 failed (verdict 算不出) leave the PASS unchanged."""
    put_run(root, 'physio_rot_split2', 'p036_gpu3', PRM, sus=0.10, wins=GOOD()); put_friction(root, {'p036': 'pass'}); put_cycles(root, {'p036': 'steady'})
    if stable is not None:
        json.dump(dict(gate2_ok=gate2_ok, design_stable={'p036': stable}, windows=[], cycles=[dict(design='p036', max_abs_d_peak=0.0320, ok=stable)]),
                  open(os.path.join(root, 'evo', 'results', 'method', 'fric', 'numstab.json'), 'w'))
    c = run_collect_split(root, src)['p036']
    want = ('open', '[數值]/pass-not-reproduced') if stable is False and gate2_ok else ('pass', 'PASS')
    assert (c['verdict'], c['class']) == want, f'NUMSTAB stable={stable} gate2_ok={gate2_ok}: {c["verdict"]} {c["class"]}, rule gives {want}'


@given(stable=st.sampled_from([None, True, False]), gate2_ok=st.booleans())
@settings(max_examples=8)
def test_pass_not_reproduced_leaves_the_pass_list(tmp_path, stable, gate2_ok):
    with Box(tmp_path) as root: prop_numstab(SRC, root, stable, gate2_ok)


def test_numstab_property_catches_the_missing_rule(tmp_path):
    with Box(tmp_path) as root: assert_catches(prop_numstab, NUMSTAB_OFF, root, False, True)


# ---- CYC8P036 (pre-registration biocage-evo results/method/e10/CYC8P036_PREREGISTRATION.md, written 2026-12-17 before the runs) -------------
FIX_OFF = mutant("        elif fx.get('confirmed') and ra.get('state') in ('steady', 'settling') and ra.get('max_inplane_mm') is not None and ra['max_inplane_mm'] <= CYC_INPLANE_LIMIT:",
                 "        elif False:")   # twin: a confirmed fix step is ignored (the design stays open)
FIX_LOOSE = mutant("        if over: move(", "        if False: move(")   # twin: a computed small-step peak over 1.0 mm is ignored


def prop_fix_step(src, root, confirmed, state_a, max_a, over):
    """A NUMSTAB-unstable PASS design with a CYC8P036 read-out: confirmed and run A steady / settling with every peak <= 1.0 mm -> PASS
    (8-cycle record run A); confirmed and run A ratcheting -> DESIGN/cyclic-ratcheting; a computed peak of either run over 1.0 mm ->
    DESIGN/cyclic-displacement-limit-lowerbound; otherwise [數值]/pass-not-reproduced (open)."""
    put_run(root, 'physio_rot_split2', 'p036_gpu3', PRM, sus=0.10, wins=GOOD()); put_friction(root, {'p036': 'pass'}); put_cycles(root, {'p036': 'steady'})
    d = os.path.join(root, 'evo', 'results', 'method'); os.makedirs(os.path.join(d, 'e10'), exist_ok=True)
    json.dump(dict(gate2_ok=True, design_stable={'p036': False}, windows=[], cycles=[dict(design='p036', max_abs_d_peak=0.0320, ok=False)]), open(os.path.join(d, 'fric', 'numstab.json'), 'w'))
    pk = series(8, True, inplane=over if over else 0.6, over_at=(3, 'extension') if over else None)['peaks_inplane']
    json.dump(dict(runs={'A': dict(state=state_a, max_inplane_mm=max_a, peak_posterior_mm=[0.6] * 8)},
                   designs={'p036': dict(confirmed=confirmed, verdict='通過' if confirmed else '不通過', record='pilot_cyc8m03rNdt/p036 (run A)', peaks_inplane=pk)}),
              open(os.path.join(d, 'e10', 'cyc8p036.json'), 'w'))
    c = run_collect_split(root, src)['p036']
    if over and over > 1.0: want = ('fail', 'DESIGN/cyclic-displacement-limit-lowerbound')
    elif confirmed and state_a == 'ratcheting': want = ('fail', 'DESIGN/cyclic-ratcheting')
    elif confirmed and state_a in ('steady', 'settling') and max_a is not None and max_a <= 1.0: want = ('pass', 'PASS')
    else: want = ('open', '[數值]/pass-not-reproduced')
    assert (c['verdict'], c['class']) == want, f'fix step confirmed={confirmed} A {state_a} {max_a} over {over}: {c["verdict"]} {c["class"]}, rule gives {want}'
    if want == ('pass', 'PASS'): assert c.get('cycles_8_fix', {}).get('state') == state_a, c.get('cycles_8_fix')


@given(confirmed=st.booleans(), state_a=st.sampled_from(['steady', 'settling', 'ratcheting', None]),
       max_a=st.one_of(st.none(), st.floats(0.3, 1.5, allow_nan=False), st.sampled_from([1.0, 1.0000001])), over=st.one_of(st.none(), st.sampled_from([0.9, 1.0, 1.2])))
@settings(max_examples=30)
def test_numstab_fix_step_rule(tmp_path, confirmed, state_a, max_a, over):
    with Box(tmp_path) as root: prop_fix_step(SRC, root, confirmed, state_a, max_a, over)


def test_fix_step_property_catches_its_twins(tmp_path):
    with Box(tmp_path) as root: assert_catches(prop_fix_step, FIX_OFF, root, True, 'steady', 0.64, None)
    with Box(tmp_path) as root: assert_catches(prop_fix_step, FIX_LOOSE, root, False, 'steady', 0.64, 1.2)


# ---- CYC8G (pre-registration biocage-evo results/method/e10/CYC8G_PREREGISTRATION.md, PI pending item 68 b, written 2026-12-18 before any run) ----
G8_OFF = mutant("    gq8 = [q for q in dup.get(p, [p]) if q in cyc8g] if g56_switched(p) else []; use_g8 = bool(gq8)",
                "    gq8 = []; use_g8 = False")   # twin: the process-G 8-cycle verdict is ignored (the production-parent record keeps deciding)
G8_ONE_FILE = mutant("for _f8 in ('cyc8g.json', 'cyc8g2.json', 'cyc8g3.json'):", "for _f8 in ('cyc8g.json',):")   # twin: the CYC8G2 (p066, p146) and CYC8G3 (p131) read-outs are ignored
G8_WANT = {'通過': ('pass', 'PASS'), '算不出': ('open', '[數值]/cycles-not-computable'), '持續累積': ('fail', 'DESIGN/cyclic-ratcheting'),
           '超過位移限值': ('fail', 'DESIGN/cyclic-displacement-limit'), '超過位移限值（下界）': ('fail', 'DESIGN/cyclic-displacement-limit-lowerbound'),
           '不重現': ('open', '[數值]/pass-not-reproduced'), '位移未讀': ('open', '[觀測]/cycles-displacement-not-read')}


def prop_cyc8g(src, root, verdict, switched, gate2_ok, prod_state, fname='cyc8g.json'):
    """A G56-switched design (a friction window carries g56) with a CYC8G verdict (gate 2 passed, verdict not 無法判定) takes the class of that
    verdict whatever its production-parent 8-cycle record says; a design that is not switched, a read-out whose gate 2 failed, or 無法判定
    leave the production-parent rules in charge."""
    put_run(root, 'physio_rot_split2', 'p094_gpu3', PRM, sus=0.10, wins=GOOD()); put_friction(root, {'p094': 'pass'}); put_cycles(root, {'p094': prod_state})
    d = os.path.join(root, 'evo', 'results', 'method'); f = os.path.join(d, 'fric', 'verdicts.json'); v = json.load(open(f))
    if switched: v['p094']['windows'] = {w: dict(set='pilot_g56Gr', g56=dict(source='pilot_g56Gr/p094')) for w in ('flexion', 'extension')}
    json.dump(v, open(f, 'w')); os.makedirs(os.path.join(d, 'e10'), exist_ok=True)
    json.dump(dict(gate2=dict(ok=gate2_ok), designs={'p094': dict(verdict=verdict, confirmed=verdict == '通過', why=[], record='pilot_cyc8g56GNdt/p094 (run A)',
                                                                   runs=dict(A=dict(state='steady', max_inplane_mm=0.6, peak_posterior_mm=[0.6] * 8)))}),
              open(os.path.join(d, 'e10', fname), 'w'))
    c = run_collect_split(root, src)['p094']
    want = G8_WANT[verdict] if (switched and gate2_ok and verdict not in ('無法判定', '作廢')) else WANT[prod_state]
    assert (c['verdict'], c['class']) == want, f'CYC8G {verdict} switched={switched} gate2={gate2_ok} production {prod_state}: {c["verdict"]} {c["class"]}, rule gives {want}'
    if want != WANT[prod_state] or (switched and gate2_ok and verdict not in ('無法判定', '作廢')): assert c.get('cycles_8_G', {}).get('verdict') == verdict, c.get('cycles_8_G')


@given(verdict=st.sampled_from(sorted(G8_WANT) + ['無法判定', '作廢']), switched=st.booleans(), gate2_ok=st.booleans(), prod_state=st.sampled_from(['steady', 'ratcheting']),
       fname=st.sampled_from(['cyc8g.json', 'cyc8g2.json', 'cyc8g3.json']))
@settings(max_examples=40)
def test_process_g_cycles_decide_switched_designs(tmp_path, verdict, switched, gate2_ok, prod_state, fname):
    """cyc8g2.json = CYC8G2 (PI pending item 69 甲: p066, p146, same method; each read-out file carries its own gate 2)."""
    with Box(tmp_path) as root: prop_cyc8g(SRC, root, verdict, switched, gate2_ok, prod_state, fname)


def test_cyc8g_property_catches_the_missing_rule(tmp_path):
    with Box(tmp_path) as root: assert_catches(prop_cyc8g, G8_OFF, root, '持續累積', True, True, 'steady')
    with Box(tmp_path) as root: assert_catches(prop_cyc8g, G8_ONE_FILE, root, '持續累積', True, True, 'steady', 'cyc8g2.json')
    with Box(tmp_path) as root: assert_catches(prop_cyc8g, G8_ONE_FILE, root, '持續累積', True, True, 'steady', 'cyc8g3.json')


@pytest.mark.fe('FE-799')
def test_merged_cycle_check_reads_the_process_g_record():
    """QA D-20261221-6: a class that disagrees with its process-G 8-cycle record (cycles_8_G) is reported; a class that agrees is not."""
    g = dict(verdict='持續累積', state='ratcheting', max_inplane_mm=0.92)
    assert check_cycles({'p066': {'class': 'PASS', 'cycles_8_G': g}}), 'a PASS over a ratcheting process-G record went unreported'
    assert not check_cycles({'p066': {'class': 'DESIGN/cyclic-ratcheting', 'cycles_8_G': g, 'cycles_8': dict(complete=False)}})
    assert check_cycles({'p146': {'class': 'DESIGN/cyclic-displacement-limit-lowerbound', 'cycles_8_G': dict(verdict='超過位移限值（下界）', max_inplane_mm=0.9)}})


# ---- F13 step 1 (2026-12-22): an unstable tied window does not keep a design open when the real-friction 8 cycles already prove the fail ------
# PI rule 2026-12-14 (designs that fail need no convergence fix). The rule text lives in human_study/al_v2/gap_1208/cyc8g_stage2/apply_unstable_cycle_rule.py
# until it is applied to the live collect_split.py with the CYC8G stage-2 chain run; from then on SRC itself carries it (marker 'F13 step 1').
import runpy
from _harness import P
_RULE = runpy.run_path(os.path.join(P, 'human_study', 'al_v2', 'gap_1208', 'cyc8g_stage2', 'apply_unstable_cycle_rule.py'))
assert _RULE['MARK'] in SRC, 'the F13 step 1 rule (live since 2026-12-23) is missing from collect_split.py'
UNST_SRC = SRC
_UNST_IF = "    if c['class'] == '[數值]/unstable-window' and not g56_switched(p) and any(x.get('over_limit_peaks') for x in recs.values()):"
assert UNST_SRC.count(_UNST_IF) == 1, 'the F13 step 1 rule changed its text: rewrite these twins'
UNST_OFF = UNST_SRC.replace(_UNST_IF, "    if False:")                                                # twin: the rule is missing (state before 2026-12-22)
UNST_ANY_PARENT = UNST_SRC.replace(_UNST_IF, _UNST_IF.replace(" and not g56_switched(p)", ""))         # twin: a superseded production-parent record fails a switched design
UNST_ANY_CLASS = UNST_SRC.replace(_UNST_IF, _UNST_IF.replace("c['class'] == '[數值]/unstable-window' and ", ""))   # twin: the rule reaches designs it was not written for


def _unstable_tree(root, wins, friction, switched, inplane, dt_state):
    put_run(root, 'physio_rot_split2', 'p121_gpu3', PRM, sus=0.10, wins=wins); put_friction(root, {'p121': friction})
    if switched:
        f = os.path.join(root, 'evo', 'results', 'method', 'fric', 'verdicts.json'); v = json.load(open(f))
        v['p121']['windows'] = {w: dict(set='pilot_g56Gr', g56=dict(source='pilot_g56Gr/p121')) for w in ('flexion', 'extension')}; json.dump(v, open(f, 'w'))
    put_cycles_raw(root, {'p121': series(3, False, inplane=inplane, dt_state=dt_state, over_at=(0, 'flexion'))})


def prop_unstable_window_cycle_peak(src, root, unstable, inplane, dt_state, switched, friction='pass'):
    """A design whose tied extension window is unstable. Its stopped 8-cycle series (own insertion process) has one peak of `inplane` mm computed
    `dt_state` s from the nominal peak time. Above 1.0 mm and computed (within 0.05 s), not G56-switched: DESIGN/cyclic-displacement-limit-lowerbound.
    Otherwise the design stays [數值]/unstable-window (the p131 case: all computed peaks within the limit). With every tied window stable
    (unstable False) the rule does not act: the class is the one the source without the rule gives on the same tree.
    A design without a friction record cannot be G56-switched (the switch is a field of that record)."""
    switched = switched and friction is not None
    wins = GOOD()
    if unstable: wins['extension'] = dict(reached=False, peak=0.4, n_invalid=2, monotonic=False, complete=False)
    _unstable_tree(root, wins, friction, switched, inplane, dt_state)
    c = run_collect_split(root, src)['p121']
    if not unstable:
        with Box(os.path.dirname(root)) as r2:
            _unstable_tree(r2, GOOD(), friction, switched, inplane, dt_state); b = run_collect_split(r2, UNST_OFF)['p121']
        assert (c['verdict'], c['class']) == (b['verdict'], b['class']), f'all tied windows stable: {c["verdict"]} {c["class"]}, the source without the rule gives {b["verdict"]} {b["class"]}'
        return
    over = inplane > 1.0 and abs(dt_state) <= 0.05
    want = ('fail', 'DESIGN/cyclic-displacement-limit-lowerbound') if over and not switched else ('open', '[數值]/unstable-window')
    assert (c['verdict'], c['class']) == want, f'unstable tied window, 8-cycle peak {inplane} mm at +{dt_state} s, switched={switched}: {c["verdict"]} {c["class"]}, rule gives {want}'
    if want[0] == 'fail': assert '1.0' in c['reason'] and 'CYC8M03' in c['reason'], c['reason']


@given(unstable=st.booleans(), inplane=st.one_of(st.floats(0.0, 4.0, allow_nan=False), st.sampled_from([1.0, 1.0000001, 1.17, 0.81])),
       dt_state=st.sampled_from([0.0, 0.05, 0.2]), switched=st.booleans(), friction=st.sampled_from(['pass', 'fail', 'grey', 'open', None]))
@settings(max_examples=40)
def test_unstable_tied_window_with_a_computed_cycle_peak_over_1mm_fails(tmp_path, unstable, inplane, dt_state, switched, friction):
    with Box(tmp_path) as root: prop_unstable_window_cycle_peak(UNST_SRC, root, unstable, inplane, dt_state, switched, friction)


def test_unstable_window_cycle_property_catches_its_twins(tmp_path):
    with Box(tmp_path) as root: assert_catches(prop_unstable_window_cycle_peak, UNST_OFF, root, True, 1.17, 0.0, False)          # p121 today
    with Box(tmp_path) as root: assert_catches(prop_unstable_window_cycle_peak, UNST_ANY_PARENT, root, True, 1.17, 0.0, True)    # a switched design
    with Box(tmp_path) as root: prop_unstable_window_cycle_peak(UNST_SRC, root, True, 0.81, 0.0, False)                           # p131 today: stays open
    with Box(tmp_path) as root: assert_catches(prop_unstable_window_cycle_peak, UNST_ANY_CLASS, root, False, 1.17, 0.0, False, 'fail')   # a friction fail keeps its own class
