"""Evaluation-state filter of the verdict read-out (biocage-evo/methods/e03_mu_req.py: filter_rows).

Fixed errors behind these properties (DECISIONS 2026-11-02; standing rule 'evaluation states'):
  - solver micro-steps (dt < 1e-4) were used as evaluation states: spurious inertia of the slow-dynamic analysis entered the read-out;
  - states whose driven rigid body was not in balance (moment residual > 2 % of the target) were used (p062 extension: 1360 N mm
    read against 1535 from the neighbours);
  - an isolated moment spike was used (p100 LB_right 171 -> 6798 -> 438 N mm);
  - the first spike rule dropped legitimate ramps as a block and let one spike cascade into its neighbours.
EXEMPLAR of the test pattern: property written once with the implementation as an argument, run on the production function
(must hold for generated inputs) and on a buggy twin (must be caught).
"""
import os
import pytest
from hypothesis import given, strategies as st
from _harness import E, load_module, assert_catches

e03 = load_module(os.path.join(E, 'methods', 'e03_mu_req.py'), extra_sys_path=(os.path.join(E, 'common'),))
MT = 1500.0                                              # target moment, N mm
T0 = 3.5


def ramp(n, slope, start, dts):
    """Rows [(t, M)] of a linear moment ramp that starts at `start` and changes by `slope` per unit time."""
    rows, t = [], T0
    for k in range(n):
        t += dts[k]; rows.append((round(t, 9), start + slope * (t - T0)))
    return rows


steps = st.lists(st.floats(0.01, 0.05), min_size=6, max_size=30)
micro = st.floats(1e-7, 9e-5)


# ---- the properties, written once -------------------------------------------------------------------------------------------------
def prop_no_micro_step_kept(impl, rows):
    kept, invalid = impl(rows, T0, MT)
    assert all(dt >= e03.DT_MIN for _, dt, _ in kept), 'a micro-step state (dt < DT_MIN) is used as an evaluation state'
    assert len(kept) + len(invalid) == len(rows), 'states were lost or duplicated by the filter'


def prop_unbalanced_state_dropped(impl, rows, dyn):
    kept, _ = impl(rows, T0, MT, dyn=dyn)
    bad = {t for t, (m_rb, _) in dyn.items() if m_rb > e03.DYN_M * MT}
    assert not bad & {t for t, _, _ in kept}, 'a state with a rigid-body moment residual above 2 % of the target is used'


def prop_clean_ramp_fully_kept(impl, rows):
    kept, invalid = impl(rows, T0, MT)
    assert not invalid and len(kept) == len(rows), f'a clean linear ramp lost states: {invalid[:3]}'


def prop_single_spike_removed_neighbours_kept(impl, rows, k, spike):
    rows = list(rows); t, m = rows[k]; rows[k] = (t, m + spike)
    kept, invalid = impl(rows, T0, MT)
    kept_t = {t_ for t_, _, _ in kept}
    assert t not in kept_t, 'an isolated moment spike is used as an evaluation state'
    assert {r[0] for r in rows} - {t} <= kept_t, 'one spike removed its neighbours as well (cascade / block drop)'


# ---- buggy twins: the original mistakes --------------------------------------------------------------------------------------------
def twin_no_filter(rows, t0, Mt, dyn=None, Fref=None):
    """Before 2026-11-02: every logged state was an evaluation state."""
    out, tp = [], t0
    for t, m in rows: out.append((t, t - tp, m)); tp = t
    return out, []


def twin_block_drop(rows, t0, Mt, dyn=None, Fref=None):
    """First spike rule: once a row jumps, it and every later row are dropped."""
    out, inv, tp, dead = [], [], t0, False
    for t, m in rows:
        if out and abs(m - out[-1][2]) > 0.5 * Mt: dead = True
        (inv if dead else out).append([t, t - tp, m, 'jump'] if dead else (t, t - tp, m)); tp = t
    return out, inv


# ---- production code must satisfy the properties -----------------------------------------------------------------------------------
@pytest.mark.fe('FE-171')
@given(dts=steps, slope=st.floats(200, 3000), where=st.data())
def test_micro_steps_never_used(dts, slope, where):
    dts = list(dts); k = where.draw(st.integers(1, len(dts) - 1)); dts[k] = where.draw(micro)
    prop_no_micro_step_kept(e03.filter_rows, ramp(len(dts), slope, 0.0, dts))


@pytest.mark.fe('FE-179')
@given(dts=steps, slope=st.floats(200, 3000), where=st.data())
def test_unbalanced_states_never_used(dts, slope, where):
    rows = ramp(len(dts), slope, 0.0, dts)
    dyn = {t: (where.draw(st.sampled_from([0.0, 5.0, 29.0, 31.0, 200.0, 3000.0])), 0.0) for t, _ in rows}
    prop_unbalanced_state_dropped(e03.filter_rows, rows, dyn)


@pytest.mark.fe('FE-173')
@given(dts=steps, slope=st.floats(-3000, 3000).filter(lambda s: abs(s) > 50), start=st.floats(-400, 400))
def test_clean_ramp_never_loses_states(dts, slope, start):
    """Includes ramps that start on the other side of zero (the sign crossing at the start of an extension window)."""
    prop_clean_ramp_fully_kept(e03.filter_rows, ramp(len(dts), slope, start, dts))


@pytest.mark.fe('FE-173')
@given(dts=steps, slope=st.floats(200, 3000), where=st.data())
def test_isolated_spike_removed_without_cascade(dts, slope, where):
    rows = ramp(len(dts), slope, 0.0, dts)
    k = where.draw(st.integers(2, len(rows) - 2))
    mag = max(3.0 * MT, 4.0 * abs(rows[k][1]))               # far above max(JUMP_ABS x target, JUMP_REL x |predicted|)
    prop_single_spike_removed_neighbours_kept(e03.filter_rows, rows, k, where.draw(st.sampled_from([mag, -mag])))


# ---- the properties must catch the original bugs -----------------------------------------------------------------------------------
W_DTS = [0.02] * 12
W_ROWS = ramp(12, 1500.0, 0.0, W_DTS)


def test_properties_catch_the_original_bugs():
    dts = list(W_DTS); dts[5] = 5e-5
    assert_catches(prop_no_micro_step_kept, twin_no_filter, ramp(12, 1500.0, 0.0, dts))
    assert_catches(prop_unbalanced_state_dropped, twin_no_filter, W_ROWS, {W_ROWS[6][0]: (184.0, 0.0)})    # p062: M_rb 184 N mm
    assert_catches(prop_single_spike_removed_neighbours_kept, twin_no_filter, W_ROWS, 6, 6000.0)
    assert_catches(prop_single_spike_removed_neighbours_kept, twin_block_drop, W_ROWS, 6, 6000.0)
