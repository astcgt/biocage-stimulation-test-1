"""ARDIAG (bounded diagnosis of the axial-rotation ramp window): rule of the read program and deck gate of the build program
(../biocage-evo/ops/ardiag_read.py, ../biocage-evo/ops/ardiag_build.py; pre-registration ../biocage-evo/results/method/fric/ARDIAG_PREREGISTRATION.md).

Standing rules behind these properties (pre-registration of 2026-12-24, pending item 94 option A)
  - a trial is 'resolved' only when the hold was reached AND the unchanged read program gave 'onset' or 'no_onset_to_end' AND the window is valid
    (no dropped stiffness entry, stick-memory evidence line);
  - 'stalled_before_hold' needs the evidence of a stall: no hold, an end by the solver's own error or by the watchdog, no time cap (amendment 2);
  - a step that was cut by a time cap, cut from outside, interrupted, refused, or invalid gives NO answer about the change: its state never counts
    towards 不通過 (amendment 2 before any run, QA D-20261224-30 and D-20261224-31);
  - study verdict: 通過 = at least one resolved trial; 不通過 = A, B and C all 'stalled_before_hold' or 'insertion_failed'; anything else 無法判定;
  - the built deck must be the stored deck with exactly the registered change of the facet joint, nothing else.

How the production code is reached
  The pure functions are taken from the production files by name. Nothing is read from the run folders and nothing is written.
"""
import os, re
import xml.etree.ElementTree as ET
from hypothesis import given, settings, strategies as st
from _harness import E, extract

RD = os.path.join(E, 'ops', 'ardiag_read.py'); BD = os.path.join(E, 'ops', 'ardiag_build.py')
TR = ('A', 'B', 'C')
rd = extract(RD, ['insertion_state', 'trial_state', 'study_verdict'], inject=dict(TRIALS=TR))
FCC = re.compile(r'<contact [^>]*name="C34_[LR]_FC"[^>]*>.*?</contact>', re.S)
FCM = re.compile(r'<material id="\d+" name="FC"[^>]*>.*?</material>', re.S)
bd = extract(BD, ['facet_parts', 'deck_gate'], inject=dict(re=re, ET=ET, FCC=FCC, FCM=FCM))
PEN = {'laugon': 0, 'two_pass': 0}
CHG = {'A': dict(facet_contact=PEN), 'B': dict(facet_E=30.0), 'C': dict(facet_contact=PEN, facet_E=30.0)}
STATES = ('resolved', 'hold_reached_unresolved', 'stalled_before_hold', 'cut_before_hold', 'interrupted', 'invalid_window', 'no_output', 'insertion_failed', 'insertion_capped', 'not_run')
FAIL = ('stalled_before_hold', 'insertion_failed')
STATUS = ('onset', 'no_onset_to_end', 'stopped_unresolved', 'not_computable_ramp', 'running')


def test_patterns_are_the_production_patterns():
    s = open(BD).read()
    assert FCC.pattern in s and FCM.pattern in s
    assert "TRIALS = {'A': dict(facet_contact=PEN), 'B': dict(facet_E=30.0), 'C': dict(facet_contact=PEN, facet_E=30.0)}" in s
    assert "PEN = {'laugon': 0, 'two_pass': 0}" in s and "TRIALS = ('A', 'B', 'C')" in open(RD).read()


B = st.booleans()
INS = st.fixed_dictionaries(dict(started=B, capped=B, end_record=B, reached=B, error_end=B))
WIN = st.fixed_dictionaries(dict(started=B, end_record=B, time_cap=B, interrupted_mark=B, drops=st.sampled_from([0, 0, 0, 2]), stick_memory=st.sampled_from([True, True, True, False])))
ROW = st.one_of(st.none(), st.fixed_dictionaries(dict(hold_reached=B, status=st.sampled_from(STATUS), ended=st.sampled_from(['NORMAL', 'ERROR', 'STOPPED', 'running or not started']), watchdog=B)))


