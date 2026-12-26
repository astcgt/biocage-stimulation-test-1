"""ARVAR (friction ramp windows of the pass-list designs in the facet variant of ARDIAG trial C; pending item 94, option A-2): rules of the read
program and bounds of the lane program (../biocage-evo/ops/arvar_read.py, arvar_lane.sh, arvar_build.py; pre-registration
../biocage-evo/results/method/fric/ARVAR_PREREGISTRATION.md).

Standing rules behind these properties
  - a window has one of five outcomes: slip_reading, no_slip_down_to, not_computable, posture_not_held, no_answer (the fifth by amendment 1 of the
    pre-registration, 2026-12-26, before any run);
  - 'not_computable' needs the evidence of a stop by the solver itself: a window that did not reach the hold and ended by the solver's error or the
    watchdog's stall rule with no time cap, in a valid window; or an insertion that ended by the solver's error short of its checkpoint;
  - a step that was cut by a time cap, cut from outside, interrupted, refused, skipped by the budget, or invalid is 'no_answer': it never counts
    towards 不通過;
  - a stop of the solver after the hold without an onset is 'no_slip_down_to' (a statement about the coefficient reached), never a slip reading;
  - a window that reached the hold and whose drive did not hold the posture (drift above 1 % of the target) is 'posture_not_held': no reading
    is taken from it, it is not a failure and it does not count towards 通過;
  - study verdict over the six rotation windows: 不通過 = at least one 'not_computable'; 通過 = all six have an answer in the hold (slip_reading
    or no_slip_down_to); anything else 無法判定. A window cut after the hold and a window whose posture was not held reached the hold and still do
    NOT count towards 通過 (amendment 1, the cautious reading). No slip reading in any window does not change the verdict;
  - two onsets are told apart only when their reading bands (0.10 mm -/+ 0.031 mm) do not overlap; a window without a slip reading can never be
    'rotation first'; a cut window is never compared;
  - the lane's time caps add up to no more than 24 GPU hours, and its card order never holds GPU 0 or GPU 2;
  - the lane chooses its card under the lock file shared by the project's lanes (gap_1208/card_pick.lock) and keeps the lock at most 180 s.

How the production code is reached
  The pure functions are taken from the production files by name. Nothing is read from the run folders and nothing is written.
Not covered: the stand-in launchers of the walk; the read of real window logs (ops/muramp_read.py has its own tests); what h18 and h47 do.
"""
import os, re
from hypothesis import given, settings, strategies as st
from _harness import E, extract

RD = os.path.join(E, 'ops', 'arvar_read.py'); LN = os.path.join(E, 'ops', 'arvar_lane.sh'); BD = os.path.join(E, 'ops', 'arvar_build.py')
mr = extract(os.path.join(E, 'ops', 'muramp_read.py'), ['crossing'])
rd = extract(RD, ['ROT6', 'ONSET_MM', 'U_READ', 'DRIFT', 'ANSWERED', 'insertion_state', 'window_outcome', 'study_verdict', 'tally', 'reading_band', 'bands_overlap', 'order_vs_flexion', 'calibration'],
             inject=dict(crossing=mr.crossing))
ad = extract(os.path.join(E, 'ops', 'ardiag_read.py'), ['insertion_state'])
OUTCOMES = ('slip_reading', 'no_slip_down_to', 'not_computable', 'posture_not_held', 'no_answer')
STATUS = ('onset', 'no_onset_to_end', 'stopped_unresolved', 'not_computable_ramp', 'running')
B = st.booleans(); T3 = st.sampled_from([True, True, True, False]); F3 = st.sampled_from([False, False, False, True])       # weighted toward the path that reaches a reading
INS = st.fixed_dictionaries(dict(started=T3, capped=F3, end_record=B, reached=T3, error_end=B, budget_skip=F3))
WIN = st.fixed_dictionaries(dict(started=T3, end_record=T3, time_cap=F3, interrupted_mark=F3, budget_skip=F3, drops=st.sampled_from([0, 0, 0, 2]), stick_memory=T3))
MU = st.floats(0.03, 0.3)
ROWD = st.fixed_dictionaries(dict(hold_reached=B, status=st.sampled_from(STATUS), ended=st.sampled_from(['NORMAL', 'ERROR', 'STOPPED', 'running or not started']), watchdog=B,
                                  mu_onset=st.one_of(st.none(), MU), mu_end=MU, theta_drift_rad=st.sampled_from([0.0, 0.0, 0.0005, 0.002, -0.002, None]), theta_target_rad=st.sampled_from([0.09048, -0.09072, 0.1008])))
