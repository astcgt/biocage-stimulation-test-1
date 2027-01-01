"""CYC24R: the one second computation of cycles 17 to 24 of p110 (../biocage-evo/results/method/e10/CYC24R_PREREGISTRATION.md; PI pending item 112 A).

Rules behind these properties (registered 2026-12-31, before any read of CYC24)
  start        only after CYC24 is read and audited, only when p110 is 沒有答案 there, segment 1 reproduced run A, and segments 1 and 2 are gated and read.
               Otherwise nothing is computed, and the record says which condition failed (不重現 for condition 3).
  verdict      read gate -> 作廢; any counted peak over 1.05 -> 超過位移限值 (complete) / （下界） (not complete), the aborted leg and a stopped start included;
               not complete or not readable -> 沒有答案; cycles 17 and 18 not comparable -> 沒有答案, over U = 0.031 mm apart -> 不重現; every counted peak under
               0.95 -> pass with the words "second computation"; otherwise 未定.
  one start    S3, and S3b, S3c ... only after every start before it has a valid record of a stop from outside (amendment of 2027-01-02). An end by itself (error, cap, kill while the lane lived) is never started again.
  folder p110  never written.

How the production code is reached
  ops/cyc24r_read.py and ops/cyc24r_build.py are imported or run on a stand-in tree under tmp_path; ops/cyc24r_lane.sh and ops/cyc24r_start.sh run in their
  walk modes there. No FEBio, no card query, no tmux, nothing in the platform tree; the folders of the 24-cycle study are not opened.
Not covered: the real card choice under load, the placeholder, the quota, the real relay_run.py, h24 on the built folder (a gate of the real build).
The real read method on thinned stored logs: `python3 ops/cyc24r_read.py --dry <folder>` and `--dry-cut <folder>` (about 10 s each; last test here).
"""
import hashlib, itertools, json, os, re, shutil, subprocess, sys
import pytest
from _harness import E, assert_catches

sys.path.insert(0, os.path.join(E, 'ops'))
import cyc24r_read as R, cyc24r_build as B
C = R.C; A = 'human_study/al_v2'; W = ('flexion', 'extension')


def full(v=0.6, **over):
    d = {k: v for k in R.FULL}
    for k, x in over.items(): d[(int(k[1:-1]), 'flexion' if k[-1] == 'f' else 'extension')] = x
    return d


def d24(**kw):
    d = dict(verdict=C.NOANS, reproduction=dict(reproduced=True, against_run_A={}), segments_with_gated_end=[1, 2], used_legs={'1': 'S1', '2': 'S2', '3': 'S3'},
             cycles=[dict(cycle=c, flexion_peak_mm=0.3, extension_peak_mm=0.6) if c <= 16 else dict(cycle=c, flexion_peak_mm=None, extension_peak_mm=None) for c in range(1, 25)])
    d.update(kw); return dict(designs=dict(p110=d))


# ---- start conditions
def test_conditions_met_only_when_all_four_hold():
    assert R.conditions(d24(), True)['go']
    assert R.conditions(None, True)['state'] == 'wait' and R.conditions(d24(), False)['state'] == 'wait'


@pytest.mark.parametrize('kw, verdict', [
    (dict(verdict=C.FAIL_LB), None), (dict(verdict=C.VOID), None), (dict(verdict=C.PASS), None), (dict(verdict=C.OPEN), None), (dict(verdict=None), None),
    (dict(reproduction=dict(reproduced=False, against_run_A={'x': 1})), C.NOREP), (dict(reproduction=dict(reproduced=False, against_run_A=None)), C.NOANS), (dict(reproduction=None), C.NOANS),
    (dict(segments_with_gated_end=[1]), C.NOANS), (dict(gated_segments_read_error='x'), C.NOANS), (dict(used_legs={'1': 'S1', '2': None}), C.NOANS), (dict(cycles=[]), C.NOANS)])
def test_a_condition_that_fails_means_not_computed(kw, verdict):
    c = R.conditions(d24(**kw), True); assert (c['go'], c['state'], c['verdict']) == (False, 'not computed', verdict), c


