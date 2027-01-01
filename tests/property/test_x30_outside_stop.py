"""CYC24 amendment 6 (2027-01-02, PI pending item 113): a stop from outside uses up no start (../biocage-evo/ops/cyc24_outside.py).

Rules behind these properties
  record      only a leg with a valid record OUTSIDE_<leg>.json is set aside; without one a stopped, cut or failed leg is never followed by a further start.
  kinds       restart, gpu, gpu_slow (72 h cap AND at least 0.86 s per iteration), gpu_memory (an end that is not normal AND a failed allocation in the log).
  refused     a normal end; a result file opened after its last write; evidence that is absent, empty, or lies in the case folder; leg S3 of p110; a second record.
  hold        every record puts the hold file back: each further start waits for a person.
  verdict     the computed peaks of every set-aside leg still count: over 1.05 mm fails, 0.95 to 1.05 blocks a pass. A further start never makes a pass easier.

How the production code is reached: cyc24_outside.py and cyc24_read.py are imported; ops/cyc24_lane.sh and the record program run on a stand-in tree under
tmp_path. No FEBio, no card query, nothing in the platform tree. The stand-in read folder is the one of test_x22.
Not covered: the real solver, card and scheduler; whether an evidence file shows what its writer says (a person judges that).
"""
import json, os, shutil, subprocess, sys, time
import pytest
from _harness import E

sys.path.insert(0, os.path.join(E, 'ops'))
import cyc24_outside as O, cyc24_read as R
import test_x22_cyc24_rules as X
from test_x29_cyc24r_rules import RUN as RUN3
A = 'human_study/al_v2'; G = A + '/gap_1208'; CD = A + '/pilot_cyc24G/p094'
RUN = RUN3.replace("t = [35.5 + 0.05 * i for i in range(1, 321)]; ", "L = json.load(open(os.path.join(cd, 'relay_legs.json')))['legs'][leg]; t = [L['t0'] + 0.05 * i for i in range(1, 321)]; ").replace('t_last=51.5 if ok', "t_last=L['t1'] if ok")


@pytest.fixture
def tree(tmp_path):
    """p094 with segments 1 and 2 still to run; the record of run A is the real launch record"""
    r = str(tmp_path / 't'); cd = os.path.join(r, CD); src = os.path.join(r, A, R.SRC_CLS, 'p094_gpu3'); real = os.path.join(R.paths('p094')[1], 'launch.json')
    if not os.path.isfile(real): pytest.skip('the stored run A is not on the disk')
    os.makedirs(os.path.join(r, G)); os.makedirs(src); os.makedirs(cd); shutil.copy(real, src); shutil.copy(real, os.path.join(r, 'run_a_launch.json'))
    open(os.path.join(src, 'C3pot.txt'), 'w').write('*Step  = 1\n*Time  = 3.5\n*Data  = x\n1,0,0,0,0,0,0\n')
    for d in (src, cd): open(os.path.join(d, 'case.dmp'), 'w').write('checkpoint')
    legs = {}
    for k in (1, 2, 3):
        t0, t1 = R.seg_limits(k)
        for s in ('', 'b'):
            l = 'S%d%s' % (k, s); wd = os.path.join(cd, 'w_' + l); os.makedirs(wd)
            for f in O.INPUTS: open(os.path.join(wd, f), 'w').write('input %d %s' % (k, f))
            legs[l] = dict(segment=k, t0=t0, t1=t1, archive='../x.dmp', restart_sha256=O.sha(os.path.join(wd, 'restart.feb')), curve_points=['%r,%r' % (t0 + 0.5 * i, [0.0, 0.8, 0.0, -1.0][i % 4]) for i in range(33)])
    json.dump(dict(study='CYC24', legs=legs, gates={'x': True}, source_checkpoint_sha256=O.sha(os.path.join(cd, 'case.dmp'))), open(os.path.join(cd, 'relay_legs.json'), 'w'))
    open(os.path.join(r, 'run.py'), 'w').write(RUN); open(os.path.join(r, 'driver.txt'), 'w').write('card query failed'); return r


def sh(*a, **env): return subprocess.run(a, capture_output=True, text=True, env=dict(os.environ, **env))
def starts(r): f = os.path.join(r, 'starts'); return open(f).read().split() if os.path.exists(f) else []
def mode(r, leg, m): open(os.path.join(r, 'mode_' + leg), 'w').write(m)
def has(r, f): return os.path.exists(os.path.join(r, CD, f))


def lane(r, **env):
    sh('bash', os.path.join(E, 'ops/cyc24_lane.sh'), 'p094', CYC24_DRY='1', CYC24_ROOT=r, CYC24_RUN='%s %s/run.py' % (sys.executable, r), **dict(dict(CYC24_LOCK_S='3'), **env))
    return open(os.path.join(r, G, 'lane_cyc24_p094.log')).read()


