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
The production statements run in the sandbox of test_a4_split_classes.py; the buggy twin is the production source with the gate switched off.
"""
import json, os
import pytest
from hypothesis import given, settings, strategies as st
from _harness import RES, assert_catches
from test_a4_split_classes import SRC, PRM, GOOD, Box, put_run, put_friction, put_cycles, run_collect_split, mutant

WANT = {'steady': ('pass', 'PASS'), 'settling': ('pass', 'PASS'), 'ratcheting': ('fail', 'DESIGN/cyclic-ratcheting'),
        None: ('open', '[數值]/cycles-not-computable'), 'absent': ('open', '[觀測]/cycles-not-run')}
GATE_OFF = mutant("    if c['verdict'] == 'pass' and p in lists['both']:\n        rat = ", "    if False:\n        rat = ")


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


def check_cycles(comp):
    """Problems in comp_by_design_merged.json (empty list = every class agrees with the design's 8-cycle record)."""
    bad = []
    for p, c in comp.items():
        r = c.get('cycles_8') or {}
        if c.get('class') == 'PASS' and not (r.get('complete') and r.get('state') in ('steady', 'settling')): bad.append(f'{p}: PASS with 8-cycle record {r or None}')
        if c.get('class') == 'DESIGN/cyclic-ratcheting' and not (r.get('complete') and r.get('state') == 'ratcheting'): bad.append(f'{p}: ratcheting class, record {r}')
        if c.get('class') == '[數值]/cycles-not-computable' and r.get('complete') is not False: bad.append(f'{p}: not-computable class, record {r}')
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
    assert len(check_cycles(kept)) == 2
    assert not check_cycles({'p036': {'class': 'PASS', 'cycles_8': dict(complete=True, state='steady', max_inplane_mm=0.64)}})
    assert len(check_cycles({'p105': {'class': 'PASS', 'cycles_8': dict(complete=True, state='settling', max_inplane_mm=4.36)}})) == 1


LIMIT_OFF = mutant("        elif ok8 and any(recs[q]['max_inplane_mm'] > CYC_INPLANE_LIMIT for q in ok8):", "        elif False:")
ABSENT_OFF = mutant("        elif ok8 and any(recs[q].get('max_inplane_mm') is None for q in ok8):", "        elif False:")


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
