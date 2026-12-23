"""R19 class pin of the round-2 window class (scripts/8_audit/h37_qa_check.py: ROUTE_E, route_e_want).

Standing rule behind these properties
  PI pending item 89 (b), option A (decided 2026-12-23, class edit 2026-12-24): both round-2 friction classes name the marker
  BIOCAGE_WINDOWS_BY_RESTART in restart_env. R19 pinned the round-2 window class as "physio_relG + relative drive + mu 0.3 + full Newton" and
  failed on the marker. The pin now states the decided class in full. It must stay EXACT: the class with the marker passes; the class without
  the marker, with another value, with one more name in restart_env, or with any other key changed, fails. Every other row is as before.

How the production code is reached
  route_e_want() is a pure function of the class table and one row; the tests call it with a small made class table. One test (marked data)
  reads the live settings file. Nothing is written.
"""
import copy, json, os
import pytest
from hypothesis import given, settings, strategies as st
from _harness import HS
import test_a4_launch_guards as LG

h37 = LG.h37
A = 'human_study/al_v2/'; R2W = A + 'pilot_mu03_r2GrN/'; BASE = A + 'physio_relG/'
ROW = h37.ROUTE_E[R2W]
MARK = {'BIOCAGE_STICK_MEMORY': '1', 'BIOCAGE_WINDOWS_BY_RESTART': '1'}


def table():
    base = dict(mu=0.2, fsu='x', restart_env={'BIOCAGE_STICK_MEMORY': '1'}, window_min_residual=1e-4)
    return {BASE: base, R2W: dict(base, window_drive_mode='rigid_relative', mu=0.3, window_max_ups=0, restart_env=dict(MARK))}


def ok(classes, cls=R2W): return classes[cls] == h37.route_e_want(classes, h37.ROUTE_E[cls])


def test_the_decided_class_passes_the_pin():
    assert ROW['base'] == BASE and ROW['plus']['restart_env'] == MARK
    assert ok(table())


@pytest.mark.parametrize('env', [{'BIOCAGE_STICK_MEMORY': '1'},                                             # no marker: the class before the edit
                                 {'BIOCAGE_STICK_MEMORY': '1', 'BIOCAGE_WINDOWS_BY_RESTART': '0'},            # another value
                                 {'BIOCAGE_STICK_MEMORY': '0', 'BIOCAGE_WINDOWS_BY_RESTART': '1'},            # the law switch changed
                                 {'BIOCAGE_WINDOWS_BY_RESTART': '1'},                                         # the law switch missing
                                 dict(MARK, BIOCAGE_RIGID_STATIC_REST='1')])                                  # one more name
def test_any_other_restart_env_fails_the_pin(env):
    t = table(); t[R2W]['restart_env'] = env
    assert not ok(t)


@given(st.sampled_from(['mu', 'fsu', 'window_min_residual', 'window_drive_mode', 'window_max_ups']), st.sampled_from([0, 0.25, 'other', None]))
@settings(max_examples=40, deadline=None)
def test_any_other_key_changed_fails_the_pin(key, value):
    t = table()
    if t[R2W].get(key) == value: return
    t[R2W][key] = value
    assert not ok(t)


def test_the_other_rows_do_not_take_the_marker():
    """Only the round-2 window row names restart_env in its 'plus': a marker in another route-E class is still a difference."""
    for cls, cfg in h37.ROUTE_E.items():
        if cls != R2W: assert 'restart_env' not in cfg.get('plus', {}), cls
    t = {BASE: table()[BASE]}; cls = A + 'pilot_mu03GrN/'; cfg = h37.ROUTE_E[cls]
    t[cls] = dict(h37.route_e_want(t, cfg)); assert ok(t, cls)
    t[cls]['restart_env'] = dict(MARK); assert not ok(t, cls)


@pytest.mark.data
def test_live_settings_meet_every_route_e_pin_and_the_two_round2_classes_carry_the_marker_alike():
    f = os.path.join(HS, 'current_settings.json')
    if not os.path.exists(f): pytest.skip('settings file absent')
    C = json.load(open(f))['classes']
    bad = [c for c, cfg in h37.ROUTE_E.items() if c in C and C[c] != h37.route_e_want(C, cfg)]
    assert not bad, bad
    assert C[A + 'pilot_mu03_r2G/']['restart_env'] == C[R2W]['restart_env'] == MARK
