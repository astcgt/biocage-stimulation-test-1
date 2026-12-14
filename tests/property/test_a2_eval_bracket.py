"""Evaluation point of a moment window and the friction score (biocage-evo/methods/e03_mu_req.py: target_bracket, lerp, rb_rows,
dyn_residuals, rigid_drive_rows, mu_limit).

Fixed errors behind these properties:
  FE-162  metrics were taken at the first output state past the 1.5 N m target, so they scaled with the overshoot (4-13 %);
  FE-129  a read-out took the Mx column of C3pot.txt for the force Fz (column picked by index, not by the declared data order);
  FE-151  drive.txt logged a literal 0 moment in the full model: a zero series must never count as 'target reached';
  FE-132  the first fixation score saturated at the first violation and could not rank designs; the score is now the friction
          coefficient needed to hold (mu_limit), which must grow with the load without a ceiling.
The state filter itself (FE-171 / FE-173 / FE-179) is covered by test_eval_state_filter.py.
"""
import glob, json, math, os, tempfile
import numpy as np
import pytest
from hypothesis import given, settings, strategies as st
from _harness import E, RES, load_module, assert_catches

e03 = load_module(os.path.join(E, 'methods', 'e03_mu_req.py'), extra_sys_path=(os.path.join(E, 'common'),))
MT = 1500.0                                              # target moment, N mm
DOFS = ('Rx', 'Ry', 'Rz'); DECOY = 7777.0                # a column read by mistake gives a moment far past the target
RB_COLS = ('x', 'y', 'z', 'thx', 'thy', 'thz', 'Fx', 'Fy', 'Fz', 'Mx', 'My', 'Mz')     # data order declared in C3pot.txt


# ---- generated run directories ----------------------------------------------------------------------------------------------------
def write_drive(d, times, joints):
    """drive.txt (rigid_connector_data). joints: {joint id: function t -> [RCFx, RCFy, RCFz, RCMx, RCMy, RCMz]}."""
    with open(os.path.join(d, 'drive.txt'), 'w') as f:
        for k, t in enumerate(times):
            f.write(f'*Step  = {k + 1}\n*Time  = {t!r}\n*Data  = RCFx;RCFy;RCFz;RCMx;RCMy;RCMz\n')
            for j, fn in joints.items(): f.write(','.join([str(j)] + [repr(float(v)) for v in fn(t)]) + '\n')


def write_c3pot(d, table):
    """C3pot.txt (rigid_body_data). table: {t: {column name: value}}."""
    with open(os.path.join(d, 'C3pot.txt'), 'w') as f:
        for k, t in enumerate(sorted(table)):
            f.write(f'*Step  = {k + 1}\n*Time  = {t!r}\n*Data  = ' + ';'.join(RB_COLS) + '\n')
            f.write(','.join(['2'] + [repr(float(table[t][c])) for c in RB_COLS]) + '\n')


def sample_times(t0, t_peak, dts):
    """Output times of one window: irregular steps, the last state at the window peak."""
    out, t = [], t0
    for dt in dts:
        t += dt
        if t >= t_peak - 0.012: break
        out.append(round(t, 9))
    return out + [t_peak]


def build(root, wins, route='joint'):
    """wins: [dict(dof, sign, slope, dts)], window i driven by joint i + 1 on a linear ramp M = sign * slope * (t - t0).
    -> (case dir, schedule, {window name: (time at which |M| equals the target, sign, slope, t0)})."""
    d = tempfile.mkdtemp(dir=root); sch = dict(control='rotation', target_moment_Nmm=MT, windows=[]); times, truth, joints = [], {}, {}
    for i, w in enumerate(wins):
        t0, tp = 3.5 + i, 4.0 + i; times += sample_times(t0, tp, w['dts'])
        sch['windows'].append(dict(name=f'w{i}', dof=w['dof'], t0=t0, t_peak=tp, t1=tp))
        truth[f'w{i}'] = (t0 + MT / w['slope'] if w['slope'] else None, w['sign'], w['slope'], t0)
        def row(t, w=w, t0=t0):
            v = [DECOY] * 6; v[3 + DOFS.index(w['dof'])] = w['sign'] * w['slope'] * (t - t0); return v
        joints[i + 1] = row
    if route == 'joint': write_drive(d, times, joints)
    else:                                                # route E: no joint; the drive moment is MINUS the C3 pot reaction
        json.dump(dict(window_drive_mode='rigid_relative'), open(os.path.join(d, 'window_drive.json'), 'w'))
        w = wins[0]; col = 'M' + w['dof'][1].lower()
        write_c3pot(d, {t: dict({c: DECOY for c in RB_COLS}, **{col: -w['sign'] * w['slope'] * (t - 3.5)}) for t in times})
    return d, sch, truth