# ---- verdict
V = R.verdict_r; REP, NOT, NOR = 'reproduced', 'not reproduced', 'not readable'


@pytest.mark.parametrize('args, want', [
    ((full(), [0.6], True, REP), R.PASS_R), ((full(c20e=0.9499), [], True, REP), R.PASS_R), ((full(c20e=0.95), [], True, REP), C.OPEN), ((full(c20e=1.05), [], True, REP), C.OPEN),
    ((full(c20e=1.0501), [], True, REP), C.FAIL), ((full(c20e=1.2), [], True, NOT), C.FAIL), ((full(c20e=1.2), [], True, NOR), C.FAIL), ((full(), [1.2], True, REP), C.FAIL), ((full(), [1.2], False, REP), C.FAIL_LB),
    ((full(), [0.97], True, REP), C.OPEN), ((full(), [], True, NOT), C.NOREP), ((full(), [], True, NOR), C.NOANS), ((full(), [], False, REP), C.NOANS), (({}, [], False, NOR), C.NOANS),
    (({k: 0.6 for k in R.FULL if k[0] < 24}, [], True, REP), C.NOANS), (({**{k: 0.6 for k in R.FULL if k[0] < 24}, (18, 'flexion'): 1.1}, [], True, REP), C.FAIL_LB)])
def test_verdict_table(args, want): assert V(*args)[0] == want


def test_read_gate_and_unread_legs():
    assert V(full(c3e=2.0), [2.0], True, REP, read_gate=False)[0] == C.VOID
    assert V(full(), [], True, REP, unread=1)[0] == C.NOANS and V(full(), [1.2], True, REP, unread=1)[0] in (C.FAIL, C.FAIL_LB)


def pass_property(f):
    """over the whole grid: the pass wording only with everything complete, comparable, reproduced, readable and under the band"""
    for top, x, complete, lap, gate, unread in itertools.product((0.6, 0.96, 1.2), ([], [0.6], [0.96], [1.2]), (True, False), (REP, NOT, NOR), (True, False), (0, 1)):
        good = top < 0.95 and max(x + [0]) < 0.95 and complete and lap == REP and gate and not unread
        assert (f(full(c22e=top), x, complete, lap, gate, unread)[0] == R.PASS_R) == good, (top, x, complete, lap, gate, unread)


def test_pass_needs_everything():
    pass_property(V)
    assert_catches(pass_property, lambda pk, x, complete, lap, gate, unread: V(pk, [], complete, lap, gate, unread))          # a program that forgets the aborted leg
    assert_catches(pass_property, lambda pk, x, complete, lap, gate, unread: V(pk, x, complete, REP, gate, unread))            # a program that only lists the overlap


def test_overlap_rule():
    new = {k: 0.6 for k in R.OVERLAP}; post = {17: 0.5, 18: 0.5}; lap = lambda o, p=post: R.overlap(new, o, post, p)[0]
    assert len(R.OVERLAP) == 4 and lap(new) == REP
    assert lap({**new, (18, 'flexion'): 0.631}) == REP and lap({**new, (18, 'flexion'): 0.6311}) == NOT and lap({**new, (17, 'extension'): 0.5689}) == NOT          # exactly U is not over U
    assert lap(new, {17: 0.5, 18: 0.5312}) == NOT and lap(new, {17: 0.5}) == NOR and lap({k: v for k, v in new.items() if k != (17, 'flexion')}) == NOR
    assert R.overlap({}, new, {}, post)[0] == NOR


def test_the_registered_constants_and_the_read_functions_of_cyc24():
    reg = open(os.path.join(E, 'results/method/e10/CYC24R_PREREGISTRATION.md')).read()
    assert R.HANDOVER_SHA in reg and str(R.HANDOVER_BYTES) in reg and R.PASS_R in reg
    assert (C.U, C.HI, C.LO, C.N) == (0.031, 1.05, 0.95, 24)
    src = open(os.path.join(E, 'ops/cyc24r_read.py')).read()
    assert 'C.gate_leg(' in src and 'C.leg_mechanism(' in src and 'C.main(' not in src
    r = subprocess.run([sys.executable, '-c', 'import sys; sys.path.insert(0, %r); import cyc24_read as C; print(sorted(C.DESIGNS))' % os.path.join(E, 'ops')], capture_output=True, text=True)
    assert r.stdout.strip() == "['p094', 'p110']"                   # the folder p110r is no design of CYC24's own read