@settings(max_examples=600, deadline=None)
@given(ROW, INS, WIN)
def test_trial_state(row, ins, win):
    s = rd.trial_state(row, ins, win)
    assert s in STATES
    if ins['capped']: assert s == 'insertion_capped'
    elif not ins['started']: assert s == 'not_run'
    if s == 'insertion_failed': assert ins['started'] and ins['end_record'] and ins['error_end'] and not ins['reached'] and not ins['capped']
    if s == 'stalled_before_hold':          # every piece of evidence of a real stall is there
        assert ins['started'] and ins['reached'] and win['started'] and win['end_record'] and not win['time_cap'] and not win['interrupted_mark']
        assert row is not None and not row['hold_reached'] and row['status'] != 'running' and (row['ended'] == 'ERROR' or row['watchdog'])
        assert not win['drops'] and win['stick_memory']
    if s == 'resolved':
        assert ins['reached'] and win['started'] and row['hold_reached'] and row['status'] in ('onset', 'no_onset_to_end') and not win['drops'] and win['stick_memory']
        assert not win['interrupted_mark'] and (win['end_record'] or win['time_cap'])
    # a step cut from outside never reads as a failure of the change
    if ins['started'] and not ins['capped'] and not ins['reached'] and not (ins['end_record'] and ins['error_end']): assert s == 'interrupted'
    if win['time_cap'] or win['interrupted_mark'] or (row is not None and row['status'] == 'running'): assert s not in FAIL or s == 'insertion_failed'


@settings(max_examples=300, deadline=None)
@given(st.dictionaries(st.sampled_from(TR), st.sampled_from(STATES)))
def test_study_verdict(states):
    v = rd.study_verdict(states); s = [states.get(t, 'not_run') for t in TR]
    assert v in ('通過', '不通過', '無法判定')
    assert (v == '通過') == ('resolved' in s)
    assert (v == '不通過') == all(x in FAIL for x in s)
    if any(x not in FAIL for x in s): assert v != '不通過'


def test_limit_at_hold_without_onset_is_not_resolved():
    I = dict(started=True, end_record=True, reached=True); W = dict(started=True, end_record=True, drops=0, stick_memory=True)
    assert rd.trial_state(dict(hold_reached=True, status='stopped_unresolved', mu_limit='above 0.3', ended='ERROR'), I, W) == 'hold_reached_unresolved'


def test_the_two_audit_cases_are_not_failures():
    I = dict(started=True, end_record=True, reached=True); W = dict(started=True, end_record=True, drops=0, stick_memory=True)
    stall = dict(hold_reached=False, status='not_computable_ramp', ended='ERROR', watchdog=True)
    running = dict(hold_reached=False, status='running', ended='running or not started', watchdog=False)
    cut = dict(hold_reached=False, status='not_computable_ramp', ended='STOPPED', watchdog=False)
    a = rd.trial_state(stall, I, W); b = rd.trial_state(None, dict(started=True, end_record=False, reached=False), {}); c = rd.trial_state(running, I, dict(W, end_record=False, interrupted_mark=True))
    assert (a, b, c) == ('stalled_before_hold', 'interrupted', 'interrupted') and rd.study_verdict(dict(A=a, B=b, C=c)) == '無法判定'          # QA D-20261224-30
    d = rd.trial_state(cut, I, dict(started=True, time_cap=True, drops=0, stick_memory=True))
    assert d == 'cut_before_hold' and rd.study_verdict(dict(A=d, B=d, C=a)) == '無法判定'                                                    # QA D-20261224-31


def con(la, tp, pen=1):
    return ''.join(f'<contact type="sliding-elastic" name="C34_{s}_FC" surface_pair="C34_{s}_FC"> <laugon>{la}</laugon> <two_pass>{tp}</two_pass> '
                   f'<penalty>{pen}</penalty> </contact>' for s in 'LR')


def deck(la, tp, Em, tail='x', pen=1, cage_laugon=0):
    return (f'<m><material id="5" name="FC" type="neo-Hookean"><E>{Em}</E><v>0.3</v></material>{con(la, tp, pen)}'
            f'<contact name="cage_C3"><laugon>{cage_laugon}</laugon></contact>{tail}</m>')


OLD = deck(1, 1, 10)
REG = {'A': (0, 0, 10), 'B': (1, 1, 30), 'C': (0, 0, 30)}


@settings(max_examples=300, deadline=None)
@given(st.sampled_from(TR), st.integers(0, 1), st.integers(0, 1), st.sampled_from([10, 30, 20]), st.sampled_from(['x', 'y']), st.sampled_from([1, 2]), st.integers(0, 1))
def test_deck_gate(T, la, tp, Em, tail, pen, cl):
    err = bd.deck_gate(deck(la, tp, Em, tail, pen, cl), OLD, CHG[T])
    assert (err == []) == ((la, tp, Em) == REG[T] and tail == 'x' and pen == 1 and cl == 0)


def test_deck_gate_needs_both_facet_contacts():
    one = OLD.replace('name="C34_R_FC"', 'name="other"')
    assert bd.deck_gate(one, OLD, CHG['A']) and bd.deck_gate(deck(0, 0, 10), one, CHG['A'])
