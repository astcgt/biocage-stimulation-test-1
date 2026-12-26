"""CYC24: 24 cycles in three relay segments for p094 and p110 (../biocage-evo/results/method/e10/CYC24_PREREGISTRATION.md; PI pending item 82, option 甲二).

Rules behind these properties (pre-registration of 2026-12-26, fixed before any run)
  verdict        per design, in this order: read gate fails -> 作廢; any computed peak over 1.05 mm (the peaks of a start that was stopped from
                 outside included) -> 超過位移限值 when the 24 cycles are complete, 超過位移限值（下界） when they are not; not complete -> 沒有答案,
                 never a pass; segment 1 does not reproduce the stored run A -> 不重現; largest peak under 0.95 mm -> 24 圈內通過; otherwise 未定.
                 The band is 1.0 +- 0.05 mm. A value exactly on an edge is inside the band (未定).
  live rule      the 8-cycle rule of the class table is not changed by this study: ops/cyc8g_read.py fails a design on a computed peak
                 strictly over 1.0 mm, with no margin.
  reproduction   the rule ops/cyc8g_read.py states for run B, applied to segment 1 against run A: complete, same state word, every common
                 extension-peak posterior and peak any-direction difference <= U = 0.031 mm, the same 16 peak read-outs.
  drift flag     a report, never a verdict: net change of the extension-peak posterior translation inside one segment over U -> 'still moving'.
  leg input      segment 1 = the stored 8-cycle restart input, byte for byte; a later segment differs only in the archive name and in a
                 LoadData section that redefines the cycle curve with the deck's own points moved by 16 or 32 in time. Every segment starts
                 and ends at neutral.

How the production code is reached
  ops/cyc24_read.py and ops/cyc24_build.py are imported (each has a __main__ guard; neither runs FEBio or reads a result at import).
  The stored runs A of p094 and p110 give the real restart inputs and decks; those tests are skipped where the runs are not on the disk.
Not covered here: the behaviour of the lane program (walked on stand-ins, logs human_study/al_v2/gap_1208/cyc24_lane_walk.log and
cyc24_lane_walk2.log; the last test below reads its text only), the read of real segments, the gate of the C3 rotation (run on stand-ins
by `ops/cyc24_read.py --dry`).
"""
import itertools, os, re, sys
import pytest
from _harness import E

sys.path.insert(0, os.path.join(E, 'ops'))
import cyc24_read as R, cyc24_build as B, relayt_build as RB

KEYS = [(c, w) for c in range(1, R.N + 1) for w in ('flexion', 'extension')]
VERDICTS = {R.PASS, R.OPEN, R.NOANS, R.NOREP, R.FAIL, R.FAIL_LB, R.VOID}


def full(v=0.6): return {k: v for k in KEYS}


def with_peak(v, at=(20, 'extension'), base=0.6): d = {k: base for k in KEYS}; d[at] = v; return d


def test_constants_are_the_registered_ones():
    assert (R.LIMIT, R.BAND, R.HI, R.LO, R.U, R.N, R.NSEG, R.NCYC) == (1.0, 0.05, 1.05, 0.95, 0.031, 24, 3, 8)
    assert R.seg_limits(1) == (3.5, 19.5) and R.seg_limits(2) == (19.5, 35.5) and R.seg_limits(3) == (35.5, 51.5)


@pytest.mark.parametrize('peak, want', [(0.6, R.PASS), (0.9499, R.PASS), (0.95, R.OPEN), (0.9501, R.OPEN), (1.0, R.OPEN), (1.0001, R.OPEN), (1.05, R.OPEN),
                                        (1.0501, R.FAIL), (2.5, R.FAIL)])
def test_band_edges_of_a_complete_reproduced_run(peak, want):
    for at in ((1, 'flexion'), (8, 'extension'), (9, 'flexion'), (24, 'extension')):
        assert R.verdict24(with_peak(peak, at), [], True, True)[0] == want, (peak, at)


