"""The settings class of a round-2 friction set, and the one name it may add (PI 2026-12-23, pending item 89 (b) option 甲).

The error behind these properties (found by reading the code before the class edit was made, 2026-12-23; no case was built with it):
  The launch gate h24 compares the params of a case with the settings class found by the PATH of the case (pilot_mu03_r2G/...), and
  h31_split_run.py / h47 read restart_env from the BUILT case. The new-design runner composed the params of every friction set from the
  fixed class pilot_mu03G. While the round-2 class is an exact copy of pilot_mu03G the two agree. Item 89 (b) puts one marker name
  (BIOCAGE_WINDOWS_BY_RESTART) into restart_env of the two round-2 classes only; the runner would then have written cases without the
  marker: h24 fails on every round-2 case, and a case built before would never skip the two windows inside the insertion folder.

The rule now (scripts/5_compute/h63_new_design_runner.py, set_classes / only_mark_differs / compose / window_keys):
  a round-2 friction set is composed from its OWN registered classes; the runner stops unless each of them equals its base class
  (pilot_mu03G, pilot_mu03GrN) apart from that one name inside restart_env, and unless both carry the name alike. Any other set uses the
  base classes as before. The composer self-test stays on pilot_mu03G.

How the production code is reached: the runner has a __main__ guard and is imported. The settings file is read once and only copies in
memory are changed; no file is written.
"""
import copy, json, os
import pytest
from hypothesis import given, settings, strategies as st
from _harness import P, load_module, assert_catches

h63 = load_module(os.path.join(P, 'scripts', '5_compute', 'h63_new_design_runner.py'))
S0 = json.load(open(os.path.join(P, 'human_study', 'current_settings.json')))
AL = 'human_study/al_v2'; R2I, R2W = f'{AL}/pilot_mu03_r2G/', f'{AL}/pilot_mu03_r2GrN/'
MARK = h63.SKIP_MARK
GENES = dict(E_hard=3000.0, E_soft=300.0, theta=0.5)


def with_mark(S, classes=(R2I, R2W), value='1'):
    S = copy.deepcopy(S)
    for c in classes: S['classes'][c]['restart_env'] = dict(S['classes'][c].get('restart_env') or {}, **{MARK: value})
    return S


def without_mark(S):
    S = copy.deepcopy(S)
    for c in (R2I, R2W): (S['classes'][c].get('restart_env') or {}).pop(MARK, None)
    return S


def stops(f):
    try: f(); return False
    except SystemExit: return True


def prop_case_agrees_with_the_class_of_its_path(compose_for_set, S, set_name='pilot_mu03_r2G'):
    """what h24_preflight.check compares: every key of settings common + the class found by the path of the case"""
    prm = compose_for_set(S, set_name); want = dict(S['common']); want.update(S['classes'][f'{AL}/{set_name}/'])
    bad = sorted(k for k, v in want.items() if prm.get(k) != v)
    assert not bad, f'a case of {set_name} differs from the class of its path in {bad}'


def production_compose(S, set_name):
    _, ins, _, _ = h63.set_classes(S, set_name)
    return h63.compose(S, {}, 'mesh.npz', 0.8, GENES, cls=ins)


def old_compose(S, set_name):      # the runner before the correction: the fixed class for every set
    prm = dict(S['common']); prm.update(S['classes'][h63.INSERTION_CLASS]); prm.update(cage_npz='mesh.npz', d=0.8, **GENES); prm['insertion_process'] = 'G'
    return prm


def test_a_round2_case_agrees_with_its_class_with_and_without_the_marker():
    for S in (without_mark(S0), with_mark(S0)):
        prop_case_agrees_with_the_class_of_its_path(production_compose, S)


def test_the_property_catches_the_runner_that_composed_from_the_fixed_class():
    prop_case_agrees_with_the_class_of_its_path(old_compose, without_mark(S0))      # no difference while the classes are equal ...
    assert_catches(prop_case_agrees_with_the_class_of_its_path, old_compose, with_mark(S0))      # ... and a failing gate once the marker is in


def test_nothing_changes_while_the_round2_classes_have_no_marker():
    S = without_mark(S0)
    assert production_compose(S, 'pilot_mu03_r2G') == h63.compose(S, {}, 'mesh.npz', 0.8, GENES)
    assert h63.window_keys(S, 'pilot_mu03_r2G') == h63.window_keys(S)