def note(r, leg, kind='gpu', ev=None): return sh(sys.executable, os.path.join(E, 'ops/cyc24_outside.py'), 'record', os.path.join(r, CD), leg, kind, '--why', 'x', '--reads', 'none known', '--evidence', ev or os.path.join(r, 'driver.txt'))


def stopped(r, leg='S1'):
    """a leg as a machine restart leaves it"""
    open(os.path.join(r, CD, 'started_at_' + leg), 'w').write(str(time.time())); shutil.copy(os.path.join(r, 'run_a_launch.json'), os.path.join(r, CD, 'launch_%s.json' % leg))


def log(r, leg, n, extra=''): open(os.path.join(r, CD, 'w_' + leg, 'case.log'), 'w').write('===== beginning time step 3 : 4.25 =====\n' + ' Nonlinear solution status: x\n' * n + extra)


def test_names_go_on_past_the_second_start():
    assert O.names(3)[:4] == ('S3', 'S3b', 'S3c', 'S3d') and O.previous('S3') is None and O.previous('S3b') == 'S3' and O.following('S3b') == 'S3c' and O.following('S3z') is None
    assert len(set(R.LEGS)) == 78 and all(R.seg_of(l) == int(l[1]) for l in R.LEGS)


def test_three_outside_stops_of_one_segment_then_the_whole_chain(tree):
    stopped(tree, 'S1'); t = lane(tree); assert 'ALERT NO_OUTSIDE_RECORD_S1' in t and not starts(tree), t
    for a, b in (('S1', 'S1b'), ('S1b', 'S1c'), ('S1c', 'S1d')):
        if a != 'S1': stopped(tree, a)
        n = note(tree, a); assert n.returncode == 0, n.stdout + n.stderr
        assert os.path.exists(os.path.join(tree, G, 'cyc24_hold_p094')) and has(tree, 'w_%s/restart.feb' % b)
    t = lane(tree); assert starts(tree) == ['S1d', 'S2', 'S3'] and 'LANE DONE p094: three segments computed, each with a gated end' in t, t
    assert json.load(open(os.path.join(tree, CD, 'handover_S1.json')))['from_leg'] == 'S1d'


@pytest.mark.parametrize('m, env', [('abnormal', {}), ('badrot', {}), ('killed', {}), ('norecord', {}), ('hang', dict(CYC24_CAP='2'))])
def test_an_end_by_itself_without_a_record_is_never_started_again(m, env, tree):
    mode(tree, 'S1', m); assert 'CYC24 LANE DONE p094' in lane(tree, **env); lane(tree); assert starts(tree) == ['S1']


def test_memory_taken_by_another_job_reopens_the_lane(tree):
    mode(tree, 'S1', 'abnormal'); assert 'LANE DONE p094' in lane(tree); log(tree, 'S1', 3)
    assert note(tree, 'S1', 'gpu_memory').returncode != 0 and not has(tree, 'OUTSIDE_S1.json')                          # no failed allocation in the log: the solver ended by itself
    log(tree, 'S1', 3, 'cuDSS: ALLOC_FAILED\n'); assert note(tree, 'S1', 'gpu_memory').returncode == 0
    f = os.path.join(tree, G, 'lane_cyc24_p094.log'); assert 'LANE WAS DONE p094' in open(f).read() and 'LANE DONE p094' in open(f + '.before_outside_S1').read()
    t = lane(tree); assert starts(tree) == ['S1', 'S1b', 'S2', 'S3'] and 'LANE DONE p094: three segments' in t, t
    assert R.used_leg(os.path.join(tree, CD), 1) == 'S1b'


@pytest.mark.parametrize('per_iteration, ok', [(0.43, False), (0.8599, False), (0.8601, True), (4.4, True)])
def test_the_cap_counts_as_outside_only_when_the_solver_was_twice_as_slow(per_iteration, ok, tree):
    stopped(tree); log(tree, 'S1', 1000); cap = os.path.join(tree, CD, 'TIME_CAP_S1'); open(cap, 'w').write('x'); t0 = 1.7e9; open(os.path.join(tree, CD, 'started_at_S1'), 'w').write(str(t0)); os.utime(cap, (t0 + 1000 * per_iteration,) * 2)
    assert note(tree, 'S1', 'gpu').returncode != 0 and note(tree, 'S1', 'restart').returncode != 0                       # a capped leg has one kind only
    assert (note(tree, 'S1', 'gpu_slow').returncode == 0) is ok and has(tree, 'OUTSIDE_S1.json') is ok and R.OUT.valid(os.path.join(tree, CD), 'S1')[0] is ok


