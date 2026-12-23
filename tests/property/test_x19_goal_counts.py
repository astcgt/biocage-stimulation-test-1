"""Capability scorecard, goal table: a count quoted in a goal answer is taken from the slip-out sheet when the scorecard is written
(scripts/8_audit/h33_capability_audit.py, goal_facts and fill_answer).

Standing rule behind these properties (QA D-20261224-19, 2026-12-24): two counts typed by hand into the goal answers went stale after a chain
rerun (6 for 9 lower-bound designs, 70 for 73 designs with a single-motion read-out). A goal answer names a count as {name}; the registry never
stores the number; a name that cannot be counted stays visible and is a registry error, it is never printed as a number.

How the production code is reached
  The two pure functions are taken from the production file by name; the sheets are made under pytest's temporary directory. One test (marked data)
  reads the stored registry and the stored sheet. Nothing outside the temporary directory is written.
"""
import json, os, re
import pytest
from hypothesis import given, settings, strategies as st
from _harness import P, E, extract

H33 = os.path.join(P, 'scripts', '8_audit', 'h33_capability_audit.py')
mod = extract(H33, ['goal_facts', 'fill_answer'], inject=dict(os=os, re=re, json=json, SHEET=None))


@settings(max_examples=100, deadline=None)
@given(st.lists(st.sampled_from(['lb', 'six', 'none', 'nokey']), max_size=30), st.one_of(st.none(), st.integers(0, 200)))
def test_counts_come_from_the_sheet(kinds, n03):
    import tempfile
    rows = [dict(direct_test=dict(mu_onset_lower_bound=0.2, all_six_resolved=False)) if k == 'lb' else dict(direct_test=dict(all_six_resolved=True, mu_onset=0.2)) if k == 'six'
            else dict(direct_test=None) if k == 'none' else {} for k in kinds]
    with tempfile.TemporaryDirectory() as t:
        f = os.path.join(t, 's.json'); json.dump(dict(_meta=dict(counts=dict(friction_single_motion=n03)), rows=rows), open(f, 'w'))
        facts = mod.goal_facts(f)
    assert facts['lower_bound_designs'] == kinds.count('lb') and facts['direct_value_designs'] == kinds.count('six') and facts['mu03_designs'] == n03
    text, miss = mod.fill_answer('{lower_bound_designs} 個只有下界；{mu03_designs} 個有讀值；{other}', facts)
    assert text.startswith(f"{kinds.count('lb')} 個只有下界；") and 'other' in miss and '【無法計數：other】' in text
    assert ('mu03_designs' in miss) == (n03 is None) and (f'{n03} 個有讀值' in text) == (n03 is not None)


def test_no_sheet_no_number(tmp_path):
    assert mod.goal_facts(str(tmp_path / 'absent.json')) == {}
    text, miss = mod.fill_answer('{lower_bound_designs} 個設計只有下界', {})
    assert miss == ['lower_bound_designs'] and not re.search(r'\d', text)
    assert mod.fill_answer('沒有計數的句子', {}) == ('沒有計數的句子', []) and mod.fill_answer(None, {}) == ('', [])
    assert mod.fill_answer('{n}', dict(n=True))[1] == ['n'] and mod.fill_answer('{n}', dict(n=2.5))[1] == ['n']


@pytest.mark.data
def test_stored_goal_answers_hold_no_typed_design_count():
    reg = json.load(open(os.path.join(P, 'human_study', 'platform_capabilities.json')))
    facts = mod.goal_facts(os.path.join(E, 'results', 'method', 'slipout', 'slipout_sheet.json'))
    for g in reg['goals']['items']:
        if g['id'] in ('G1', 'G2'):
            assert not re.search(r'\d+ 個設計', g['answer']), g['id']
            text, miss = mod.fill_answer(g['answer'], facts); assert miss == [] and re.search(r'\d+ 個設計', text), g['id']