def test_with_the_marker_the_case_and_the_window_keys_carry_it():
    S = with_mark(S0)
    assert production_compose(S, 'pilot_mu03_r2G')['restart_env'][MARK] == '1'
    _, keys = h63.window_keys(S, 'pilot_mu03_r2G')
    assert keys['restart_env'][MARK] == '1' and dict(S['classes'][R2I], **keys) == S['classes'][R2W]
    assert MARK not in (h63.compose(S, {}, 'mesh.npz', 0.8, GENES).get('restart_env') or {}), 'the base class (composer self-test) must stay without the marker'


def test_a_set_that_is_not_a_round2_friction_set_uses_the_base_classes():
    S = with_mark(S0)
    for s_ in ('pilot_smokeG', 'dryrun_b10', 'r2_tied_prerun', 'r2_tied_split'):
        ni, ins, nw, win = h63.set_classes(S, s_)
        assert (ni, nw) == (h63.INSERTION_CLASS, h63.WINDOW_CLASS) and ins == S['classes'][h63.INSERTION_CLASS] and win == S['classes'][h63.WINDOW_CLASS]


def test_the_marker_in_one_class_only_or_with_two_values_stops_the_runner():
    SN = without_mark(S0)      # start from a copy WITHOUT the marker: the live settings carry it in both classes since 2026-12-24, and "in one class only" must mean that
    assert stops(lambda: h63.set_classes(with_mark(SN, classes=(R2I,)), 'pilot_mu03_r2G'))
    assert stops(lambda: h63.set_classes(with_mark(SN, classes=(R2W,)), 'pilot_mu03_r2G'))
    assert stops(lambda: h63.set_classes(with_mark(with_mark(SN, classes=(R2I,), value='1'), classes=(R2W,), value='2'), 'pilot_mu03_r2G'))
    assert not stops(lambda: h63.set_classes(with_mark(SN), 'pilot_mu03_r2G')) and not stops(lambda: h63.set_classes(SN, 'pilot_mu03_r2G'))


def test_the_live_settings_pass_the_rule():
    ni, ins, nw, win = h63.set_classes(S0, 'pilot_mu03_r2G')      # whatever the settings file holds today must be a state the runner accepts
    assert (ni, nw) == (R2I, R2W) and (ins.get('restart_env') or {}).get(MARK) == (win.get('restart_env') or {}).get(MARK)


KEYS_I = sorted(S0['classes'][R2I]); KEYS_W = sorted(S0['classes'][R2W])
CHANGE = st.one_of(st.just('remove'), st.just('other value'), st.just('new key'), st.just('other name in restart_env'), st.just('other value in restart_env'))


@settings(max_examples=120, deadline=None)
@given(st.booleans(), st.booleans(), st.data(), CHANGE)
def test_any_other_difference_from_the_base_class_stops_the_runner(marked, in_window, data, change):
    S = with_mark(S0) if marked else without_mark(S0); c = S['classes'][R2W if in_window else R2I]
    k = data.draw(st.sampled_from([x for x in (KEYS_W if in_window else KEYS_I) if x != 'restart_env']))
    if change == 'remove': del c[k]
    elif change == 'other value': c[k] = ['changed', c[k]]
    elif change == 'new key': c['a_key_the_base_class_does_not_have'] = 1
    elif change == 'other name in restart_env': c['restart_env'] = dict(c.get('restart_env') or {}, BIOCAGE_SOMETHING_ELSE='1')
    else:
        env = dict(c.get('restart_env') or {}); real = [x for x in env if x != MARK]
        if not real: return
        env[real[0]] = str(env[real[0]]) + '0'; c['restart_env'] = env
    assert stops(lambda: h63.set_classes(S, 'pilot_mu03_r2G')), f'{change} of {k} in {"window" if in_window else "insertion"} class was accepted'


def test_only_mark_differs_is_exact():
    base = dict(mu=0.3, restart_env={'BIOCAGE_STICK_MEMORY': '1'})
    assert h63.only_mark_differs(dict(base), base) == []
    assert h63.only_mark_differs(dict(base, restart_env={'BIOCAGE_STICK_MEMORY': '1', MARK: '1'}), base) == []
    assert h63.only_mark_differs(dict(base, restart_env={MARK: '1'}), base) == ['restart_env']
    assert h63.only_mark_differs(dict(base, mu=0.2), base) == ['mu']
    assert h63.only_mark_differs(base, dict(base, restart_env={'BIOCAGE_STICK_MEMORY': '1', MARK: '1'})) == ['restart_env'], 'the marker in the BASE class is a difference'
    assert h63.only_mark_differs(dict(mu=0.3, restart_env=None), dict(mu=0.3)) == [], 'no restart_env and an empty one are the same'
