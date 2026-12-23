"""Relay of many-cycle windows, trial RELAYT (../biocage-evo/results/method/e10/RELAYT_PREREGISTRATION.md; PI pending item 82, option A).

Rules behind these properties (pre-registration of 2026-12-23):
  leg input      a leg's restart input is the built 8-cycle restart input with ONLY the declared edits: the number of time steps; for a later
                 leg also the archive name and a LoadData section that redefines the cycle curve with the deck's own points. A leg must start
                 and end at neutral (curve value 0), because the window drive is relative to the rotation at the start of the leg.
  launch         a leg is launched as scripts/5_compute/h47_restart_pilot.py launches a window, plus -dump=2 (checkpoint at the end of the leg).
  verdict        mechanism gate fails -> 不通過; comparison gate fails (other binary, read-out not reproduced) -> 無法判定; d1, d2, d3 <= TOL -> 通過; d1 <= REP and max(d2, d3) > TOL -> 不通過; otherwise 無法判定.
                 TOL = 0.007 mm = half of the smallest cycle-to-cycle change of p094 in its last four cycles; REP = TOL / 2.

How the production code is reached
  ops/relayt_build.py, ops/relay_run.py and ops/relayt_read.py are imported (each has a __main__ guard; none runs FEBio at import).
  The stored run A of p094 gives the real restart input and deck. Nothing is written outside pytest's temporary directory.
"""
import itertools, json, os, re, sys
import pytest
from _harness import E, HS

sys.path.insert(0, os.path.join(E, 'ops'))
import relayt_build as RB, relay_run as RR, relayt_read as RD

P = os.path.dirname(HS) if os.path.basename(HS) == 'human_study' else HS
SRC = os.path.join(RB.PLAT, RB.SRC)
needs_run_a = pytest.mark.skipif(not os.path.isfile(os.path.join(SRC, 'w_flexion', 'restart.feb')), reason='stored run A of p094 is not on this disk')


@pytest.fixture(scope='module')
def run_a():
    return open(os.path.join(SRC, 'w_flexion', 'restart.feb')).read(), RB.curve_points(open(os.path.join(SRC, 'case.feb')).read())


@needs_run_a
def test_leg_inputs_hold_only_the_declared_edits(run_a):
    base, pts = run_a
    for name, leg in RB.LEGS.items():
        t = RB.leg_text(base, leg, pts)
        assert RB.undo(t) == base, name
        assert '<time_steps>%d</time_steps>' % RB.n_steps(leg) in t
        assert ('<LoadData>' in t) == ('archive' in leg)
    assert RB.n_steps(RB.LEGS['T1']) == 400 and RB.n_steps(RB.LEGS['T2']) == 850
    assert RB.leg_text(base, RB.LEGS['T2'], pts) == RB.leg_text(base, RB.LEGS['T2b'], pts)


@needs_run_a
def test_redefined_curve_is_the_deck_curve_inside_the_leg_and_ends_at_neutral(run_a):
    base, pts = run_a
    t = RB.leg_text(base, RB.LEGS['T2'], pts)
    q = RB.curve_points(t.replace('<LoadData>', '').replace('</LoadData>', ''))
    assert [p[2] for p in q] == [p[2] for p in pts if 5.5 <= p[0] <= 9.5]          # the same text, so the same numbers to the last digit
    assert q[0][:2] == (5.5, 0.0) and q[-1][:2] == (9.5, 0.0)
    assert max(p[0] for p in q) < RB.LEGS['T2']['t1']                              # the hold after the last point is what shows the redefinition


@needs_run_a
@pytest.mark.parametrize('t0,t_to', [(5.6, 9.5), (5.5, 9.0), (6.0, 9.5), (5.5, 9.6)])
def test_a_leg_that_does_not_start_and_end_at_neutral_is_refused(run_a, t0, t_to):
    base, pts = run_a
    with pytest.raises(ValueError):
        RB.leg_text(base, dict(t0=t0, t1=9.75, curve_to=t_to, archive='../w_T1/leg_end.dmp'), pts)


