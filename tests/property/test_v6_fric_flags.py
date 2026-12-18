"""Flags of the friction verdict file (../biocage-evo/results/method/fric/verdicts.json, written by ops/fric_compare.py).

Fixed error behind this property (QA_AUDIT_2026-12-08, PI pending item 28(b), fixed 2026-12-08):
  FE-793  a mu 0.3 window that exists but did not reach an evaluation point keeps the mu 0.35 read-out (flag mu03_not_computable), and
          the check "would the 0.35 -> 0.3 shift take this read-out to a line" was skipped for exactly these windows (elif branch). The
          auditor found five: p086 flexion (grey, 0.817 + 0.362 > 1 mm), p079 and p104 (could pass 0.45), p071 and p095 (boundary band).
          Fix: flag mu03_shift_reaches_line on these windows; the class does not change.

The property is checked on today's verdict file (data test): for every window listed under mu03_not_computable, the flag is present
exactly when the stored mu 0.35 read-out plus the largest observed shift (verdicts['_meta'] mu_shift_max_mm / mu_shift_uh_max_mm)
reaches the boundary band of a line. The verdict program executes at import, so it is never imported here.
The buggy twin is the old rule (no flag at all on these windows); it must fail the property on today's data.
"""
import json, os
import pytest
from _harness import P, assert_catches

V = os.path.join(os.path.dirname(P), 'biocage-evo', 'results', 'method', 'fric', 'verdicts.json')
GREY_LO, GREY_HI, LIM_ANY = 0.45, 0.55, 1.0


def expected_flags(v, boundary):
    m = v['_meta']; sp, su = m['mu_shift_max_mm'], m['mu_shift_uh_max_mm']; out = {}
    for p, d in v.items():
        if p == '_meta': continue
        for line in d.get('mu03_not_computable', []):
            w = line.split(':')[0]; x = d['windows'].get(w) or {}
            if not x.get('usable'): continue
            ep = x.get('eval_point'); post = x.get('post_at_1p5Nm') if ep == '1.5Nm' else x.get('post_at_rom')
            uh = x.get('u_h_at_1p5Nm') if ep == '1.5Nm' else x.get('u_h_at_rom')
            if post is None: continue
            hit = (sp and post > 0 and any(post < L - boundary <= post + sp for L in (GREY_LO, GREY_HI))) or \
                  (su and uh is not None and uh < LIM_ANY - boundary <= uh + su)
            out[(p, w)] = bool(hit)
    return out


def prop_shift_flag_on_not_computable_windows(v, boundary=0.031):
    exp = expected_flags(v, boundary)
    assert exp, 'no window with a mu 0.3 window that did not compute: the property has nothing to check'
    for (p, w), hit in exp.items():
        got = any(s.startswith(f'{w}@') for s in v[p].get('mu03_shift_reaches_line', []))
        assert got == hit, f'{p} {w}: shift reaches a line {hit}, flag present {got}'


@pytest.mark.data
@pytest.mark.fe('FE-793')
def test_not_computable_windows_carry_the_shift_flag():
    v = json.load(open(V)); skip_if_g56_removed_them(v); prop_shift_flag_on_not_computable_windows(v)


def skip_if_g56_removed_them(v):
    """2026-12-18: the last mu 0.35 slot with a not-computable mu 0.3 window (p079 extension) became a G56 process-G slot (PI pending item 56).
    Skip only when that is the reason; the rule stays covered by the counter-example below."""
    if expected_flags(v, 0.031): return
    g = sorted((p, w) for p, d in v.items() if p != '_meta' for w, x in (d.get('windows') or {}).items()
               if not str(((x.get('g56') or {}).get('replaced') or {}).get('set') or 'pilot_mu03').startswith('pilot_mu03'))
    assert g, 'no window with a mu 0.3 window that did not compute and no G56 slot that replaced a mu 0.35 slot: the property has nothing to check'
    pytest.skip(f'no not-computable mu 0.3 window in the live data; the G56 switch-over replaced the mu 0.35 slots {g}')


@pytest.mark.data
@pytest.mark.fe('FE-793')
def test_shift_flag_property_catches_the_old_rule():
    v = json.load(open(V)); skip_if_g56_removed_them(v)
    old = {p: ({k: x for k, x in d.items() if k != 'mu03_shift_reaches_line'} if p != '_meta' else d) for p, d in v.items()}
    assert_catches(prop_shift_flag_on_not_computable_windows, old)


# ---- pass list against the substituted windows (capability row DIV-03, 2026-12-08) ---------------------------------------------------
CLS = os.path.join(os.path.dirname(P), 'biocage-evo', 'results', 'method', 'split', 'verdict_classes_merged.json')


def prop_no_pass_design_can_be_moved_across_a_line(verdicts, pass_list):
    """A pass-list design may carry a window read at mu 0.35 (the mu 0.3 window did not compute) only while that read-out plus the
    largest observed 0.35 -> 0.3 shift stays on the pass side: it never carries the flag mu03_shift_reaches_line."""
    sub = [p for p in pass_list if verdicts[p].get('mu03_not_computable')]
    bad = [p for p in sub if verdicts[p].get('mu03_shift_reaches_line')]
    assert not bad, f'pass-list designs whose substituted window could reach a line at mu 0.3: {bad}'
    return len(sub)


@pytest.mark.data
@pytest.mark.fe('FE-793')
def test_no_pass_list_design_has_a_substituted_window_that_could_reach_a_line():
    v = json.load(open(V)); pl = json.load(open(CLS))['classes']['PASS']
    n = prop_no_pass_design_can_be_moved_across_a_line(v, pl)
    # restriction R20 (3) states how many pass-list designs carry a substituted window; the statement must match the data
    # (2026-12-11: the 8-cycle condition took the pass list from 25 to 3 designs, none with a substituted window)
    r20 = json.load(open(os.path.join(P, 'human_study', 'platform_capabilities.json')))['restrictions']['R20']['text']
    claim = '裡面沒有代用窗口' if n == 0 else f'通過名單裡有 {n} 個設計各有一個代用窗口'
    assert claim in r20, f'{n} pass-list designs carry a substituted window, but restriction R20 (3) does not say so: update R20 (3)'


def test_pass_list_property_catches_a_flagged_pass_design():
    v = {'p1': {'mu03_not_computable': ['x'], 'mu03_shift_reaches_line': ['y']}, 'p2': {}}
    assert_catches(prop_no_pass_design_can_be_moved_across_a_line, v, ['p1', 'p2'])