ROW = st.one_of(st.none(), ROWD, ROWD, ROWD)


def test_constants_and_registered_list():
    s = open(RD).read()
    assert rd.ROT6 == ('p094/AR_left', 'p094/AR_right', 'p110/AR_left', 'p110/AR_right', 'p036/AR_left', 'p036/AR_right')
    assert (rd.ONSET_MM, rd.U_READ, rd.DRIFT) == (0.10, 0.031, 0.01) and rd.ANSWERED == ('slip_reading', 'no_slip_down_to')
    assert "os.path.exists(out_f) or os.path.exists(mark)" in s and "'ARVAR ALL DONE' in open(log).read()" in s      # one read, and only after the lane has ended
    assert "CHANGE = dict(facet_contact={'laugon': 0, 'two_pass': 0}, facet_E=30.0)" in open(BD).read()


@settings(max_examples=300, deadline=None)
@given(INS)
def test_insertion_rule_is_the_rule_of_ardiag(ins):
    assert rd.insertion_state(ins) == ad.insertion_state(ins)


@settings(max_examples=1500, deadline=None)
@given(ROW, INS, WIN)
def test_window_outcome(row, ins, win):
    o = rd.window_outcome(row, ins, win); oc, kind = o['outcome'], o['kind']
    assert oc in OUTCOMES and set(o) == {'outcome', 'kind', 'x', 'hold_reached_valid'}
    ins_ok = ins['started'] and ins['reached'] and not ins['capped']
    valid = not win['drops'] and win['stick_memory']
    stall = row is not None and (row['ended'] == 'ERROR' or row['watchdog']) and not win['time_cap']
    if oc == 'not_computable':
        if kind == 'insertion_failed': assert ins['started'] and not ins['capped'] and not ins['reached'] and ins['end_record'] and ins['error_end']
        else:
            assert kind == 'stalled_before_hold' and ins_ok and win['started'] and win['end_record'] and not win['interrupted_mark'] and valid and stall
            assert not row['hold_reached'] and row['status'] != 'running' and o['hold_reached_valid'] is False
    # a step cut or stopped from outside never reads as "not computable"
    if ins['capped'] or not ins['started']: assert oc == 'no_answer'
    if ins_ok and (win['time_cap'] or win['interrupted_mark'] or not win['started'] or (row is not None and row['status'] == 'running') or not valid): assert oc != 'not_computable'
    if ins['started'] and not ins['capped'] and not ins['reached'] and not (ins['end_record'] and ins['error_end']): assert (oc, kind) == ('no_answer', 'interrupted')
    if o['hold_reached_valid'] is True:
        assert ins_ok and win['started'] and row is not None and row['hold_reached'] and valid and row['status'] != 'running'
    drift = None if row is None else row['theta_drift_rad']
    over = drift is not None and abs(drift) > 0.01 * abs(row['theta_target_rad'])
    in_hold = (ins_ok and win['started'] and not win['interrupted_mark'] and (win['end_record'] or win['time_cap']) and row is not None and row['status'] != 'running'
               and valid and row['hold_reached'])
    # amendment 1: a failed drift check is its own outcome, in both directions; a drift that cannot be checked is no answer
    assert (oc == 'posture_not_held') == bool(in_hold and over)
    if oc == 'posture_not_held': assert kind == 'drive_drift' and o['x'] is None and o['hold_reached_valid'] is True
    if in_hold and drift is None: assert (oc, kind) == ('no_answer', 'drift_not_checkable')
    if oc in rd.ANSWERED: assert in_hold and drift is not None and not over
    if oc == 'slip_reading':
        assert o['hold_reached_valid'] is True and row['status'] == 'onset' and o['x'] == row['mu_onset'] and o['x'] is not None
    if oc == 'no_slip_down_to':
        assert o['hold_reached_valid'] is True and (row['status'] != 'onset' or row['mu_onset'] is None)
        assert o['x'] == row['mu_end'] and kind in ('ramp_end', 'solver_stopped')
        if kind == 'ramp_end': assert row['status'] == 'no_onset_to_end'
        else: assert stall and row['status'] != 'no_onset_to_end'
    # after the hold, a cut without an onset is no answer; its coefficient is a side note
    if kind == 'cut_after_hold': assert oc == 'no_answer' and o['hold_reached_valid'] is True and not stall
    if oc == 'no_answer' and kind == 'budget_skip': assert (not ins['started'] and ins['budget_skip']) or (ins_ok and not win['started'] and win['budget_skip'])