# ---- main(): one read, one record
def call_main(tmp, monkeypatch, d, audit=True, lane=True, started=False, body=None):
    res = os.path.join(str(tmp), 'res'); os.makedirs(res, exist_ok=True); P = os.path.join(str(tmp), 'plat'); cd = os.path.join(P, A, 'pilot_cyc24G/p110r'); os.makedirs(cd, exist_ok=True); os.makedirs(os.path.join(P, A, 'gap_1208'), exist_ok=True)
    if d is not None: json.dump(d, open(os.path.join(res, 'cyc24.json'), 'w'))
    if lane: open(os.path.join(P, A, 'gap_1208/lane_cyc24r_p110.log'), 'w').write('CYC24R LANE DONE: x\n')
    if started: open(os.path.join(cd, 'started_at_S3'), 'w').write('0')
    json.dump({}, open(os.path.join(cd, 'relay_legs.json'), 'w')); src = os.path.join(P, A, C.SRC_CLS, 'p110_gpu5/w_flexion'); os.makedirs(src, exist_ok=True)
    for g in C.LOGS: open(os.path.join(src, g), 'w').write('x')
    for n, v in dict(RES=res, J24=os.path.join(res, 'cyc24.json'), OUT=os.path.join(res, 'cyc24r.json'), P=P).items(): monkeypatch.setattr(R, n, v)
    monkeypatch.setattr(C, 'P', P); monkeypatch.setattr(R, 'audit_passes', lambda f=None: audit)
    monkeypatch.setattr(R, 'read_case', body or (lambda *a: dict(computed=True, verdict=R.PASS_R, verdict_reason='x', read_errors=[])))
    R.main(); return json.load(open(os.path.join(res, 'cyc24r.json')))


def test_the_read_is_done_once(tmp_path, monkeypatch):
    assert call_main(tmp_path, monkeypatch, d24())['verdict'] == R.PASS_R
    with pytest.raises(SystemExit, match='read once'): R.main()
    os.remove(R.OUT)
    with pytest.raises(SystemExit, match='started before'): R.main()


def test_an_error_after_the_marker_is_no_answer_and_leaves_a_result(tmp_path, monkeypatch):
    def boom(*a): raise ValueError('cut log')
    r = call_main(tmp_path, monkeypatch, d24(), body=boom); assert r['verdict'] == C.NOANS and 'cut log' in r['verdict_reason']


@pytest.mark.parametrize('kw, msg', [(dict(d=None), 'not read'), (dict(d=d24(), audit=False), 'not read'), (dict(d=d24(), lane=False), 'LANE DONE'), (dict(d=d24(verdict=C.FAIL_LB), started=True), 'a person is needed')])
def test_refusals_come_before_the_marker(kw, msg, tmp_path, monkeypatch):
    with pytest.raises(SystemExit, match=msg): call_main(tmp_path, monkeypatch, **kw)
    assert not os.path.exists(os.path.join(R.RES, 'cyc24r/read_started')) and not os.path.exists(R.OUT)


@pytest.mark.parametrize('d, verdict', [(d24(verdict=C.FAIL_LB), None), (d24(reproduction=dict(reproduced=False, against_run_A={'x': 1})), C.NOREP), (d24(segments_with_gated_end=[1]), C.NOANS)])
def test_not_computed_leaves_a_record_and_reads_nothing(d, verdict, tmp_path, monkeypatch):
    def boom(*a): raise AssertionError('a log was read')
    r = call_main(tmp_path, monkeypatch, d, lane=False, body=boom); assert r['computed'] is False and r['verdict'] == verdict and '照規則沒有補算' in r['verdict_reason']


