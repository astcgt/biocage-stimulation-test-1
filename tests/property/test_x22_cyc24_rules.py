"""CYC24: 24 cycles in three relay segments for p094 and p110 (../biocage-evo/results/method/e10/CYC24_PREREGISTRATION.md; PI pending item 82, option 甲二).

Rules behind these properties (pre-registration of 2026-12-26, fixed before any run)
  verdict        per design, in this order: read gate fails -> 作廢; any computed peak over 1.05 mm (the peaks of a start that was stopped from
                 outside included) -> 超過位移限值 when the 24 cycles are complete, 超過位移限值（下界） when they are not; not complete -> 沒有答案,
                 never a pass; segment 1 does not reproduce the stored run A -> 不重現; largest peak under 0.95 mm -> 24 圈內通過; otherwise 未定.
                 The band is 1.0 +- 0.05 mm. A value exactly on an edge is inside the band (未定).
  amendment 2    (2026-12-26, before any start; finding D-20261226-94 of the audit 2026-12-26c: the read program looked only at legs with an
                 end record, so a segment cut at the 72 h cap with a computed peak over 1.05 mm came out as 沒有答案 and the design kept its
                 pass). Every started leg of a segment whose earlier segments are gated is read: cut at the time cap, ended without an end
                 record, stopped from outside (first or second start), or ended without a gated end. Its peaks count (fail rule; they also
                 block a pass) when the mechanism checks that need no end of the leg hold; they are listed and count for nothing when one
                 fails. The 24-cycle series holds gated segments only. No leg after a segment without a gated end is read. A started leg
                 that cannot be read gives 沒有答案 at best.
  amendment 3    (2026-12-26, after the start of the lanes, before any read; finding D-20261226-119 of the re-read of 14:12: an error in the read
                 of the gated segments, in the re-read of the stored run A, or anywhere else in the read of one design ended the one read
                 after its marker was written: no result file, no verdict, a second read refused). The one read never ends without a
                 result file: an absent input refuses BEFORE the marker; after the marker an error becomes a verdict that is never a pass
                 (run A cannot be re-read -> 作廢; the gated segments cannot be read -> 沒有答案, or the lower-bound fail when a counted peak
                 of another leg is over 1.05 mm; any other error -> 沒有答案 for that design, the other design is still read). A started leg
                 that left some of its three logs and not all is a leg that cannot be read; one that left no log with a state is listed only.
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


def test_peaks_of_a_start_stopped_from_outside_count_for_the_fail_rule_and_block_a_pass():
    assert R.verdict24(full(), [1.0501], True, True)[0] == R.FAIL            # the second start completed; the stopped first start had gone over
    assert R.verdict24(full(), [1.04, 0.97], True, True)[0] == R.OPEN        # amendment 2: a counted peak in the band blocks the pass (未定); it never makes a pass
    assert R.verdict24(full(), [0.9499, 0.2], True, True)[0] == R.PASS and R.verdict24(full(), [0.95], True, True)[0] == R.OPEN
    assert R.verdict24(with_peak(0.97), [0.2], True, True)[0] == R.OPEN and R.verdict24(full(), [0.97], True, False)[0] == R.NOREP
    assert R.verdict24(full(), [], True, True, unread=1)[0] == R.NOANS and R.verdict24(full(), [1.2], True, True, unread=1)[0] == R.FAIL_LB   # a leg that could not be read: never a pass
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
        if out == R.PASS: assert complete and rep and gate and v < R.LO and all(x < R.LO for x in extra)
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
    assert sorted(B.LEGS) == ['S1', 'S1b', 'S2', 'S2b', 'S3', 'S3b'] and set(B.LEGS) < set(R.LEGS)      # amendment 6 (2027-01-02): the read knows S3c, S3d ... too (test_x30)
    assert all(B.LEGS[l] == B.LEGS[l + 'b'] == int(l[1]) for l in ('S1', 'S2', 'S3'))     # a second start has the input of the first
    assert B.ARCHIVE == {1: '../case.dmp', 2: '../handover_S1.dmp', 3: '../handover_S2.dmp'}
    assert B.DESIGNS.keys() == R.DESIGNS.keys() == {'p094', 'p110'} and all(B.DESIGNS[p]['A'] == R.DESIGNS[p]['A'] for p in B.DESIGNS)


def test_the_one_read_refuses_wrong_arguments_and_a_second_read():
    src = open(os.path.join(E, 'ops', 'cyc24_read.py')).read()
    assert "if os.path.exists(out): sys.exit('results/method/e10/cyc24.json exists: the study is read once')" in src
    assert 'os.O_CREAT | os.O_EXCL' in src and "CYC24 LANE DONE %s' % p in open(lane).read()" in src
    assert "if not a: main()" in src and "unknown argument(s)" in src
    gate_src = src[src.index('def gate_leg'):src.index('def leg_mechanism')]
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



# ---- amendment 2: which legs the one read looks at (read_design), on a stand-in case folder with a stand-in read-out method ----
import json, types
from _harness import git_source, assert_catches

P8 = lambda v=0.5: {(c, w): v for c in range(1, R.NCYC + 1) for w in ('flexion', 'extension')}


def seg_peaks(k, v=0.6, upto=8, **over):
    """the peaks a leg of segment k computed: cycles 8k-7 .. 8k-8+upto at v, with single values replaced (over: c11f=1.2 -> cycle 11 flexion)"""
    d = {(c, w): v for c in range(8 * k - 7, 8 * k - 8 + upto + 1) for w in ('flexion', 'extension')}
    for key, val in over.items(): d[(int(key[1:-1]), 'flexion' if key[-1] == 'f' else 'extension')] = val
    return d


def leg(k, peaks=None, record='normal', marker=None, gate=True, mech=True, logs=True, started=True, raises=False):
    # logs: True = the three logs with content, False = none, 'empty' = the three files without a byte, 'partial' = one with content and two empty
    return dict(k=k, peaks=seg_peaks(k) if peaks is None else peaks, record=record, marker=marker, gate=gate, mech=mech, logs=logs, started=started, raises=raises)


def route(M, tmp, legs, monkeypatch, fail=()):
    """M.read_design on a stand-in case folder. The files that say what happened to a leg are real (started_at_, resources_, the three
    marker kinds, the log files); the gate, the mechanism check and the read-out method are stand-ins that answer from `legs`.
    fail: where an error is injected (amendment 3): 'read_S1' / 'read_24' = the read folder of segment 1 / of the gated segments cannot be made,
    'runA' = the read-out method fails on the stored run A, 'storedA' = the stored record of run A is not a record."""
    cd = os.path.join(str(tmp), 'case'); src = os.path.join(str(tmp), 'runA'); rt = os.path.join(str(tmp), 'rt'); os.makedirs(os.path.join(cd, 'w_flexion')); os.makedirs(os.path.join(src, 'w_flexion'))
    for l, d in legs.items():
        os.makedirs(os.path.join(cd, 'w_' + l)); open(os.path.join(cd, 'w_' + l, 'case.json'), 'w').write('{}')
        if d['logs']:
            for i, g in enumerate(R.LOGS): open(os.path.join(cd, 'w_' + l, g), 'w').write('x' if d['logs'] is True or (d['logs'] == 'partial' and i == 0) else '')
        if d['started']: open(os.path.join(cd, 'started_at_' + l), 'w').write('0')
        if d['record']: json.dump(dict(normal=d['record'] == 'normal', exit=0 if d['record'] == 'normal' else -9), open(os.path.join(cd, 'resources_%s.json' % l), 'w'))
        if d['marker']: open(os.path.join(cd, '%s_%s' % (d['marker'], l)), 'w').write('x')
    for t in ('storedA', 'storedB'): json.dump(dict(_tag=t), open(os.path.join(str(tmp), t + '.json'), 'w'))
    if 'storedA' in fail: open(os.path.join(str(tmp), 'storedA.json'), 'w').write('{not a record')
    made = {}
    def e10_main(wd, out):
        t = os.path.basename(os.path.normpath(wd))
        if t == 'w_flexion' and 'runA' in fail: raise FileNotFoundError('stand-in: the stored run A is not there')
        return dict(_tag=t)
    def folder(dst, parts, case_json, schedule, ncyc, t_end, drop_last=()):
        assert case_json and os.path.isfile(case_json), 'no case.json for the read folder'
        if os.path.basename(dst) in fail: raise ValueError('stand-in: the log of a gated segment is cut inside a line (%s)' % os.path.basename(dst))
        made[os.path.basename(dst)] = dict(parts=[os.path.basename(q)[2:] for q in parts], drop_last=[os.path.basename(q)[2:] for q in drop_last])
    def series(d, n):
        t = d['_tag']
        if t in ('w_flexion', 'storedA', 'storedB'): return dict(post=[0.5] * 8, state='steady', complete=True, pk=P8(0.6), max_inplane=0.6, t_end=19.5)
        pk = {}
        for l in made[t]['parts']: pk.update(legs[l]['peaks'])
        if t == 'read_S1': pk = {q: v for q, v in pk.items() if q[0] <= 8}
        ncy = len({c for c, _ in pk}); return dict(post=[0.5] * ncy, state='steady', complete=ncy == n, pk=pk, max_inplane=max(pk.values(), default=None), t_end=3.5 + 2 * ncy)
    def mech(p, l, root=None):
        if legs[l]['raises']: raise ValueError('stand-in: the log of leg %s cannot be read' % l)
        return dict(leg=l, ok=legs[l]['mech'], checks={}, rotation=None, end_record=bool(legs[l]['record']))
    monkeypatch.setitem(sys.modules, 'e10_cycles', types.SimpleNamespace(main=e10_main))
    monkeypatch.setattr(M, 'folder', folder); monkeypatch.setattr(M, 'series', series); monkeypatch.setattr(M, 'largest_any_state', lambda *a: None, raising=False)
    monkeypatch.setattr(M, 'gate_leg', lambda p, l, root=None, write=True: dict(leg=l, ok=legs[l]['gate'] and legs[l]['record'] == 'normal', checks={}, rotation=None))
    monkeypatch.setattr(M, 'leg_mechanism', mech, raising=False)
    r = M.read_design('p094', cd, src, os.path.join(str(tmp), 'storedA.json'), os.path.join(str(tmp), 'storedB.json'), rt, str(tmp))
    r['_made'] = made; return r


CUT = dict(record=None, marker='TIME_CAP'); NOREC = dict(record=None, marker='ENDED_NO_RECORD'); OUT = dict(record=None, marker='INTERRUPTED')
ROUTES = {    # name: (legs, verdict, counted peaks that must reach the fail rule, legs that must be listed and NOT counted)
    'S1 cut at the cap, a peak over the band':            (dict(S1=leg(1, seg_peaks(1, upto=3, c3f=1.2), **CUT)), R.FAIL_LB, [1.2], []),
    'S2 cut at the cap, a peak over the band':            (dict(S1=leg(1), S2=leg(2, seg_peaks(2, upto=4, c11e=1.2), **CUT)), R.FAIL_LB, [1.2], []),
    'S2 ended without a record, a peak over the band':    (dict(S1=leg(1), S2=leg(2, seg_peaks(2, upto=5, c12f=1.0501), **NOREC)), R.FAIL_LB, [1.0501], []),
    'S2 and S2b stopped from outside, peak in S2b':       (dict(S1=leg(1), S2=leg(2, seg_peaks(2, upto=2), **OUT), S2b=leg(2, seg_peaks(2, upto=6, c14e=1.3), **OUT)), R.FAIL_LB, [1.3], []),
    'S2 cut at the cap, no peak over the band':           (dict(S1=leg(1), S2=leg(2, seg_peaks(2, 0.7, upto=4), **CUT)), R.NOANS, [0.7], []),
    'S2 ended by a signal with a record, peak over':      (dict(S1=leg(1), S2=leg(2, seg_peaks(2, upto=4, c10e=1.2), record='killed', gate=False)), R.FAIL_LB, [1.2], []),
    'S2 ended by a signal with a record, no peak over':   (dict(S1=leg(1), S2=leg(2, seg_peaks(2, upto=4), record='killed', gate=False)), R.NOANS, [0.6], []),
    'S2 mechanism check fails, its peak over the band':   (dict(S1=leg(1), S2=leg(2, seg_peaks(2, c10e=1.2), gate=False, mech=False)), R.NOANS, [], ['S2']),
    'S2 gate fails for its end only, peak over':          (dict(S1=leg(1), S2=leg(2, seg_peaks(2, c10e=1.2), gate=False)), R.FAIL_LB, [1.2], []),
    'S1 without a gated end: a later leg is never read':  (dict(S1=leg(1, gate=False), S2=leg(2, seg_peaks(2, c10e=3.0))), R.NOANS, [0.6], []),
    'stopped start in the band blocks the pass':          (dict(S1=leg(1), S2=leg(2, seg_peaks(2, upto=3, c10e=0.97), **OUT), S2b=leg(2), S3=leg(3)), R.OPEN, [0.97], []),
    'stopped start under the band, complete':             (dict(S1=leg(1), S2=leg(2, seg_peaks(2, upto=3), **OUT), S2b=leg(2), S3=leg(3)), R.PASS, [0.6], []),
    'stopped start over the band, complete':              (dict(S1=leg(1), S2=leg(2, seg_peaks(2, upto=3, c10e=1.2), **OUT), S2b=leg(2), S3=leg(3)), R.FAIL, [1.2], []),
    'stopped start with a failed mechanism, complete':    (dict(S1=leg(1), S2=leg(2, seg_peaks(2, upto=3, c10e=1.2), mech=False, **OUT), S2b=leg(2), S3=leg(3)), R.PASS, [], ['S2']),
    'a stopped start that cannot be read, complete':      (dict(S1=leg(1), S2=leg(2, raises=True, **OUT), S2b=leg(2), S3=leg(3)), R.NOANS, [], ['S2']),
    'a stopped start that left no logs, complete':        (dict(S1=leg(1), S2=leg(2, logs=False, **OUT), S2b=leg(2), S3=leg(3)), R.PASS, [], ['S2']),
    'a stopped start that left three empty logs':         (dict(S1=leg(1), S2=leg(2, logs='empty', **OUT), S2b=leg(2), S3=leg(3)), R.PASS, [], ['S2']),
    'a stopped start that left one of its three logs':    (dict(S1=leg(1), S2=leg(2, seg_peaks(2, upto=3, c10e=1.2), logs='partial', **OUT), S2b=leg(2), S3=leg(3)), R.NOANS, [], ['S2']),
    'three gated segments':                               (dict(S1=leg(1), S2=leg(2), S3=leg(3)), R.PASS, [], []),
    'three gated segments, a peak in the band':           (dict(S1=leg(1), S2=leg(2), S3=leg(3, seg_peaks(3, c20e=1.0))), R.OPEN, [], []),
    'S3 cut at the cap after two gated segments':         (dict(S1=leg(1), S2=leg(2), S3=leg(3, seg_peaks(3, upto=7, c23f=1.06), **CUT)), R.FAIL_LB, [1.06], []),
}


def routing_property(M, tmp, name, monkeypatch):
    legs, want, counted, not_counted = ROUTES[name]; r = route(M, tmp, legs, monkeypatch)
    assert r['verdict'] == want, (name, r['verdict'], r['verdict_reason'])
    got = r['peaks_of_stopped_starts_mm']
    for v in counted: assert v in got, (name, 'a computed peak did not reach the fail rule', v, got)
    oth = r.get('other_started_legs', {})
    for l in not_counted: assert l in oth and oth[l]['counted'] is False, (name, l, oth.get(l))
    gated = [l for l, d in legs.items() if d['record'] == 'normal' and d['gate']]
    if want != R.PASS: assert r['verdict'] not in (R.PASS,)
    for t, m in r['_made'].items():                       # no read folder holds a leg that comes after a segment without a gated end
        for i, l in enumerate(m['parts'][:-1]): assert l in gated, (name, t, m)
    if 'read_24' in r['_made']: assert all(l in gated for l in r['_made']['read_24']['parts']), (name, r['_made']['read_24'])      # the 24-cycle series holds gated segments only
    return r


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_every_started_leg_reaches_the_verdict_by_its_rule(name, tmp_path, monkeypatch):
    r = routing_property(R, tmp_path, name, monkeypatch); legs = ROUTES[name][0]
    for l, o in r['other_started_legs'].items():
        assert legs[l]['started'] and not (legs[l]['record'] == 'normal' and legs[l]['gate'])
        if o['counted']: assert legs[l]['mech'] and not legs[l]['raises'] and [q['mm'] for q in o['peaks_mm']] == [v for _, v in sorted(legs[l]['peaks'].items())]
        if legs[l]['record'] != 'normal' and legs[l]['logs'] is True and not legs[l]['raises']: assert r['_made']['read_partial_' + l]['drop_last'] == [l]      # a leg that did not end normally: its last state may be cut
        if legs[l]['logs'] is not True: assert not o['counted'] and not o['peaks_mm'] and 'read_partial_' + l not in r['_made']
    if name.startswith('a stopped start that left one of its three logs'): assert r['read_errors'] and 'S2' in r['read_errors'][0]
    if name.startswith('S1 without a gated end'): assert 'S2' not in r['other_started_legs'] and 3.0 not in r['peaks_of_stopped_starts_mm'] and r['other_started_legs']['S1']['counted']
    if name.startswith('a stopped start that cannot be read'): assert r['read_errors'] and 'could not be read' in r['verdict_reason']
    assert r['complete'] == all(any(d['k'] == k and d['record'] == 'normal' and d['gate'] for d in legs.values()) for k in (1, 2, 3))


def test_the_routing_property_catches_the_program_before_amendment_2(tmp_path, monkeypatch):
    """buggy twin = the read program of the registration commit (evo 4a77e59): only legs with an end record, and the first start of a segment
    when it was stopped from outside, were read"""
    src = git_source(E, '4a77e59', 'ops/cyc24_read.py')
    if src is None: pytest.skip('the registration commit is not in this clone')
    assert "if used[1]:" in src and "l = 'S%d' % k" in src
    f = tmp_path / 'cyc24_read_before.py'; f.write_text(src)
    import importlib.util
    spec = importlib.util.spec_from_file_location('_twin_cyc24_read_before', str(f)); old = importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
    for i, name in enumerate(('S1 cut at the cap, a peak over the band', 'S2 cut at the cap, a peak over the band', 'S2 ended without a record, a peak over the band',
                              'S2 and S2b stopped from outside, peak in S2b', 'stopped start in the band blocks the pass')):
        d = tmp_path / ('w%d' % i); d.mkdir()
        assert_catches(routing_property, old, d, name, monkeypatch)


# ---- amendment 3: an error after the marker of the one read never costs the read ----
FAILS = ('read_S1', 'read_24', 'runA', 'storedA')
WANT_ON_FAIL = {     # (route, where the error is) -> verdict
    ('three gated segments', 'read_24'): 'NOANS', ('three gated segments', 'read_S1'): 'NOANS', ('three gated segments', 'runA'): 'VOID', ('three gated segments', 'storedA'): 'VOID',
    ('stopped start over the band, complete', 'read_24'): 'FAIL_LB', ('stopped start over the band, complete', 'read_S1'): 'FAIL_LB', ('stopped start over the band, complete', 'runA'): 'VOID',
    ('S2 cut at the cap, a peak over the band', 'read_24'): 'FAIL_LB', ('S2 cut at the cap, no peak over the band', 'read_24'): 'NOANS',
    ('three gated segments, a peak in the band', 'read_S1'): 'NOANS',
}


def read_error_property(M, tmp, name, where, monkeypatch):
    """with an error at `where`, the read of the design still returns a verdict; it is never a pass, and the error is on record"""
    legs = ROUTES[name][0]; r = route(M, tmp, legs, monkeypatch, fail=(where,))
    assert r['verdict'] in VERDICTS and r['verdict'] != R.PASS, (name, where, r['verdict'])
    assert r['read_errors'], (name, where, 'the error is not on record')
    w = WANT_ON_FAIL.get((name, where))
    if w: assert r['verdict'] == getattr(R, w), (name, where, r['verdict'], r['verdict_reason'])
    if where in ('runA', 'storedA'): assert r['verdict'] == R.VOID and r['read_gate']['ok'] is False and r['read_gate'].get('error')
    if where == 'read_24': assert r['peak_read_outs'] == 0 and r.get('gated_segments_read_error')
    return r


@pytest.mark.parametrize('where', FAILS)
@pytest.mark.parametrize('name', sorted(ROUTES))
def test_an_error_in_the_read_of_a_design_gives_a_verdict_that_is_never_a_pass(name, where, tmp_path, monkeypatch):
    legs = ROUTES[name][0]
    gated1 = any(d['k'] == 1 and d['record'] == 'normal' and d['gate'] for d in legs.values())
    if where in ('read_S1', 'read_24') and not gated1: pytest.skip('no gated segment in this route: that read folder is never made')
    r = read_error_property(R, tmp_path, name, where, monkeypatch)
    if where == 'read_24':            # the peaks of the other started legs still reach the fail rule
        for v in ROUTES[name][2]:
            if v > R.HI: assert r['verdict'] == R.FAIL_LB, (name, r['verdict'])


def test_the_read_error_property_catches_the_program_before_amendment_3(tmp_path, monkeypatch):
    """buggy twin = the read program the lanes were started with (evo 4219e9a): an error in those three places left read_design as an exception"""
    src = git_source(E, '4219e9a', 'ops/cyc24_read.py')
    if src is None: pytest.skip('the commit of amendment 2 is not in this clone')
    f = tmp_path / 'cyc24_read_amend2.py'; f.write_text(src)
    import importlib.util
    spec = importlib.util.spec_from_file_location('_twin_cyc24_read_amend2', str(f)); old = importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
    for i, where in enumerate(FAILS):
        d = tmp_path / ('w%d' % i); d.mkdir()
        with pytest.raises((ValueError, FileNotFoundError, json.JSONDecodeError)): read_error_property(old, d, 'three gated segments', where, monkeypatch)
    d = tmp_path / 'p'; d.mkdir()                                  # there a partial set of logs was read as if it were whole
    with pytest.raises(AssertionError): routing_property(old, d, 'a stopped start that left one of its three logs', monkeypatch)


def one_read_world(M, tmp, monkeypatch, lanes_done=True, missing=None):
    """the folders the one read (main) looks at, in a temp tree: both lane logs, case folders, stored runs A and stored records"""
    e = os.path.join(str(tmp), 'evo'); p = os.path.join(str(tmp), 'plat'); monkeypatch.setattr(M, 'E', e); monkeypatch.setattr(M, 'P', p)
    os.makedirs(os.path.join(e, 'results/method/e10/cyc8g')); os.makedirs(os.path.join(p, M.A, 'gap_1208'))
    for q, d in M.DESIGNS.items():
        if lanes_done: open(os.path.join(p, M.A, 'gap_1208', 'lane_cyc24_%s.log' % q), 'w').write('x\nCYC24 LANE DONE %s\n' % q)
        cd, src, _ = M.paths(q); os.makedirs(os.path.join(src, 'w_flexion')); os.makedirs(cd); open(os.path.join(cd, 'relay_legs.json'), 'w').write('{}')
        for g in M.LOGS: open(os.path.join(src, 'w_flexion', g), 'w').write('x')
        for t in ('tagA', 'tagB'): open(os.path.join(e, 'results/method/e10/cyc8g/%s.json' % d[t]), 'w').write('{}')
    if missing: os.remove(missing(M))
    return os.path.join(e, 'results/method/e10/cyc24.json'), os.path.join(e, 'results/method/e10/cyc24/read_started')


def test_the_one_read_always_leaves_a_result_file_after_its_marker(tmp_path, monkeypatch, capsys):
    """through main(), marker included (the gap that let D-20261226-119 through: the tests before called read_design only)"""
    out, mark = one_read_world(R, tmp_path, monkeypatch)
    good = dict(verdict=R.PASS, verdict_reason='stand-in', read_errors=[])
    def rd(p, *a, **k):
        if p == 'p094': raise ValueError('stand-in: an error nobody caught lower down')
        return dict(good)
    monkeypatch.setattr(R, 'read_design', rd)
    R.main(); res = json.load(open(out)); capsys.readouterr()
    assert os.path.exists(mark) and not os.path.exists(out + '.tmp')
    assert res['verdicts'] == {'p094': R.NOANS, 'p110': R.PASS}, res['verdicts']                 # the other design is still read
    d = res['designs']['p094']; assert d['read_stopped'] and 'ValueError' in d['read_errors'][0] and 'never a pass' in d['verdict_reason'] and 'stand-in' in d['traceback']
    with pytest.raises(SystemExit) as x: R.main()
    assert 'read once' in str(x.value)                                                           # and the study stays read once


@pytest.mark.parametrize('missing', [lambda M: os.path.join(M.paths('p110')[1], 'w_flexion', 'C3pot.txt'), lambda M: M.stored_records('p094')[0],
                                     lambda M: os.path.join(M.paths('p094')[0], 'relay_legs.json')])
def test_an_absent_input_refuses_the_one_read_before_the_marker(missing, tmp_path, monkeypatch):
    out, mark = one_read_world(R, tmp_path, monkeypatch, missing=missing)
    monkeypatch.setattr(R, 'read_design', lambda *a, **k: (_ for _ in ()).throw(AssertionError('the read was started')))
    with pytest.raises(SystemExit) as x: R.main()
    assert 'absent' in str(x.value) and 'marker is not written' in str(x.value) and not os.path.exists(mark) and not os.path.exists(out)


def test_a_lane_that_is_not_done_refuses_the_one_read_before_the_marker(tmp_path, monkeypatch):
    out, mark = one_read_world(R, tmp_path, monkeypatch, lanes_done=False)
    with pytest.raises(SystemExit) as x: R.main()
    assert 'CYC24 LANE DONE' in str(x.value) and not os.path.exists(mark) and not os.path.exists(out)


def test_the_stand_in_read_and_the_one_read_share_the_guarded_call():
    src = open(os.path.join(E, 'ops', 'cyc24_read.py')).read(); m = src[src.index('def main():'):src.index('def selftest')]; d = src[src.index('def dry('):]
    assert 'read_one(' in m and 'read_design(' not in m and 'read_one(' in d and 'read_design(' not in d
    assert m.index('inputs_missing(p)') < m.index('os.O_CREAT | os.O_EXCL') and m.index("'CYC24 LANE DONE %s' % p in") < m.index('os.O_CREAT | os.O_EXCL')
    assert 'os.replace(tmp, out)' in m


def c3_log(times, values):
    return ''.join('*Step  = %d\n*Time  = %.9g\n*Data  = x;y;z;Rx;Ry;Rz\n2,0,0,0,0,%.12g,0\n' % (i + 1, t, v) for i, (t, v) in enumerate(zip(times, values)))


def mech_world(tmp, record=None, drops=False, stick=True, same_archive=True, same_bin=True, off_state=None, cut_last=False):
    """a stand-in tree for leg_mechanism (the real function, the real rotation law of ops/relayt_read.py): leg S2 of p094"""
    root = str(tmp); cd, src, _ = R.paths('p094', root); wd = os.path.join(cd, 'w_S2'); os.makedirs(wd); os.makedirs(src)
    neutral = 0.0123; pts = [(19.5 + 0.5 * i, (0.0, 0.8, 0.0, -1.0)[i % 4]) for i in range(33)]; la = dict(febio_sha256='a', lib_sha256='b', solver_plugin='c')
    json.dump(la, open(os.path.join(src, 'launch.json'), 'w')); open(os.path.join(src, 'C3pot.txt'), 'w').write(c3_log([3.4, 3.5], [0.001, neutral]))
    h = os.path.join(cd, 'handover_S1.dmp'); open(h, 'w').write('the file the leg started from')
    json.dump(dict(legs=dict(S2=dict(t0=19.5, t1=35.5, archive='../handover_S1.dmp', curve_points=['%r,%r' % q for q in pts]))), open(os.path.join(cd, 'relay_legs.json'), 'w'))
    json.dump(dict(la if same_bin else dict(la, lib_sha256='other'), archive_sha256=R.sha(h)), open(os.path.join(cd, 'launch_S2.json'), 'w'))
    if not same_archive: open(h, 'w').write('changed after the start')
    ts = [19.5 + 0.05 * i for i in range(1, 101)]; import numpy as np
    th = [neutral + R.ROT * float(np.interp(t, [q[0] for q in pts], [q[1] for q in pts])) for t in ts]
    if off_state is not None: th[off_state] += 1e-4
    txt = c3_log(ts, th)
    if cut_last: txt = txt[:txt.rindex('2,0,0,0,0,') + 14]                    # the stop cut the last line: its rotation value is not whole
    open(os.path.join(wd, 'C3pot.txt'), 'w').write(txt)
    open(os.path.join(cd, 'stderr_S2.log'), 'w').write('CRSSparseMatrix::add: out of profile\n' if drops else '')
    open(os.path.join(wd, 'case.log'), 'w').write(' BIOCAGE patch 7: stick_memory = %d\n converged at time : 20\n' % (1 if stick else 0))
    if record is not None: json.dump(record, open(os.path.join(cd, 'resources_S2.json'), 'w'))
    return root


@pytest.mark.parametrize('kw, ok, failing', [
    (dict(), True, None), (dict(cut_last=True), True, None),
    (dict(drops=True), False, 'no dropped stiffness entry'), (dict(stick=False), False, 'stick-memory line in the log'),
    (dict(same_archive=False), False, 'the file the leg started from is unchanged'), (dict(same_bin=False), False, 'ran with the binary, library and solver plug-in of run A'),
    (dict(off_state=40), False, 'C3 rotation follows the curve of the segment at every logged state (1e-6 rad)'),
    (dict(off_state=99, cut_last=True), True, None),                         # the state the stop cut is not judged
    (dict(record=dict(normal=False, valid=True, archive_unchanged=True, stick_memory_logged=True)), True, None),
    (dict(record=dict(normal=False, valid=False, archive_unchanged=True, stick_memory_logged=True)), False, 'no dropped stiffness entry'),
    (dict(record=dict(normal=True, valid=True, archive_unchanged=True, stick_memory_logged=True), off_state=99), False, 'C3 rotation follows the curve of the segment at every logged state (1e-6 rad)'),
])
def test_mechanism_checks_of_a_leg_without_an_end(kw, ok, failing, tmp_path):
    m = R.leg_mechanism('p094', 'S2', mech_world(tmp_path, **kw))
    assert m['ok'] is ok, m['checks']
    assert not (set(m['checks']) & set(R.END_ONLY))                          # none of the checks that only say "the leg did not reach its end"
    assert [k for k, v in m['checks'].items() if not v] == ([failing] if failing else [])
    assert m['rotation']['n_states'] == (99 if (kw.get('cut_last') or (kw.get('record') or {}).get('normal') is False or 'record' not in kw) else 100)


def test_the_gate_names_the_end_only_checks_and_the_lane_calls_are_unchanged():
    src = open(os.path.join(E, 'ops', 'cyc24_read.py')).read(); g = src[src.index('def gate_leg'):src.index('def leg_mechanism')]
    for k in R.END_ONLY: assert "c['%s']" % k in g
    before = git_source(E, '4a77e59', 'ops/cyc24_read.py')
    if before is None: pytest.skip('the registration commit is not in this clone')
    cut = lambda t, a, b: t[t.index(a):t.index(b)]
    line = lambda t: [x for x in t.splitlines() if 'start only after' not in x]                                      # amendment 6 changes this one line of the pre-start check (test_x30)
    a, b = cut(src, 'def prestart', 'def gate_leg'), cut(before, 'def prestart', 'def gate_leg')
    assert line(a) == line(b) and len(a.splitlines()) == len(b.splitlines()) == len(line(a)) + 1                       # what the lane runs before a leg
    assert cut(src, 'def gate_leg', 'def leg_mechanism') == cut(before, 'def gate_leg', 'def read_design')            # what the lane runs after a leg


@pytest.mark.skipif(not os.path.isfile(os.path.join(R.paths('p094')[1], 'w_flexion', 'cage_nodes.txt')), reason='the stored run A of p094 is not on the disk')
def test_the_real_read_out_method_reads_a_leg_cut_in_the_middle_of_a_state(tmp_path, capsys):
    """the one read must not stop on a cut log: methods/e10_cycles.py itself on a folder whose last segment was cut at different states per log"""
    r = R.dry(str(tmp_path / 'dry'), cut=True); out = capsys.readouterr().out
    assert 'DRY-CUT OK' in out and r['verdict'] == R.NOANS and r['other_started_legs']['S2']['counted'] and not r['read_errors']
    assert r['other_started_legs']['S2']['how'] == 'cut at the time cap, no end record' and r['other_started_legs']['S2']['largest_any_state_mm']['mm'] > 0