def test_named_cases():
    """The cases the pre-registration names, one by one (the random test above may not reach each of them in every run)."""
    r = lambda **k: dict(dict(hold_reached=True, status='onset', ended='NORMAL', watchdog=False, mu_onset=0.15, mu_end=0.03, theta_drift_rad=0.0, theta_target_rad=0.09048), **k)
    I = dict(started=True, capped=False, end_record=True, reached=True, error_end=False, budget_skip=False)
    W = dict(started=True, end_record=True, time_cap=False, interrupted_mark=False, budget_skip=False, drops=0, stick_memory=True)
    ok = lambda row, ins=I, win=W: (lambda o: (o['outcome'], o['kind'], o['x']))(rd.window_outcome(row, ins, win))
    assert ok(r()) == ('slip_reading', 'onset', 0.15)
    assert ok(r(status='onset', ended='STOPPED'), win=dict(W, end_record=False, time_cap=True)) == ('slip_reading', 'onset', 0.15)                 # a cap after the onset keeps the reading
    assert ok(r(status='no_onset_to_end', mu_onset=None)) == ('no_slip_down_to', 'ramp_end', 0.03)
    assert ok(r(status='stopped_unresolved', ended='ERROR', mu_onset=None, mu_end=0.093)) == ('no_slip_down_to', 'solver_stopped', 0.093)          # the stored result of ARDIAG trial C: a statement, not a slip
    assert ok(r(status='stopped_unresolved', ended='STOPPED', watchdog=True, mu_onset=None, mu_end=0.2)) == ('no_slip_down_to', 'solver_stopped', 0.2)
    assert ok(r(status='stopped_unresolved', ended='STOPPED', mu_onset=None, mu_end=0.238), win=dict(W, end_record=False, time_cap=True)) == ('no_answer', 'cut_after_hold', 0.238)   # ARDIAG trial B: cut at the cap
    assert ok(r(status='stopped_unresolved', ended='ERROR', mu_onset=None, mu_end=0.2), win=dict(W, time_cap=True))[:2] == ('no_answer', 'cut_after_hold')
    assert ok(r(hold_reached=False, status='not_computable_ramp', ended='ERROR', mu_onset=None))[:2] == ('not_computable', 'stalled_before_hold')    # the MURAMPG result of the six rotation windows
    assert ok(r(hold_reached=False, status='not_computable_ramp', ended='ERROR', mu_onset=None), win=dict(W, time_cap=True))[:2] == ('no_answer', 'cut_before_hold')
    assert ok(r(hold_reached=False, status='not_computable_ramp', ended='STOPPED', mu_onset=None))[:2] == ('no_answer', 'cut_before_hold')
    assert ok(r(theta_drift_rad=0.002)) == ('posture_not_held', 'drive_drift', None) and ok(r(theta_drift_rad=0.0005))[:2] == ('slip_reading', 'onset')      # 1 % of the target rotation, as gate 4 of MURAMPG
    assert ok(r(theta_drift_rad=-0.002, status='stopped_unresolved', ended='ERROR', mu_onset=None))[:2] == ('posture_not_held', 'drive_drift')       # whatever the window did after the hold
    assert ok(r(theta_drift_rad=None))[:2] == ('no_answer', 'drift_not_checkable')
    assert ok(r(theta_drift_rad=0.002, hold_reached=False, status='not_computable_ramp', ended='ERROR', mu_onset=None))[:2] == ('not_computable', 'stalled_before_hold')   # the drift is a check of the hold only
    assert ok(r(), win=dict(W, drops=2))[:2] == ('no_answer', 'invalid_window') and ok(r(), win=dict(W, stick_memory=False))[:2] == ('no_answer', 'invalid_window')
    assert ok(r(), win=dict(W, started=False, budget_skip=True))[:2] == ('no_answer', 'budget_skip') and ok(None)[:2] == ('no_answer', 'no_output')
    assert ok(r(), ins=dict(I, reached=False, error_end=True))[:2] == ('not_computable', 'insertion_failed') and ok(r(), ins=dict(I, reached=False))[:2] == ('no_answer', 'interrupted')
    assert ok(r(), ins=dict(I, capped=True))[:2] == ('no_answer', 'insertion_capped')
    F = dict(top=0.2206, mid=0.2055, bottom=0.1919); FO = dict(outcome='slip_reading', kind='onset', x=0.2055, hold_reached_valid=True)
    cut = dict(outcome='no_answer', kind='cut_after_hold', x=0.05, hold_reached_valid=True)
    assert rd.order_vs_flexion(cut, dict(top=None, mid=None, bottom=None), FO, F) == 'no_comparison' and rd.order_vs_flexion(cut, dict(top=0.06, mid=None, bottom=None), FO, F) == 'no_comparison'
    stop = dict(outcome='no_slip_down_to', kind='solver_stopped', x=0.0935, hold_reached_valid=True)
    assert rd.order_vs_flexion(stop, dict(top=0.0994, mid=None, bottom=None), FO, F) == 'flexion_first'                    # the stored numbers of ARDIAG trial C beside the stored official flexion band
    assert rd.order_vs_flexion(dict(stop, x=0.25), dict(top=None, mid=None, bottom=None), FO, F) == 'no_comparison'         # stopped above the flexion band: nothing can be said
    assert rd.calibration(FO, F, F) == dict(available=True, shift=0.0, moved=False)
    assert rd.calibration(FO, dict(top=0.17, mid=0.16, bottom=0.15), F)['moved'] is True and rd.calibration(FO, dict(top=0.20, mid=0.19, bottom=None), F)['moved'] is False


