"""Compression under real friction as a necessary condition of PASS in the merged verdicts (biocage-evo/ops/collect_split.py; PI pending item 33 (b),
applied 2026-12-13 under the standing authorisation).

Fixed error behind these properties:
  FE-800  the compression limits (sustained 15 %, peak 25 %) were checked on the tied model only. The tied model reads the flexion peak low (71 of 71 windows,
          median 5.1 points). p039 stayed on the pass list with a flexion peak of 28.6 % under real friction (tied read-out 17.5 %).

Rule: a design that passes the tied screening and the friction check stays PASS only when its record in results/method/fric/compression_under_friction.json
says holds = True. holds = False -> DESIGN/compression-under-friction (fail). holds = None (nothing is over a limit and a read-out is missing;
since 2026-12-23 one value over its limit gives False also with a read-out missing, see the tests of holds_of at the end) or no record ->
[觀測]/friction-compression-not-read (open: no pass by absence). Identical designs are pooled: one member that does not hold fails the group; else one
member that holds is enough. The production statements run in the sandbox of test_a4_split_classes.py; the buggy twin is the production
source with the gate switched off.
"""
import json, os
import pytest
from hypothesis import given, settings, strategies as st
from _harness import RES, assert_catches
from test_a4_split_classes import PRM, GOOD, Box, put_run, put_friction, put_cycles, run_collect_split, mutant

GATE_OFF = mutant("        nh = [q for q in grpc if cuf[q].get('holds') is False]\n", "        nh = []; grpc = [p]; cuf = {p: dict(holds=True)}\n")
CLASS = 'DESIGN/compression-under-friction'; NOT_READ = '[觀測]/friction-compression-not-read'


def put_compression(root, table):
    """results/method/fric/compression_under_friction.json: {design: holds} with holds True / False / None."""
    d = os.path.join(root, 'evo', 'results', 'method', 'fric'); os.makedirs(d, exist_ok=True)
    rec = lambda h: dict(holds=h, sustained_fric=0.09, peak_fric=dict(extension=0.20, flexion=0.286 if h is False else 0.21))
    json.dump(dict(designs={p: rec(h) for p, h in table.items()}), open(os.path.join(d, 'compression_under_friction.json'), 'w'))


def prop_compression_gate(src, root, holds):
    """One design that passes every other gate (tied screening, friction check, 8 cycles settling); the friction compression record decides."""
    put_run(root, 'physio_rot_split2', 'p039_gpu3', PRM, sus=0.10, wins=GOOD()); put_friction(root, {'p039': 'pass'}); put_cycles(root, {'p039': 'settling'})
    put_compression(root, {} if holds == 'absent' else {'p039': holds})
    c = run_collect_split(root, src)['p039']; want = {False: ('fail', CLASS), True: ('pass', 'PASS')}.get(holds, ('open', NOT_READ))
    assert (c['verdict'], c['class']) == want, f'compression under friction holds = {holds}: {c["verdict"]} {c["class"]}, rule gives {want}'
    if holds != 'absent': assert c.get('compression_under_friction', {}).get('holds') is holds, f'record not attached: {c.get("compression_under_friction")}'


@pytest.mark.fe('FE-800')
@given(holds=st.sampled_from([True, False, None, 'absent']))
@settings(max_examples=8)
def test_pass_needs_compression_to_hold_under_friction(tmp_path, holds):
    with Box(tmp_path) as root: prop_compression_gate(SRC_NOW(), root, holds)


def SRC_NOW():
    from test_a4_split_classes import SRC
    return SRC


@pytest.mark.fe('FE-800')
def test_compression_gate_property_catches_the_original_bug(tmp_path):
    for holds in (False, None, 'absent'):
        with Box(tmp_path) as root: assert_catches(prop_compression_gate, GATE_OFF, root, holds)


@pytest.mark.fe('FE-800')
def test_identical_designs_fail_together(tmp_path):
    """p082 and p088 are the same design under two ids; only p088 has a friction compression record and it does not hold: both fail."""
    with Box(tmp_path) as root:
        for dd in ('p082_gpu3', 'p088_gpu3'): put_run(root, 'physio_rot_split2', dd, PRM, sus=0.10, wins=GOOD())
        put_friction(root, {'p082': 'pass', 'p088': 'pass'}); put_cycles(root, {'p082': 'settling', 'p088': 'settling'}); put_compression(root, {'p088': False})
        comp = run_collect_split(root)
        assert {comp[p]['class'] for p in ('p082', 'p088')} == {CLASS}, {p: comp[p]['class'] for p in ('p082', 'p088')}