def test_a_run_that_is_not_complete_never_passes():
    for n_cycles, complete, rep in itertools.product(range(0, R.N + 1), (True, False), (True, False)):
        pk = {k: 0.3 for k in KEYS if k[0] <= n_cycles}
        v = R.verdict24(pk, [], complete, rep)[0]
        if n_cycles < R.N or not complete: assert v == R.NOANS, (n_cycles, complete, rep, v)
    one_missing = full(); del one_missing[(24, 'extension')]
    assert R.verdict24(one_missing, [], True, True)[0] == R.NOANS          # "complete" claimed, one read-out missing: still no answer


def test_lower_bound_when_a_computed_peak_is_over_the_band_and_the_run_is_cut():
    part = {k: 0.6 for k in KEYS if k[0] <= 12}; part[(12, 'flexion')] = 1.0501
    assert R.verdict24(part, [], False, True)[0] == R.FAIL_LB and R.verdict24(part, [], False, False)[0] == R.FAIL_LB
    part[(12, 'flexion')] = 1.05
    assert R.verdict24(part, [], False, True)[0] == R.NOANS                 # on the edge and cut: no answer, not a fail and not a pass
    assert R.verdict24(full(), [], True, True)[0] == R.PASS and R.verdict24(with_peak(1.2), [], False, True)[0] == R.FAIL_LB


def test_peaks_of_a_start_stopped_from_outside_count_for_the_fail_rule_only():
    assert R.verdict24(full(), [1.0501], True, True)[0] == R.FAIL            # the second start completed; the stopped first start had gone over
    assert R.verdict24(full(), [1.04, 0.97], True, True)[0] == R.PASS        # they never turn a pass into 未定 and never make a pass
    assert R.verdict24({k: 0.6 for k in KEYS if k[0] <= 8}, [1.3], False, True)[0] == R.FAIL_LB
    assert R.verdict24({}, [0.2], False, True)[0] == R.NOANS


def test_not_reproduced_blocks_pass_and_open_but_not_fail():
    assert R.verdict24(full(), [], True, False)[0] == R.NOREP and R.verdict24(with_peak(1.0), [], True, False)[0] == R.NOREP
    assert R.verdict24(with_peak(1.2), [], True, False)[0] == R.FAIL and R.verdict24(with_peak(1.2), [], False, False)[0] == R.FAIL_LB


def test_a_failed_read_gate_voids_every_case():
    for pk, extra, c, r in ((full(), [], True, True), (with_peak(3.0), [], True, True), ({}, [], False, False), (full(), [2.0], False, False)):
        assert R.verdict24(pk, extra, c, r, read_gate=False)[0] == R.VOID


def test_pass_only_from_a_complete_reproduced_run_under_the_band():
    vals = (0.2, 0.9499, 0.95, 1.0, 1.05, 1.0501)
    for v, complete, rep, extra, gate in itertools.product(vals, (True, False), (True, False), ([], [0.5], [1.2]), (True, False)):
        out = R.verdict24(with_peak(v, base=0.2), extra, complete, rep, read_gate=gate)[0]
        assert out in VERDICTS
        if out == R.PASS: assert complete and rep and gate and v < R.LO and all(x <= R.HI for x in extra)
        if out in (R.FAIL, R.FAIL_LB): assert gate and (v > R.HI or any(x > R.HI for x in extra)) and (out == R.FAIL) == complete


def test_the_live_8_cycle_rule_is_unchanged():
    src = open(os.path.join(E, 'ops', 'cyc8g_read.py')).read()
    assert re.search(r'^U = 0\.031; LIMIT = 1\.0; N = 8; TOL = 0\.05;', src, flags=re.M)
    assert "any(q_ > LIMIT for q_ in sa['pk'].values())" in src                 # strictly over 1.0 mm, no margin
    assert 'cyc24' not in src.lower()                                           # this study does not reach into the 8-cycle read program


def s8(post, state='steady', pk=None):
    return dict(post=list(post), state=state, complete=len(post) == R.NCYC, pk=pk or {(c, w): 0.5 for c in range(1, R.NCYC + 1) for w in ('flexion', 'extension')})