OUT = st.one_of(st.none(), st.builds(lambda oc, h: dict(outcome=oc, kind='k', x=None, hold_reached_valid=(False if oc == 'not_computable' else (True if oc in ('slip_reading', 'no_slip_down_to', 'posture_not_held') else h))),
                                     st.sampled_from(OUTCOMES + ('slip_reading', 'no_slip_down_to', 'no_slip_down_to')), st.sampled_from([None, True, True])))
ALL6 = st.fixed_dictionaries({k: OUT for k in rd.ROT6})


@settings(max_examples=800, deadline=None)
@given(ALL6)
def test_study_verdict_all_six_present(outs):
    test_study_verdict.hypothesis.inner_test(outs)


@settings(max_examples=800, deadline=None)
@given(st.dictionaries(st.sampled_from(rd.ROT6), OUT))
def test_study_verdict(outs):
    outs = {k: v for k, v in outs.items() if v is not None}
    v = rd.study_verdict(outs); o = [outs.get(k) for k in rd.ROT6]
    assert v in ('通過', '不通過', '無法判定')
    nc = any(x is not None and x['outcome'] == 'not_computable' for x in o)
    assert (v == '不通過') == nc
    assert (v == '通過') == (not nc and all(x is not None and x['outcome'] in ('slip_reading', 'no_slip_down_to') for x in o))      # the outcome decides, not the hold flag
    t = rd.tally(outs); assert t['no_slip_reading_in_any_window'] == (not any(x is not None and x['outcome'] == 'slip_reading' for x in o))
    assert sum(t['counts'].values()) == 6 and t['hold_reached_valid'] == sum(1 for x in o if x is not None and x['hold_reached_valid'] is True)
    assert t['answered_in_hold'] == sum(1 for x in o if x is not None and x['outcome'] in ('slip_reading', 'no_slip_down_to')) and (v == '通過') == (t['answered_in_hold'] == 6 and not nc)