window = st.fixed_dictionaries(dict(dof=st.sampled_from(DOFS), sign=st.sampled_from([1.0, -1.0]), slope=st.floats(3300.0, 9000.0),
                                    dts=st.lists(st.floats(0.012, 0.08), min_size=4, max_size=40)))


# ---- the properties, written once -------------------------------------------------------------------------------------------------
def prop_metrics_at_target(impl, cd, sch, truth):
    """A ramp that crosses the target is evaluated AT the target, whatever the output sampling."""
    out = impl(cd, sch)
    for name, (t_star, sign, slope, t0) in truth.items():
        r = out[name]
        assert r['reached'], f'{name}: the ramp crosses the target but the window is not reached'
        assert abs(r['t'] - t_star) < 1e-7, f'{name}: evaluation time {r["t"]} is not the target crossing {t_star} (overshoot)'
        assert r['M'] == sign * MT, f'{name}: the reported moment {r["M"]} is not the signed target'
        assert 0.0 < r['frac'] <= 1.0 and r['t_a'] < r['t'] <= r['t_b'] + 1e-12, f'{name}: the bracket does not contain the evaluation time'
        assert abs(r['M_a']) < MT <= abs(r['M_b']), f'{name}: the two states do not bracket the target'
        g = lambda t: dict(slip=2e-4 * slope * (t - t0), wrench=[sign * slope * (t - t0), 5.0], note='x')     # metrics linear in M
        m = e03.lerp(g(r['t_a']), g(r['t_b']), r['frac'])
        assert abs(m['slip'] - 2e-4 * MT) < 1e-7 and abs(abs(m['wrench'][0]) - MT) < 1e-4, f'{name}: metric scales with the overshoot'


def prop_zero_or_low_drive_not_reached(impl, cd, sch, truth):
    """A moment series that stays below the target (a literal-zero log included) is never 'reached'; it is read at its last state."""
    out = impl(cd, sch)
    for name, (_, sign, slope, t0) in truth.items():
        r = out[name]; t_last = sch['windows'][0]['t_peak']
        assert not r['reached'], f'{name}: a drive series below the target counts as reached'
        assert r['frac'] == 0.0 and r['t'] == r['t_a'] == r['t_b'] == t_last and r['M'] == pytest.approx(sign * slope * (t_last - t0), abs=1e-9)


def prop_columns_by_declared_order(reader, cd, table):
    """Force and moment residuals come from the columns that the file declares (Fx;Fy;Fz;Mx;My;Mz), for any content."""
    times = sorted(table); dyn, fz = reader(cd, times)
    want = float(np.median([table[t]['Fz'] for t in times]))
    assert fz == pytest.approx(want, abs=1e-9), 'the follower force is not read from the Fz column'
    for t in times:
        r = table[t]
        assert dyn[t][0] == pytest.approx(math.sqrt(r['Mx'] ** 2 + r['My'] ** 2 + r['Mz'] ** 2), abs=1e-9), 'moment residual from wrong columns'
        assert dyn[t][1] == pytest.approx(math.hypot(r['Fx'], r['Fy']) + abs(r['Fz'] - want), abs=1e-9), 'force residual from wrong columns'


def prop_score_ranks_without_ceiling(score, n_side, N, Q, ang, lam):
    """Flat face, uniform pressure N, shear Q: the score is finite, lies in [Q / N, Q / (N cos(pi / 16))] and is proportional to the
    load, so two designs with different demand never get the same score, however far past a pass limit they are."""
    g = (np.arange(n_side) + 0.5) / n_side - 0.5; X, Y = np.meshgrid(g, g); m = n_side * n_side
    r = np.c_[X.ravel(), Y.ravel(), np.zeros(m)]; n = np.tile([0.0, 0.0, 1.0], (m, 1)); P = np.full(m, N / m)
    F = np.array([Q * math.cos(ang), Q * math.sin(ang), 0.0]); mu1 = score(r, n, P, F, np.zeros(3)); mu2 = score(r, n, P, lam * F, np.zeros(3))
    assert math.isfinite(mu1) and math.isfinite(mu2), 'the score is not finite on a compressed face'
    assert Q / N * (1 - 1e-6) <= mu1 <= Q / N / math.cos(math.pi / 16) * (1 + 1e-6), f'score {mu1} outside the analytic bounds of Q / N = {Q / N}'
    assert mu2 == pytest.approx(lam * mu1, rel=1e-6), f'the score does not grow with the load ({mu1} -> {mu2} for load x {lam}): it cannot rank'