def check_compression(comp, cuf):
    """Problems in comp_by_design_merged.json (empty list = no PASS design fails the compression limits under real friction)."""
    bad = []
    for p, c in comp.items():
        if not isinstance(c, dict): continue
        grp = [q for q in [p] + list(c.get('duplicates') or []) if q in cuf]
        if c.get('class') == 'PASS' and any(cuf[q].get('holds') is False for q in grp): bad.append(f'{p}: PASS, compression under friction does not hold')
        if c.get('class') == 'PASS' and not any(cuf[q].get('holds') is True for q in grp): bad.append(f'{p}: PASS without a holding friction compression record')
        if c.get('class') == CLASS and not any(cuf[q].get('holds') is False for q in grp): bad.append(f'{p}: class {CLASS} without a not-holding record')
    return bad


@pytest.mark.data
@pytest.mark.fe('FE-800')
def test_merged_file_has_no_pass_that_fails_compression_under_friction():
    comp = json.load(open(os.path.join(RES, 'split', 'comp_by_design_merged.json'))); cuf = json.load(open(os.path.join(RES, 'fric', 'compression_under_friction.json')))['designs']
    assert len(cuf) > 50, 'the friction compression record was not found: the check would be empty'
    assert not check_compression(comp, cuf), check_compression(comp, cuf)


def test_merged_file_check_catches_a_wrong_pass():
    cuf = {'p039': dict(holds=False)}
    assert check_compression({'p039': {'class': 'PASS'}}, cuf) and check_compression({'p040': {'class': CLASS}}, cuf)
    assert check_compression({'p040': {'class': 'PASS'}}, cuf)                       # a PASS without any record
    assert not check_compression({'p039': {'class': CLASS}, 'p040': {'class': 'PASS'}}, dict(cuf, p040=dict(holds=True)))


# ---- FE-802 (PI 2026-12-14: a convergence problem of a design that fails anyway needs no fix): an unstable TIED window does not keep a design open
# when its usable real-friction windows already break the compression limits.
UNSTABLE_RULE_OFF = mutant("    elif c['class'] == '[數值]/unstable-window' and any(cuf[q].get('holds') is False and not cuf[q].get('errors') for q in grpc):",
                           "    elif False:")


def prop_unstable_window_with_friction_compression(src, root, holds, read_error):
    wins = GOOD(); wins['extension'] = dict(reached=False, peak=0.27, n_invalid=3, monotonic=False, complete=True)   # unstable tied window
    put_run(root, 'physio_rot_split2', 'p039_gpu3', PRM, sus=0.08, wins=wins); put_friction(root, {'p039': 'pass'}); put_cycles(root, {'p039': 'steady'})
    d = os.path.join(root, 'evo', 'results', 'method', 'fric'); os.makedirs(d, exist_ok=True)
    rec = dict(holds=holds, sustained_fric=0.09, peak_fric=dict(extension=0.20, flexion=0.286 if holds is False else 0.21), errors={'flexion': 'read error'} if read_error else {})
    json.dump(dict(designs={'p039': rec}), open(os.path.join(d, 'compression_under_friction.json'), 'w'))
    c = run_collect_split(root, src)['p039']
    want = ('fail', CLASS) if holds is False and not read_error else ('open', '[數值]/unstable-window')
    assert (c['verdict'], c['class']) == want, f'unstable tied window, friction compression holds {holds}, read error {read_error}: {c["verdict"]} {c["class"]}, rule gives {want}'


@pytest.mark.fe('FE-802')
@given(holds=st.sampled_from([True, False, None]), read_error=st.booleans())
@settings(max_examples=8)
def test_unstable_tied_window_does_not_hide_a_friction_compression_fail(tmp_path, holds, read_error):
    with Box(tmp_path) as root: prop_unstable_window_with_friction_compression(SRC_NOW(), root, holds, read_error)