def test_no_slip_reading_anywhere_is_an_outcome_not_a_failure():
    h = dict(outcome='no_slip_down_to', kind='solver_stopped', x=0.09, hold_reached_valid=True)
    outs = {k: dict(h) for k in rd.ROT6}
    assert rd.study_verdict(outs) == '通過' and rd.tally(outs)['no_slip_reading_in_any_window'] is True
    cut = dict(outcome='no_answer', kind='cut_before_hold', x=None, hold_reached_valid=None)
    assert rd.study_verdict(dict(outs, **{'p036/AR_left': cut})) == '無法判定'            # a cut window is never a failure
    assert rd.study_verdict({k: dict(cut) for k in rd.ROT6}) == '無法判定' and rd.study_verdict({}) == '無法判定'


def test_reached_the_hold_without_an_answer_does_not_pass():
    """Amendment 1 (2026-12-26, before any run): a window cut after the hold, and a window whose posture was not held, reached the hold and still do
    not count towards 通過; neither is a failure."""
    h = dict(outcome='no_slip_down_to', kind='solver_stopped', x=0.09, hold_reached_valid=True)
    cut = dict(outcome='no_answer', kind='cut_after_hold', x=0.2, hold_reached_valid=True)
    pnh = dict(outcome='posture_not_held', kind='drive_drift', x=None, hold_reached_valid=True)
    unk = dict(outcome='no_answer', kind='drift_not_checkable', x=None, hold_reached_valid=True)
    base = {k: dict(h) for k in rd.ROT6}; assert rd.study_verdict(base) == '通過'
    for k in rd.ROT6:
        for bad in (cut, pnh, unk):
            outs = dict(base, **{k: bad}); assert rd.study_verdict(outs) == '無法判定', (k, bad['kind'])
            t = rd.tally(outs); assert t['answered_in_hold'] == 5 and t['hold_reached_valid'] == 6
    nc = dict(outcome='not_computable', kind='stalled_before_hold', x=None, hold_reached_valid=False)
    assert rd.study_verdict(dict(base, **{'p094/AR_left': pnh, 'p110/AR_right': nc})) == '不通過'


CURVE = st.lists(st.floats(0.0, 0.01), min_size=2, max_size=60).map(lambda inc: [dict(mu=0.3 - 0.27 * i / (len(inc) - 1), d_mm=sum(inc[:i + 1]) - inc[0]) for i in range(len(inc))])


@settings(max_examples=400, deadline=None)
@given(CURVE)
def test_reading_band(curve):
    b = rd.reading_band(curve); d_end = curve[-1]['d_mm']
    assert (b['top'] is not None) == (d_end >= rd.ONSET_MM - rd.U_READ) and (b['mid'] is not None) == (d_end >= rd.ONSET_MM) and (b['bottom'] is not None) == (d_end >= rd.ONSET_MM + rd.U_READ)
    seen = [b[k] for k in ('top', 'mid', 'bottom') if b[k] is not None]
    assert seen == sorted(seen, reverse=True) and all(0.03 - 1e-9 <= x <= 0.3 + 1e-9 for x in seen)      # the coefficient falls along the run: top >= mid >= bottom
    assert rd.reading_band([]) == dict(top=None, mid=None, bottom=None, mu_last=None)