# ---- build, start and lane on a stand-in tree
RUN = r'''import json, os, shutil, sys, time
cd, gpu, cores, leg = sys.argv[1:5]; root = os.getcwd(); mode = open('mode_' + leg).read().strip() if os.path.exists('mode_' + leg) else 'ok'; wd = os.path.join(cd, 'w_' + leg)
if os.path.exists(os.path.join(cd, 'started_at_' + leg)): sys.exit('already started once')
if mode == 'refuse': sys.exit(3)
open(os.path.join(cd, 'started_at_' + leg), 'w').write(str(time.time())); open('starts', 'a').write(leg + '\n'); shutil.copy('run_a_launch.json', os.path.join(cd, 'launch_%s.json' % leg))
if mode == 'hang': time.sleep(60)
if mode == 'norecord': sys.exit(1)
ok = mode in ('ok', 'badrot'); t = [35.5 + 0.05 * i for i in range(1, 321)]; pts = json.load(open(os.path.join(cd, 'relay_legs.json')))['legs'][leg]['curve_points']; pts = [tuple(map(float, q.split(','))) for q in pts]
import numpy as np
f = np.interp(t, [p[0] for p in pts], [p[1] for p in pts]) * (0.126 if mode != 'badrot' else 0.12)
open(os.path.join(wd, 'C3pot.txt'), 'w').writelines('*Step  = %d\n*Time  = %.9g\n*Data  = x\n1,0,0,0,0,%.12g,0\n' % (i, a, b) for i, (a, b) in enumerate(zip(t, f), 1))
if ok: open(os.path.join(wd, 'leg_end.dmp'), 'w').write('x')
json.dump(dict(exit=0 if ok else (-9 if mode == 'killed' else 1), normal=ok, valid=True, dump_ok=ok, archive_unchanged=True, stick_memory_logged=True, t_last=51.5 if ok else 40.0), open(os.path.join(cd, 'resources_%s.json' % leg), 'w'))
'''
CURVE = ['%r,%r' % (35.5 + 0.5 * i, [0.0, 0.8, 0.0, -1.0][i % 4]) for i in range(33)]


@pytest.fixture
def tree(tmp_path):
    """stand-in platform tree with the case p110 as the 24-cycle study leaves it; launch record of run A = the real one (small record file)"""
    r = str(tmp_path / 't'); b = os.path.join(r, A, 'pilot_cyc24G/p110'); src = os.path.join(r, A, C.SRC_CLS, 'p110_gpu5'); real = C.paths('p110')[1]
    if not os.path.isfile(os.path.join(real, 'launch.json')): pytest.skip('the stored run A is not on the disk')
    os.makedirs(os.path.join(r, A, 'gap_1208')); os.makedirs(src); os.makedirs(os.path.join(b, 'w_flexion')); shutil.copy(os.path.join(real, 'launch.json'), src); shutil.copy(os.path.join(real, 'launch.json'), os.path.join(r, 'run_a_launch.json'))
    open(os.path.join(src, 'C3pot.txt'), 'w').write('*Step  = 1\n*Time  = 3.5\n*Data  = x\n1,0,0,0,0,0,0\n')
    w = lambda p, t='x': open(os.path.join(b, p), 'w').write(t)
    for f in B.CASE_FILES + ('handover_S2.dmp', 'handover_S1.dmp', 'started_at_S3', 'resources_S3.json', 'gate_S3.json', 'launch_S3.json', 'done_S3'): w(f, 'stand-in ' + f)
    w('w_flexion/restart.feb'); w('w_flexion/physio_schedule.json', '{}')
    for l in ('S3', 'S3b'):
        os.makedirs(os.path.join(b, 'w_' + l))
        for f in B.LEG_FILES: w('w_%s/%s' % (l, f), '<Archive>../handover_S2.dmp</Archive>' if f == 'restart.feb' else 'x')
    w('w_S3/cage_nodes.txt', 'must never be opened'); s = C.sha(os.path.join(b, 'w_S3b/restart.feb'))
    w('relay_legs.json', json.dumps(dict(legs={l: dict(segment=3, t0=35.5, t1=51.5, archive='../handover_S2.dmp', restart_sha256=s, curve_points=CURVE) for l in ('S3', 'S3b')}))); open(b + '_params.json', 'w').write('{}')
    open(os.path.join(r, 'run.py'), 'w').write(RUN); return r