def test_reproduction_rule_of_segment_1():
    a = s8([0.5 + 0.02 * i for i in range(8)])
    assert R.reproduction(a, s8([x + 0.0309 for x in a['post']]))[0] and not R.reproduction(a, s8([x + 0.0311 for x in a['post']]))[0]
    assert not R.reproduction(a, s8(a['post'], state='ratcheting'))[0]          # the state word is part of the existing rule
    assert not R.reproduction(a, s8(a['post'][:7]))[0] and not R.reproduction(a, None)[0]
    far = dict(a['pk']); far[(3, 'flexion')] = 0.5 + 0.0311
    assert not R.reproduction(a, s8(a['post'], pk=far))[0]
    short = dict(a['pk']); del short[(8, 'extension')]
    assert not R.reproduction(a, s8(a['post'], pk=short))[0]                    # the same 16 peak read-outs
    ok, why, cmp = R.reproduction(a, s8(a['post']))
    assert ok and why == [] and cmp['common_inplane_peaks'] == 16 and cmp['max_abs_diff_posterior_mm'] == 0.0


def test_drift_flag_is_per_segment_and_never_a_verdict():
    post = [0.5 + 0.005 * i for i in range(8)] + [0.60] * 8 + [0.70 - 0.01 * i for i in range(8)]
    m = R.moving(post)
    assert [x['flag'] for x in m] == ['still moving', 'no conclusion', 'moving back'] and [x['segment'] for x in m] == [1, 2, 3]
    assert abs(m[0]['net_change_mm'] - 0.035) < 1e-9 and len(m[0]['per_cycle_change_mm']) == 7
    assert R.moving(post[:15]) == m[:1] and R.moving([]) == []
    # a verdict does not take the drift as an input
    import inspect
    assert 'moving' not in inspect.signature(R.verdict24).parameters and 'moving(' not in inspect.getsource(R.verdict24)


def test_first_cycle_over_a_level():
    assert R.first_over(with_peak(0.97), R.LO) == 20 and R.first_over(full(), R.LO) is None
    d = with_peak(1.2, (5, 'flexion')); d[(3, 'extension')] = 1.01
    assert R.first_over(d, R.LIMIT) == 3 and R.first_over(d, R.HI) == 5


RUNS = {p: os.path.join(B.PLAT, B.A, B.SRC_CLS, d['A']) for p, d in B.DESIGNS.items()}


@pytest.mark.parametrize('p', sorted(RUNS))
def test_leg_inputs_hold_only_the_declared_edits(p):
    src = RUNS[p]
    if not os.path.isfile(os.path.join(src, 'w_flexion', 'restart.feb')): pytest.skip('stored run A of %s is not on this disk' % p)
    base = open(os.path.join(src, 'w_flexion', 'restart.feb')).read(); deck = open(os.path.join(src, 'case.feb')).read(); pts = RB.curve_points(deck)
    t = {k: B.leg_text(base, k, pts) for k in (1, 2, 3)}
    assert t[1] == base                                                          # segment 1 is the stored input, byte for byte
    for k in (2, 3):
        assert RB.undo(t[k]) == base and t[k].count('<time_steps>3200</time_steps>') == 1 and t[k].count('<LoadData>') == 1
        assert '<Archive>../handover_S%d.dmp</Archive>' % (k - 1) in t[k] and '../case.dmp' not in t[k]
        q = RB.curve_points(t[k].replace('<LoadData>', '').replace('</LoadData>', '')); sh = 16.0 * (k - 1)
        assert [(a - sh, v) for a, v, _ in q] == [x[:2] for x in pts]            # the deck's curve, moved in time
        assert [x[2].split(',')[1] for x in q] == [x[2].split(',')[1] for x in pts]   # the value text is the deck's
        assert (q[0][0], q[0][1], q[-1][0], q[-1][1]) == (B.seg_limits(k)[0], 0.0, B.seg_limits(k)[1], 0.0)   # starts and ends at neutral on the limits
    assert B.other_curves_ok(deck, B.seg_limits(3)[1]) == []                     # no other curve of time changes or ends before t 51.5
    with pytest.raises(ValueError): B.leg_text(base.replace('<time_steps>3200', '<time_steps>400'), 2, pts)
    with pytest.raises(ValueError): B.leg_text(base, 2, pts[:-1])
    with pytest.raises(ValueError): B.leg_text(base, 3, [(a + 0.5, v, r) for a, v, r in pts])