@needs_run_a
def test_an_input_with_an_unexpected_step_count_is_refused(run_a):
    base, pts = run_a
    with pytest.raises(ValueError):
        RB.leg_text(base.replace('<time_steps>3200</time_steps>', '<time_steps>1200</time_steps>'), RB.LEGS['T1'], pts)


def test_leg_launch_is_the_h47_launch_plus_the_checkpoint_argument():
    src = open(os.path.join(RB.PLAT, 'scripts', '5_compute', 'h47_restart_pilot.py'), encoding='utf-8').read()
    m = re.search(r"cmd = \[(.*?)\]\n", src, flags=re.S)
    h47 = eval('[' + m.group(1) + ']', dict(cores=[3, 4, 5], FEBIO_FRIC='FEBIO', CNF='CNF'))
    mine = RR.command([3, 4, 5], 'FEBIO', 'CNF')
    assert [a for a in mine if a != '-dump=2'] == h47 and mine.count('-dump=2') == 1
    assert mine.index('-dump=2') > mine.index('restart.feb')
    # the environment block of the runner is the one of h47 (same names, same values)
    env = lambda s: re.search(r"env = dict\(os\.environ, (.*?)\n\s+LD_LIBRARY_PATH=libs, (.*?)\)\n", s, flags=re.S).groups()
    assert env(src) == env(open(os.path.join(E, 'ops', 'relay_run.py'), encoding='utf-8').read())


@pytest.mark.parametrize('d1,d2,d3', itertools.product([0.0, 0.0035, 0.0036, 0.007, 0.0071, 0.02], repeat=3))
def test_verdict_rule(d1, d2, d3):
    v, _ = RD.verdict(True, [d1, d2, d3])
    if max(d1, d2, d3) <= RD.TOL: assert v == '通過'
    elif d1 <= RD.REP and max(d2, d3) > RD.TOL: assert v == '不通過'
    else: assert v == '無法判定'
    assert RD.verdict(False, [d1, d2, d3])[0] == '不通過' and RD.verdict(False, [d1, d2, d3], False)[0] == '不通過'
    assert RD.verdict(True, [d1, d2, d3], False)[0] == '無法判定'          # a void comparison never passes and never fails the mechanism


def test_verdict_needs_every_number():
    assert RD.verdict(True, [0.001, None, 0.001])[0] == '無法判定'
    assert RD.TOL == 0.007 and RD.REP == RD.TOL / 2


def test_log_states_are_cut_at_the_time_limit_and_joined_in_order(tmp_path):
    a = tmp_path / 'a.txt'
    a.write_text(''.join('*Step  = %d\n*Time  = %g\n*Data  = x\n1,%d\n' % (i, 3.5 + 0.5 * i, i) for i in range(1, 30)))
    RD.copy_until(str(a), str(tmp_path / 'b.txt'), 5.5)
    RD.copy_until(str(a), str(tmp_path / 'b.txt'), 9.75, 'a')
    times = [float(l.split('=')[1]) for l in (tmp_path / 'b.txt').read_text().splitlines() if l.startswith('*Time')]
    assert times[:4] == [4.0, 4.5, 5.0, 5.5] and max(times) == 9.5 and len(times) == 4 + 12


def _c3(tmp_path, rows):
    p = tmp_path / 'C3pot.txt'
    p.write_text(''.join('*Step  = %d\n*Time  = %r\n*Data  = x;y;z;thx;thy;thz\n2,0,0,0,0,%r,0\n' % (i + 1, t, th) for i, (t, th) in enumerate(rows)))
    return str(p)


