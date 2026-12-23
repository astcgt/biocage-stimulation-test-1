"""Slip-out sheet: how the pass-list ramp study MURAMPG enters the direct-test column (../biocage-evo/ops/slipout_sheet.py, ramp_g_rows).

Standing rules behind these properties (MURAMPG pre-registration and conclusion audit, 2026-12-23 / 2026-12-24)
  - a design whose new insertion does not reproduce the stored one (gate 2) gets no direct-test row;
  - a window excluded by the posture gate (gate 4) is not a resolved motion, so it cannot make "six of six";
  - a stopped window (not_computable_ramp, stopped_unresolved) stays unresolved: a stop is not a slip;
  - a design that already has a MURAMP row is not overwritten; no study file means no rows;
  - the stored curve is not copied into the sheet; every row names its set.

How the production code is reached
  ramp_g_rows is taken from the production file by name and run on a made folder under pytest's temporary directory. One test (marked data)
  reads the stored study file. Nothing outside the temporary directory is written.
"""
import json, os
import pytest
from hypothesis import given, settings, strategies as st
from _harness import E, extract

SS = os.path.join(E, 'ops', 'slipout_sheet.py')
mod = extract(SS, ['ramp_g_rows'], inject=dict(os=os, json=json))
WIN = ('flexion', 'extension', 'LB_left', 'LB_right', 'AR_left', 'AR_right')


def make(folder, designs):
    """designs: {design: (gate2 passed, {window: (status, mu_onset) or None = no file}, [gate-4 excluded windows])}"""
    study = dict(designs={})
    for q, (g2, wins, ex) in designs.items():
        study['designs'][q] = dict(gate2=dict(passed=g2), windows={w: {} for w in wins}, excluded_gate4=list(ex))
        for w, x in wins.items():
            if x is None: continue
            st_, mu = x
            json.dump(dict(status=st_, resolved=st_ in ('onset', 'no_onset_to_end'), mu_onset=mu, curve=[[0, 1]] * 5),
                      open(os.path.join(folder, f'pilot_murampGr__{q}__{w}.json'), 'w'))
    json.dump(study, open(os.path.join(folder, 'murampg.json'), 'w'))


def test_no_study_file_gives_no_rows(tmp_path):
    assert mod.ramp_g_rows(str(tmp_path)) == {}


def test_gate2_failure_and_an_existing_row_leave_the_design_out(tmp_path):
    six = {w: ('onset', 0.2) for w in WIN}
    make(str(tmp_path), dict(p001=(True, six, []), p002=(False, six, []), p003=(True, six, [])))
    r = mod.ramp_g_rows(str(tmp_path), {'p003'})
    assert set(r) == {'p001'} and set(r['p001']) == set(WIN)
    assert all(x['set'] == 'pilot_murampGr' and 'curve' not in x for x in r['p001'].values())


@given(st.sets(st.sampled_from(WIN)), st.sets(st.sampled_from(WIN)), st.sets(st.sampled_from(WIN)))
@settings(max_examples=60, deadline=None)
def test_resolved_motions_are_exactly_the_onset_windows_not_excluded_and_present(tmp_path_factory, stopped, excluded, missing):
    d = tmp_path_factory.mktemp('rg')
    wins = {w: (None if w in missing else (('not_computable_ramp', None) if w in stopped else ('onset', 0.15))) for w in WIN}
    make(str(d), dict(p001=(True, wins, sorted(excluded))))
    r = mod.ramp_g_rows(str(d)).get('p001', {})
    assert set(r) == set(WIN) - missing
    assert {w for w, x in r.items() if x.get('resolved')} == set(WIN) - missing - stopped - excluded
    assert all(r[w]['mu_onset'] is None for w in r if w in stopped)          # a stop carries no onset coefficient


@pytest.mark.data
def test_stored_study_has_no_resolved_rotation_and_four_resolved_motions_per_design():
    folder = os.path.join(E, 'results', 'method', 'muramp')
    if not os.path.exists(os.path.join(folder, 'murampg.json')): pytest.skip('murampg.json is absent')
    r = mod.ramp_g_rows(folder)
    assert set(r) == {'p036', 'p094', 'p110'}
    for q, d in r.items():
        assert not d['AR_left']['resolved'] and not d['AR_right']['resolved'], q
        assert sum(1 for x in d.values() if x['resolved']) == 4, q