def sh(*a, **env): return subprocess.run(a, capture_output=True, text=True, env=dict(os.environ, **env))
def build(r): return sh(sys.executable, os.path.join(E, 'ops/cyc24r_build.py'), '--walk', r)
def start(r): return sh('bash', os.path.join(E, 'ops/cyc24r_start.sh'), CYC24R_WALK=r).stdout


def lane(r, **env):
    sh('bash', os.path.join(E, 'ops/cyc24r_lane.sh'), CYC24R_DRY='1', CYC24R_ROOT=r, CYC24R_RUN='%s %s/run.py' % (sys.executable, r), **dict(dict(CYC24R_LOCK_S='3', CYC24R_RETRIES='2'), **env))
    f = os.path.join(r, A, 'gap_1208/lane_cyc24r_p110.log'); return open(f).read() if os.path.exists(f) else ''


def starts(r): f = os.path.join(r, 'starts'); return open(f).read().split() if os.path.exists(f) else []
def ready(r):
    b = build(r); assert b.returncode == 0, b.stdout + b.stderr
    os.remove(os.path.join(r, A, 'gap_1208/cyc24r_hold_p110')); return os.path.join(r, A, 'pilot_cyc24G/p110r')


def test_build_leaves_p110_alone_and_start_waits_for_a_person(tree):
    b110 = os.path.join(tree, A, 'pilot_cyc24G/p110'); before = B.snapshot(b110); b = build(tree); assert b.returncode == 0, b.stdout + b.stderr
    cd = os.path.join(tree, A, 'pilot_cyc24G/p110r'); assert B.snapshot(b110) == before
    assert not [f for f in os.listdir(cd) if f.startswith(('started', 'resources', 'done', 'gate', 'launch_'))] and os.stat(os.path.join(cd, 'handover_S2.dmp')).st_nlink == 1
    G = os.path.join(tree, A, 'gap_1208'); assert 'hold file' in start(tree)
    assert lane(tree) and 'hold file' in lane(tree) and not starts(tree)                                     # the lane itself stops at the hold file too
    os.remove(os.path.join(G, 'cyc24r_hold_p110')); assert 'memory guard' in start(tree)
    open(os.path.join(G, 'cyc24r_memory_guard_ok'), 'w').close(); assert 'memory guard' in start(tree)      # an empty file is no record
    open(os.path.join(G, 'cyc24r_memory_guard_ok'), 'w').write('record'); assert start(tree).strip() == 'would start'
    assert build(tree).returncode != 0                                                                       # never built over


def test_build_refuses_another_leg_input(tree):
    open(os.path.join(tree, A, 'pilot_cyc24G/p110/w_S3/restart.feb'), 'a').write(' '); b = build(tree); assert b.returncode == 1 and 'FAIL' in b.stdout
    os.remove(os.path.join(tree, A, 'gap_1208/cyc24r_hold_p110')); assert 'build gate failed' in start(tree)


def test_the_real_build_and_start_refuse_today_without_the_conditions():
    if os.path.exists(os.path.join(E, 'results/method/e10/cyc24.json')): pytest.skip('CYC24 was read: the refusal is no longer the expected answer')
    b = sh(sys.executable, os.path.join(E, 'ops/cyc24r_build.py')); assert b.returncode != 0 and 'not built' in b.stderr
    assert not os.path.exists(os.path.join(C.P, A, 'pilot_cyc24G/p110r'))


def test_lane_normal_end_once(tree):
    ready(tree); t = lane(tree); assert 'CYC24R LANE DONE: cycles 17 to 24 computed (leg S3) with a gated end' in t, t
    assert 'called again after its done line' in lane(tree) and starts(tree) == ['S3']