def test_refusals_write_no_record(tree):
    no = lambda *a, **k: (note(tree, *a, **k).returncode != 0) and not has(tree, 'OUTSIDE_S1.json')
    assert no('S1')                                                                                                      # never started
    stopped(tree); empty = os.path.join(tree, 'empty'); open(empty, 'w').close(); own = os.path.join(tree, CD, 'stderr_S1.log'); open(own, 'w').write('x')
    assert no('S1', ev=empty) and no('S1', ev=empty + 'x') and no('S1', ev=own)
    f = os.path.join(tree, CD, 'w_S1/cage_nodes.txt'); open(f, 'w').write('x'); os.utime(f, (2e9, 1.9e9)); assert no('S1')     # opened after its last write
    os.utime(f, (1.8e9, 1.9e9)); assert note(tree, 'S1').returncode == 0 and note(tree, 'S1').returncode != 0             # a record is written once
    json.dump(dict(normal=True), open(os.path.join(tree, CD, 'resources_S1b.json'), 'w')); stopped(tree, 'S1b'); assert note(tree, 'S1b').returncode != 0     # ended normally


def test_a_running_leg_is_refused(tree):
    stopped(tree); q = subprocess.Popen(['sleep', '30'], cwd=os.path.join(tree, CD, 'w_S1'))
    try: assert note(tree, 'S1').returncode != 0 and not has(tree, 'OUTSIDE_S1.json')
    finally: q.kill(); q.wait()


def test_p110_segment_3_stays_with_its_registered_second_computation(tree):
    cd = os.path.join(tree, A, 'pilot_cyc24G/p110'); shutil.copytree(os.path.join(tree, CD), cd); open(os.path.join(cd, 'started_at_S3'), 'w').write('0')
    assert 'CYC24R' in O.state_problem(cd, 'S3', 'gpu', O.measure(cd, 'S3')) and O.state_problem(os.path.join(tree, CD), 'S3', 'gpu', {}) == 'the leg was never started'


def test_a_record_that_no_longer_holds_sets_nothing_aside(tree):
    stopped(tree); assert note(tree, 'S1').returncode == 0; cd = os.path.join(tree, CD); assert O.valid(cd, 'S1') == (True, '')
    assert R.prestart('p094', 'S1b', tree)['checks'][KEY] and not R.prestart('p094', 'S1c', tree)['checks'][KEY]
    open(os.path.join(cd, 'outside_S1/1_driver.txt'), 'a').write('x'); assert not O.valid(cd, 'S1')[0] and not R.prestart('p094', 'S1b', tree)['checks'][KEY]
    lane(tree); assert not starts(tree)


KEY = 'further start only after every earlier start has a valid record of a stop from outside (amendment 6)'
AL = dict(record='killed', gate=False)
CASES = {        # S3 and S3b set aside, S3c complete: (peaks of S3, peaks of S3b, mechanism of S3b, records that do not hold, verdict)
    'all under the band': ({}, {}, True, (), R.PASS), 'first stop over the limit': (dict(c17e=1.2), {}, True, (), R.FAIL), 'second stop over the limit': ({}, dict(c18f=1.0501), True, (), R.FAIL),
    'second stop in the band': ({}, dict(c18f=0.97), True, (), R.OPEN), 'second stop over, mechanism fails': ({}, dict(c18f=1.2), False, (), R.PASS), 'a record does not hold': ({}, {}, True, ('S3b',), R.NOANS)}


@pytest.mark.parametrize('name', sorted(CASES))
@pytest.mark.parametrize('ended', [False, True])          # False: no end record (machine or driver); True: an end record that is not normal (card memory)
def test_every_set_aside_leg_counts_and_never_helps_a_pass(name, ended, tmp_path, monkeypatch):
    a, b, mech, broken, want = CASES[name]; how = AL if ended else X.OUT
    legs = dict(S1=X.leg(1), S2=X.leg(2), S3=X.leg(3, X.seg_peaks(3, upto=3, **a), **how), S3b=X.leg(3, X.seg_peaks(3, upto=3, **b), mech=mech, **how), S3c=X.leg(3))
    cd = os.path.join(str(tmp_path), 'case'); real = X.route
    monkeypatch.setattr(R.OUT, 'valid', lambda c, l: (l in ('S3', 'S3b') and l not in broken, 'stand-in')); mk = os.makedirs
    def made(p, *x, **k):
        mk(p, *x, **k)
        if os.path.basename(p) in ('w_S3', 'w_S3b'): json.dump(dict(kind='gpu'), open(os.path.join(cd, 'OUTSIDE_%s.json' % os.path.basename(p)[2:]), 'w'))
    monkeypatch.setattr(os, 'makedirs', made); r = real(R, tmp_path, legs, monkeypatch); assert r['verdict'] == want, (r['verdict'], r['verdict_reason'], r['read_errors'])
    if not broken: assert r['used_legs'][3] == 'S3c' and set(r['other_started_legs']) == {'S3', 'S3b'} and all('amendment 6' in o['how'] for o in r['other_started_legs'].values())
    else: assert any('does not hold' in e for e in r['read_errors'])