def test_rotation_gate_reads_every_logged_state_and_needs_no_state_at_a_round_time(tmp_path):
    """Amendment 1 of the pre-registration: the stepping is adaptive, so no logged state sits on t 6.0, 9.5 or 9.75."""
    neutral = -0.0083; redef = [(5.5, 0.0), (6.0, 0.8), (6.5, 0.0), (7.0, -1.0), (7.5, 0.0), (9.5, 0.0)]
    curve = lambda t: float(__import__('numpy').interp(t, [p[0] for p in redef], [p[1] for p in redef]))
    ts = [5.5 + 0.0137 * k for k in range(1, 311)]                                   # 5.5137 .. 9.747: never a round time
    good = _c3(tmp_path, [(t, neutral + RD.ROT * curve(t)) for t in ts])
    e, n = RD.rot_law(good, neutral, redef, 5.5, 9.5); assert n > 0 and e <= RD.ROT_TOL
    e, n = RD.rot_law(good, neutral, redef, 9.5, RD.T_END); assert n > 0 and e <= RD.ROT_TOL
    # the original curve goes on cycling after 9.5: a leg that followed it must be caught in the hold
    orig = redef[:-1] + [(9.5, 0.0), (10.0, 0.8)]
    bad = _c3(tmp_path, [(t, neutral + RD.ROT * float(__import__('numpy').interp(t, [p[0] for p in orig], [p[1] for p in orig]))) for t in ts])
    e, n = RD.rot_law(bad, neutral, redef, 9.5, RD.T_END); assert n > 0 and e > 1000 * RD.ROT_TOL
    e, n = RD.rot_law(bad, neutral, redef, 5.5, 9.5); assert e <= RD.ROT_TOL            # the cycles themselves are the same on both curves
    # one state off by 2e-6 rad in the cycles is caught; an empty interval gives no number (the gate then fails on n = 0)
    off = _c3(tmp_path, [(t, neutral + RD.ROT * curve(t) + (2e-6 if i == 40 else 0.0)) for i, t in enumerate(ts)])
    assert RD.rot_law(off, neutral, redef, 5.5, 9.5)[0] > RD.ROT_TOL
    assert RD.rot_law(good, neutral, redef, 20.0, 21.0) == (None, 0)


_REC = dict(normal=True, valid=True, archive_unchanged=True, stick_memory_logged=True, dump_ok=True, time_cap=False)


@pytest.mark.parametrize('second', ['T2', 'T2b'])
@pytest.mark.parametrize('key', ['normal', 'valid', 'archive_unchanged', 'stick_memory_logged', 'dump_ok', 'time_cap', 't_last'])
def test_second_leg_meets_the_same_conditions_as_the_first(second, key):
    """Registered mechanism gate: T1 ended normally, dropped no stiffness entry, wrote its checkpoint, left its source checkpoint unchanged and
    logged the stick-memory line; 'the second leg (T2 or T2b): the same conditions, and computed to t 9.75'. The read program had no check of
    the second leg's own checkpoint (layer-B audit D-20261223-37): a relay hands a leg over through that file."""
    good = {'T1': dict(_REC, t_last=5.5), 'T2': None, 'T2b': None}; good[second] = dict(_REC, t_last=RD.T_END)
    if second == 'T2b': good['T2'] = dict(_REC, normal=False, dump_ok=False, t_last=5.5)       # T2 ended before its first converged step
    g, l2 = RD.leg_gates(good); assert l2 == second and all(g.values()) and len(g) == 5
    for leg in ('T1', second):
        bad = {k: (dict(v) if v else v) for k, v in good.items()}
        bad[leg][key] = True if key == 'time_cap' else (9.0 if key == 't_last' else False)
        g, _ = RD.leg_gates(bad)
        if leg == 'T1' and key == 't_last': assert all(g.values())      # the end time of T1 is not read here (its checkpoint and the rotation gates cover it)
        else: assert not all(g.values()), (leg, key)
    assert not all(RD.leg_gates({'T1': good['T1'], 'T2': None, 'T2b': None})[0].values())      # no second leg at all


def test_built_trial_case_passed_its_gates():
    f = os.path.join(RB.PLAT, RB.CD, 'relay_legs.json')
    if not os.path.isfile(f): pytest.skip('the trial case is not built yet')
    rec = json.load(open(f))
    assert rec['gates'] and all(rec['gates'].values()), rec['gates']
    for name, leg in rec['legs'].items():
        t = open(os.path.join(RB.PLAT, RB.CD, 'w_' + name, 'restart.feb')).read()
        assert RB.undo(t) == open(os.path.join(RB.PLAT, RB.CD, 'w_flexion', 'restart.feb')).read(), name