BAND = st.tuples(MU, st.floats(0.0, 0.05), st.one_of(st.none(), st.floats(0.0, 0.05))).map(lambda t: dict(top=t[0], mid=t[0] - t[1] / 2, bottom=(None if t[2] is None else t[0] - t[1] - t[2])))


@settings(max_examples=600, deadline=None)
@given(BAND, BAND, st.sampled_from(OUTCOMES), st.sampled_from(OUTCOMES), MU, st.sampled_from(['onset', 'solver_stopped', 'ramp_end', 'cut_after_hold']))
def test_order_and_calibration(rb, fb, ro, fo, x, kind):
    rot = dict(outcome=ro, kind=kind, x=x, hold_reached_valid=True); flex = dict(outcome=fo, kind='onset', x=fb['mid'], hold_reached_valid=True)
    r = rd.order_vs_flexion(rot, rb, flex, fb)
    assert r in ('rotation_first', 'flexion_first', 'not_separable', 'no_comparison')
    if fo != 'slip_reading' or ro in ('no_answer', 'not_computable', 'posture_not_held'): assert r == 'no_comparison'        # no flexion reading, or a cut / failed / drifting rotation window: nothing is compared
    if ro != 'slip_reading': assert r != 'rotation_first' and r != 'not_separable'                        # a window without a slip reading can never be "rotation first"
    if r == 'rotation_first': assert rb['bottom'] is not None and rb['bottom'] > fb['top']
    if r == 'flexion_first': assert fb['bottom'] is not None and rb['top'] < fb['bottom']
    if r in ('rotation_first', 'flexion_first') and ro == 'slip_reading': assert rd.bands_overlap(rb, fb) is False
    c = rd.calibration(flex, fb, rb)
    if fo != 'slip_reading': assert c == dict(available=False, shift=None, moved=None)
    else: assert c['available'] and abs(c['shift'] - (fb['mid'] - rb['mid'])) < 1e-12 and c['moved'] == (not rd.bands_overlap(fb, rb))
    assert rd.bands_overlap(rb, fb) == rd.bands_overlap(fb, rb)


def test_lane_bounds():
    s = open(LN).read()
    steps = re.search(r'^STEPS="([^"]+)"', s, re.M).group(1).split()
    assert steps == ['ins:p094:-:1620', 'win:p094:AR_left:7920', 'win:p094:AR_right:7920', 'win:p094:flexion:23400', 'ins:p110:-:1620', 'win:p110:AR_left:7920',
                     'win:p110:AR_right:7920', 'ins:p036:-:2700', 'win:p036:AR_left:7920', 'win:p036:AR_right:7920']
    assert sum(int(x.rsplit(':', 1)[1]) for x in steps) == 76860 <= 86400 and 'BUDGET=$((86400 / SC))' in s
    assert 'for c in $LAST 3 5 4 1 6; do' in s and 'case "${1:-}" in 1|3|4|5|6) LAST=$1;;' in s            # never GPU 0 or GPU 2
    assert s.count('timeout -s TERM $cap') == 2 and 'CUDA_VISIBLE_DEVICES' not in s
    assert 'THIS_IS_A_STAND_IN' in s and 'bash scripts/5_compute/wait_quota.sh $C' in s
    # the card lock shared by the project's lanes: this exact path, taken before the choice, handed to the watcher at each of the two starts, 180 s at most
    assert 'LOCK=$A/gap_1208/card_pick.lock' in s and 'A=human_study/al_v2;' in s and 'HOLD=$((180 / SC))' in s
    t = s[s.index('takecard() {'):s.index('release_when_seen() {')]
    assert t.index('flock -w') < t.index('G=$(pick)') and t.index('wait_quota.sh') < t.index('flock -w')
    assert s.count('; release_when_seen $') == 2 and '-lt $HOLD' in s and 'readlink /proc/$q/cwd' in s