# ---- buggy twins: the original mistakes --------------------------------------------------------------------------------------------
def twin_first_state_past_target(cd, sch):
    """Before 2026-11-02: the evaluation state was the first logged state past the target."""
    return {k: dict(v, t=v['t_b'], frac=1.0, M=v['M_b']) if v['reached'] else v for k, v in e03.target_bracket(cd, sch).items()}


def twin_peak_rule(cd, sch):
    """Load-control rule applied to a rotation window: the window peak is taken as reached without looking at the logged moment."""
    return {w['name']: dict(e03.target_bracket(cd, sch)[w['name']], reached=True) for w in sch['windows']}


def prod_residuals(cd, times): return e03.dyn_residuals(e03.rb_rows(cd), times)


def twin_fz_from_mx_column(cd, times):
    """2026-10-22: column 11 (Mx) of C3pot.txt was read as the force Fz (one column too far)."""
    rb = e03.rb_rows(cd); return e03.dyn_residuals({t: v[:8] + [v[9]] + v[9:] for t, v in rb.items()}, times)


def twin_saturating_score(r, n, P, F, M):
    """A pass / fail style score: every design past the limit gets the limit value (the ISO completion score stopped at the first violation)."""
    return min(e03.mu_limit(r, n, P, F, M), 0.2)


# ---- production code must satisfy the properties -----------------------------------------------------------------------------------
@pytest.mark.fe('FE-162')
@settings(max_examples=60)
@given(wins=st.lists(window, min_size=1, max_size=3))
def test_metrics_interpolated_at_target_for_any_sampling(tmp_path, wins):
    """Several windows, each on its own joint and rotation axis, both signs; the other five columns hold a decoy value."""
    prop_metrics_at_target(e03.target_bracket, *build(tmp_path, wins))


@pytest.mark.fe('FE-162')
@pytest.mark.fe('FE-129')
@settings(max_examples=40)
@given(w=window)
def test_metrics_at_target_from_the_rigid_body_reaction(tmp_path, w):
    """Windows driven by a prescribed relative rotation: the drive moment is minus the reaction in the M column of the driven axis."""
    prop_metrics_at_target(e03.target_bracket, *build(tmp_path, [w], route='rigid'))


@pytest.mark.fe('FE-162')
@given(a=st.floats(-1e3, 1e3), b=st.floats(-1e3, 1e3), va=st.lists(st.floats(-1e3, 1e3), min_size=1, max_size=4), f=st.floats(0, 1), data=st.data())
def test_lerp_is_linear_between_the_bracket_states(a, b, va, f, data):
    vb = data.draw(st.lists(st.floats(-1e3, 1e3), min_size=len(va), max_size=len(va)))
    A, B = dict(x=a, v=va, tag='a', flag=True, n=None), dict(x=b, v=vb, tag='b', flag=False, n=3.0)
    m = e03.lerp(A, B, f)
    assert m['x'] == pytest.approx(a + f * (b - a), abs=1e-9) and m['v'] == pytest.approx([p + f * (q - p) for p, q in zip(va, vb)], abs=1e-9)
    assert (m['tag'], m['flag'], m['n']) == ('a', True, None), 'a value that is not a number must come from the first state unchanged'
    assert e03.lerp(A, B, 0.0) == A and e03.lerp(A, B, 1.0)['x'] == pytest.approx(b)


@pytest.mark.fe('FE-151')
@settings(max_examples=60)
@given(dof=st.sampled_from(DOFS), sign=st.sampled_from([1.0, -1.0]), slope=st.sampled_from([0.0, 0.0, 1.0, 400.0, 2999.0]),
       dts=st.lists(st.floats(0.012, 0.08), min_size=4, max_size=40))