@pytest.mark.fe('FE-802')
def test_unstable_window_rule_catches_the_original_bug(tmp_path):
    with Box(tmp_path) as root: assert_catches(prop_unstable_window_with_friction_compression, UNSTABLE_RULE_OFF, root, False, False)


# ---- the gate itself (ops/fric_compression.py holds_of; rule of 2026-12-23, ../biocage-evo/results/method/fric/CUFONE_PREREGISTRATION.md, pending
# ---- item 90). The limits are upper limits: one value over its limit decides 'not holding', also when the other window has no read-out.
# ---- Before the rule a missing window gave 'no answer' whatever the available values were (p027: sustained 17.4 %, flexion peak 36.0 %, open).
import sys as _sys
from _harness import E as _E
_sys.path.insert(0, os.path.join(_E, 'ops'))
import fric_compression as FC

SUS_L, PEAK_L = FC.SUS, FC.PEAK
under_s = st.floats(0.0, SUS_L, allow_nan=False); over_s = st.floats(SUS_L, 1.0, allow_nan=False, exclude_min=True)
under_p = st.floats(0.0, PEAK_L, allow_nan=False); over_p = st.floats(PEAK_L, 1.0, allow_nan=False, exclude_min=True)


def old_gate(sustained, peaks):
    """The statement before 2026-12-23 (twin for the catch tests)."""
    pk = [x for x in peaks if x is not None]
    return None if (sustained is None or len(pk) < 2) else bool(sustained <= SUS_L and max(pk) <= PEAK_L)


def test_limits_are_the_registered_ones():
    assert (SUS_L, PEAK_L) == (0.15, 0.25)


@given(s=under_s, a=under_p, b=under_p)
def test_holds_when_everything_is_read_and_within_limits(s, a, b):
    assert FC.holds_of(s, [a, b]) is True


@given(s=st.one_of(st.none(), under_s, over_s), a=over_p, b=st.one_of(st.none(), under_p, over_p))
def test_one_peak_over_its_limit_is_not_holding_whatever_else_is_missing(s, a, b):
    assert FC.holds_of(s, [a, b]) is False and FC.holds_of(s, [b, a]) is False


@given(s=over_s, a=st.one_of(st.none(), under_p), b=st.one_of(st.none(), under_p))
def test_sustained_over_its_limit_is_not_holding_whatever_else_is_missing(s, a, b):
    assert FC.holds_of(s, [a, b]) is False


@given(s=st.one_of(st.none(), under_s), a=st.one_of(st.none(), under_p), b=st.one_of(st.none(), under_p))
def test_nothing_over_a_limit_and_something_missing_is_no_answer(s, a, b):
    missing = s is None or a is None or b is None
    assert FC.holds_of(s, [a, b]) is (None if missing else True)


def test_a_value_equal_to_its_limit_is_not_over():
    assert FC.holds_of(SUS_L, [PEAK_L, PEAK_L]) is True and FC.holds_of(SUS_L, [PEAK_L, None]) is None


def test_a_missing_value_is_not_read_as_zero_and_one_window_is_not_two():
    assert FC.holds_of(None, [0.1, 0.1]) is None and FC.holds_of(0.1, [0.1]) is None and FC.holds_of(0.1, []) is None and FC.holds_of(None, []) is None


def test_the_stored_case_of_p027_and_of_p074():
    assert FC.holds_of(0.1743819635102108, [0.3599898487769399]) is False          # p027: flexion only, both values over
    assert FC.holds_of(0.020360228300280118, [0.02191886657676081, None]) is None    # p074: nothing over, flexion peak missing


def test_new_rule_differs_from_the_old_statement_only_where_a_value_is_over_and_a_read_out_is_missing():
    vals = [None, 0.0, 0.10, SUS_L, 0.16, PEAK_L, 0.26, 0.40]
    for s in vals:
        for a in vals:
            for b in vals:
                new, old = FC.holds_of(s, [a, b]), old_gate(s, [a, b])
                over = (s is not None and s > SUS_L) or any(x is not None and x > PEAK_L for x in (a, b)); missing = s is None or a is None or b is None
                if new is not old: assert over and missing and old is None and new is False, (s, a, b, old, new)
                if over and missing: assert new is False and old is None


def test_the_old_statement_fails_the_new_property():
    assert old_gate(0.1743819635102108, [0.3599898487769399]) is None               # the twin gives no answer where the rule says 'not holding'