def test_legs_and_their_second_starts():
    assert sorted(B.LEGS) == ['S1', 'S1b', 'S2', 'S2b', 'S3', 'S3b'] == sorted(R.LEGS)
    assert all(B.LEGS[l] == B.LEGS[l + 'b'] == int(l[1]) for l in ('S1', 'S2', 'S3'))     # a second start has the input of the first
    assert B.ARCHIVE == {1: '../case.dmp', 2: '../handover_S1.dmp', 3: '../handover_S2.dmp'}
    assert B.DESIGNS.keys() == R.DESIGNS.keys() == {'p094', 'p110'} and all(B.DESIGNS[p]['A'] == R.DESIGNS[p]['A'] for p in B.DESIGNS)


def test_the_one_read_refuses_wrong_arguments_and_a_second_read():
    src = open(os.path.join(E, 'ops', 'cyc24_read.py')).read()
    assert "if os.path.exists(out): sys.exit('results/method/e10/cyc24.json exists: the study is read once')" in src
    assert 'os.O_CREAT | os.O_EXCL' in src and "CYC24 LANE DONE %s' % p in open(lane).read()" in src
    assert "if not a: main()" in src and "unknown argument(s)" in src
    gate_src = src[src.index('def gate_leg'):src.index('def read_design')]
    assert 'cage_nodes' not in gate_src and 'C4_endplate' not in gate_src and 'e10' not in gate_src       # the lane's gate does not read the cage translation


def test_lane_text_shared_card_lock_archive_step_and_killed_marker():
    """pre-launch amendment of 2026-12-26: text properties of ops/cyc24_lane.sh (its behaviour is walked on stand-ins, not tested here)"""
    lane = open(os.path.join(E, 'ops', 'cyc24_lane.sh')).read()
    assert 'A=human_study/al_v2; G=$A/gap_1208;' in lane and 'LOCK=$G/card_pick.lock' in lane and 'LOCK_S=180' in lane   # the one path all biocage lanes share
    assert 'cyc24_pick.lock' not in lane
    run = lane[lane.index('run_leg() {'):lane.index('handover() {')]
    assert run.index('flock 9') < run.index('pick write') < run.index('$RUN $CD $g $C $L 9>&-') < run.index('flock -u 9; exec 9>&-; echo "$(stamp) leg $L: card lock released')   # chosen and started under the lock; the launcher does not inherit it
    assert '[ $((SECONDS - t0)) -ge $LOCK_S ]' in run                                    # the lock has a time limit, counted from the choice
    arch = lane[lane.index('archive() {'):lane.index('for k in 1 2 3; do')]
    assert 'f=$CD/w_$L/case.xplt' in arch and all(w not in arch for w in ('handover', '.dmp', '.txt', 'leg_end'))        # only the plot file is moved
    assert all(w not in arch for w in ('halt', 'fin ', 'exit')) and arch.rstrip().endswith('return 0\n}')                # the archive never stops the lane
    assert arch.index('$NAS_CAP_GB ]') < arch.index('rsync') < arch.index('sha256sum') < arch.index('mv $f $f.moved')     # cap, copy, check, and only then the link
    loop = lane[lane.index('for k in 1 2 3; do'):]
    assert loop.index('$READ --gate') < loop.index('handover $k $use') < loop.index('archive $k')                         # after the gated end and the hand-over copy
    assert 'ALERT_KILLED_$L' in run and 'it is NOT started again' in run
    assert 'INTERRUPTED_$L' not in run                                                   # a leg that ended while the lane lived never becomes "stopped from outside"