def test_zero_or_low_drive_series_never_counts_as_reached(tmp_path, dof, sign, slope, dts):
    """slope 0 is the literal-zero drive log of the full model (2026-10-29); 2999 N mm per unit time ends 0.5 N mm below the target."""
    prop_zero_or_low_drive_not_reached(e03.target_bracket, *build(tmp_path, [dict(dof=dof, sign=sign, slope=slope, dts=dts)]))


@pytest.mark.fe('FE-129')
@settings(max_examples=60)
@given(rows=st.lists(st.lists(st.floats(-5e3, 5e3), min_size=12, max_size=12), min_size=1, max_size=12))
def test_c3pot_columns_follow_the_declared_data_order(tmp_path, rows):
    d = tempfile.mkdtemp(dir=tmp_path); table = {round(3.5 + 0.05 * (k + 1), 9): dict(zip(RB_COLS, v)) for k, v in enumerate(rows)}
    write_c3pot(d, table); prop_columns_by_declared_order(prod_residuals, d, table)
    rr = e03.rigid_drive_rows(d, dict(windows=[{}, {}]))                                 # route E rows: forces as logged, moments negated
    for t, by_joint in rr:
        r = table[t]
        assert by_joint[1][1:] == by_joint[2][1:] == [r['Fx'], r['Fy'], r['Fz'], -r['Mx'], -r['My'], -r['Mz']]


@pytest.mark.fe('FE-132')
@settings(max_examples=40)
@given(n_side=st.integers(2, 5), N=st.floats(20.0, 500.0), ratio=st.floats(0.01, 3.0), ang=st.floats(0, 2 * math.pi), lam=st.floats(1.05, 20.0))
def test_friction_score_grows_with_the_load_without_a_ceiling(n_side, N, ratio, ang, lam):
    """ratio = Q / N up to 3: far past any friction coefficient that passes (0.2 - 0.35)."""
    prop_score_ranks_without_ceiling(e03.mu_limit, n_side, N, ratio * N, ang, lam)


def zero_drive_windows(result):
    """Windows of one e04 result whose logged drive moment is literally zero although states were logged."""
    return [w for w, r in result.get('windows', {}).items() if isinstance(r, dict) and (r.get('window_check') or {}).get('n_rows', 0) > 0
            and r.get('M_at_target') == 0 and not r.get('target_reached')]


@pytest.mark.data
@pytest.mark.fe('FE-151')
def test_no_existing_window_result_rests_on_a_zero_drive_log():
    files = sorted(glob.glob(os.path.join(RES, 'split', '*.e04.json')))
    if not files: pytest.skip('no split e04 result files under biocage-evo/results/method/split')
    bad = [(os.path.basename(f), w) for f in files for w in zero_drive_windows(json.load(open(f)))]
    assert not bad, f'{len(bad)} window result(s) were evaluated on a literal-zero drive log: {bad[:5]}'
    assert zero_drive_windows(dict(windows=dict(flexion=dict(target_reached=False, M_at_target=0.0, window_check=dict(n_rows=12, n_invalid=0))))) == ['flexion']


# ---- the properties must catch the original bugs -----------------------------------------------------------------------------------
@pytest.mark.fe('FE-162')
@pytest.mark.fe('FE-151')
@pytest.mark.fe('FE-129')
@pytest.mark.fe('FE-132')
def test_properties_catch_the_original_bugs(tmp_path):
    dts = [0.05] * 12
    case = build(tmp_path, [dict(dof='Ry', sign=1.0, slope=3300.0, dts=dts)])            # crossing at 3.9545, first state past it 4.0
    assert_catches(prop_metrics_at_target, twin_first_state_past_target, *case)
    assert_catches(prop_zero_or_low_drive_not_reached, twin_peak_rule, *build(tmp_path, [dict(dof='Ry', sign=1.0, slope=0.0, dts=dts)]))
    d = tempfile.mkdtemp(dir=tmp_path); table = {3.55: dict(zip(RB_COLS, [0, 0, 0, 0, 0, 0, 1.0, 2.0, -100.0, 40.0, 5.0, 6.0]))}
    write_c3pot(d, table); assert_catches(prop_columns_by_declared_order, twin_fz_from_mx_column, d, table)
    assert_catches(prop_score_ranks_without_ceiling, twin_saturating_score, 3, 100.0, 60.0, 0.3, 2.0)
