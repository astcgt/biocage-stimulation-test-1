"""ARDIAG (bounded diagnosis of the axial-rotation ramp window): rule of the read program and deck gate of the build program
(../biocage-evo/ops/ardiag_read.py, ../biocage-evo/ops/ardiag_build.py; pre-registration ../biocage-evo/results/method/fric/ARDIAG_PREREGISTRATION.md).

Standing rules behind these properties (pre-registration of 2026-12-24, pending item 94 option A)
  - a trial is 'resolved' only when the hold was reached AND the unchanged read program gave 'onset' or 'no_onset_to_end';
  - a window that never reached the hold is 'stalled_before_hold', whatever else its row says; a stop is not an answer;
  - an insertion stopped at its time cap is 'insertion_capped' and never counts towards 不通過;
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
rd = extract(RD, ['trial_state', 'study_verdict'], inject=dict(TRIALS=TR))
FCC = re.compile(r'<contact [^>]*name="C34_[LR]_FC"[^>]*>.*?</contact>', re.S)
FCM = re.compile(r'<material id="\d+" name="FC"[^>]*>.*?</material>', re.S)
bd = extract(BD, ['facet_parts', 'deck_gate'], inject=dict(re=re, ET=ET, FCC=FCC, FCM=FCM))
PEN = {'laugon': 0, 'two_pass': 0}
CHG = {'A': dict(facet_contact=PEN), 'B': dict(facet_E=30.0), 'C': dict(facet_contact=PEN, facet_E=30.0)}
STATES = ('resolved', 'hold_reached_unresolved', 'stalled_before_hold', 'insertion_failed', 'insertion_capped', 'not_run')
STATUS = ('onset', 'no_onset_to_end', 'stopped_unresolved', 'not_computable_ramp', 'running')


def test_patterns_are_the_production_patterns():
    s = open(BD).read()
    assert FCC.pattern in s and FCM.pattern in s
    assert "TRIALS = {'A': dict(facet_contact=PEN), 'B': dict(facet_E=30.0), 'C': dict(facet_contact=PEN, facet_E=30.0)}" in s
    assert "PEN = {'laugon': 0, 'two_pass': 0}" in s and "TRIALS = ('A', 'B', 'C')" in open(RD).read()


@settings(max_examples=200, deadline=None)
@given(st.booleans(), st.sampled_from(STATUS), st.sampled_from([True, False, None]), st.booleans(), st.booleans())
def test_trial_state(reached, status, ins, capped, has_row):
    row = dict(hold_reached=reached, status=status) if has_row else None
    s = rd.trial_state(row, ins, capped)
    assert s in STATES
    if capped: assert s == 'insertion_capped'
    elif ins is False: assert s == 'insertion_failed'
    elif row is None: assert s == 'not_run'
    elif not reached: assert s == 'stalled_before_hold'
    else: assert (s == 'resolved') == (status in ('onset', 'no_onset_to_end'))
    assert (s == 'resolved') <= bool(has_row and reached and status in ('onset', 'no_onset_to_end') and ins is not False and not capped)


@settings(max_examples=300, deadline=None)
@given(st.dictionaries(st.sampled_from(TR), st.sampled_from(STATES)))
def test_study_verdict(states):
    v = rd.study_verdict(states); s = [states.get(t, 'not_run') for t in TR]
    assert v in ('通過', '不通過', '無法判定')
    assert (v == '通過') == ('resolved' in s)
    assert (v == '不通過') == all(x in ('stalled_before_hold', 'insertion_failed') for x in s)
    if 'insertion_capped' in s or 'not_run' in s or 'hold_reached_unresolved' in s: assert v != '不通過'


def test_limit_at_hold_without_onset_is_not_resolved():
    assert rd.trial_state(dict(hold_reached=True, status='stopped_unresolved', mu_limit='above 0.3'), True) == 'hold_reached_unresolved'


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