@pytest.mark.parametrize('mode, word, env', [('abnormal', 'no gated end', {}), ('badrot', 'no gated end', {}), ('killed', 'KILLED_S3', {}), ('norecord', 'ended without an end record', {}), ('hang', 'time cap', dict(CYC24R_CAP='2'))])
def test_an_end_by_itself_is_never_started_again(mode, word, env, tree):
    ready(tree); open(os.path.join(tree, 'mode_S3'), 'w').write(mode); t = lane(tree, **env); assert word in t and 'CYC24R LANE DONE' in t, t
    lane(tree); assert starts(tree) == ['S3']
    if mode == 'badrot':               # the gate must fail for the rotation and for nothing else
        g = json.load(open(os.path.join(tree, A, 'pilot_cyc24G/p110r/gate_S3.json'))); assert [k for k, v in g['checks'].items() if not v] == ['C3 rotation follows the curve of the segment at every logged state (1e-6 rad)'], g


def note(tree, leg, kind='gpu'):
    ev = os.path.join(tree, 'driver.txt'); open(ev, 'w').write('card query failed'); cd = os.path.join(tree, A, 'pilot_cyc24G/p110r'); r = sh(sys.executable, os.path.join(E, 'ops/cyc24_outside.py'), 'record', cd, leg, kind, '--why', 'x', '--reads', 'none known', '--evidence', ev)
    assert r.returncode == 0, r.stdout + r.stderr


def test_a_stop_from_outside_gives_a_further_start_only_with_its_record(tree):
    cd = ready(tree); open(os.path.join(cd, 'started_at_S3'), 'w').write('0'); shutil.copy(os.path.join(tree, 'run_a_launch.json'), os.path.join(cd, 'launch_S3.json'))
    assert 'NO_OUTSIDE_RECORD_S3' in lane(tree) and not starts(tree)
    note(tree, 'S3'); n = lane(tree); assert 'hold file' in n and not starts(tree)                          # the record puts the hold file back
    os.remove(os.path.join(tree, A, 'gap_1208/cyc24r_hold_p110')); t = lane(tree); assert '(leg S3b) with a gated end' in t and starts(tree) == ['S3b'], t


def test_two_stops_from_outside_do_not_end_it(tree):
    cd = ready(tree)
    for l in ('S3', 'S3b'): open(os.path.join(cd, 'started_at_' + l), 'w').write('0'); note(tree, l) if l == 'S3' else None
    note(tree, 'S3b'); os.remove(os.path.join(tree, A, 'gap_1208/cyc24r_hold_p110')); t = lane(tree); assert '(leg S3c) with a gated end' in t and starts(tree) == ['S3c'], t


def test_a_changed_start_file_stops_the_lane_before_the_start(tree):
    cd = ready(tree); open(os.path.join(cd, 'handover_S2.dmp'), 'a').write('x'); assert 'ALERT PRESTART_S3' in lane(tree) and not starts(tree)


def test_a_refused_launcher_is_asked_again_and_then_a_person(tree):
    ready(tree); open(os.path.join(tree, 'mode_S3'), 'w').write('refuse'); assert 'NOT_STARTED_S3' in lane(tree) and not starts(tree)


def test_the_two_lanes_share_their_card_functions():
    f = lambda n: open(os.path.join(E, 'ops', n)).read(); a, b = f('cyc24_lane.sh'), f('cyc24r_lane.sh'); cut = lambda s: s[s.index('ask()   {'):s.index('hold() {')]
    assert cut(a) == cut(b).replace('cyc24r_gpu_$p', 'cyc24_gpu_$p') and 'LOCK=$G/card_pick.lock' in a and 'LOCK=$G/card_pick.lock' in b
    run = lambda s: s[s.index('run_leg() {'):s.index('\n}\n', s.index('run_leg() {'))]
    assert run(a).replace('--prestart $p $L', '--prestart $L') == run(b)


def test_the_real_read_method_on_thinned_stored_logs(tmp_path, capsys):
    if not os.path.isfile(os.path.join(C.paths('p110')[1], 'w_flexion/cage_nodes.txt')): pytest.skip('the stored run A is not on the disk')
    r, cond = R.dry(str(tmp_path / 'd')); capsys.readouterr()
    assert cond['go'] and r['verdict'] == R.PASS_R and not r['read_errors'] and r['overlap']['state'] == REP and all(abs(x['diff_mm']) < 1e-9 for x in r['overlap']['rows'])
    assert r['other_started_legs']['p110/S3']['counted'] and len(r['other_started_legs']['p110/S3']['peaks_mm']) == 4
