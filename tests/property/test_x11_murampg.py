"""Friction ramp test of the pass list from the process-G insertion (study MURAMPG, ../biocage-evo/results/method/fric/MURAMPG_PREREGISTRATION.md).

Rules behind these properties (pre-registration of 2026-12-23):
  design value   a design gets a minimum friction coefficient of the ramp test only when the insertion gate passed AND all six windows are
                 resolved and counted (MURAMP gave no design value: the 12 axial-rotation windows had no solution); otherwise a lower bound;
  gate 2         the new insertion must reproduce the stored process-G insertion (every component within the read-out uncertainty);
  gate 1 (deck)  the ramp deck may differ from the stored insertion deck only inside load curves, and no curve may differ up to t 3.5
                 (the stored checkpoint state is the reference of gate 2; a deck that changes the insertion would make the comparison void).

How the production code is reached
  ops/murampg_read.py is imported (it has a __main__ guard). ops/murampg_build.py runs assertions on the settings file at import, so its deck
  gate (the block from CURVE to the __main__ guard) is executed from the source text. Nothing is written outside pytest's temporary directory.
"""
import glob, itertools, os, re, sys
import pytest
from _harness import E, HS

sys.path.insert(0, os.path.join(E, 'ops'))
import murampg_read as MR

_SRC = open(os.path.join(E, 'ops', 'murampg_build.py'), encoding='utf-8').read()
_G = dict(re=re, T_INS=3.5, MU_CURVE=['0,0', '2,0', '2.3,1', '3.9,1', '4.9,0.1', '1000,0.1'])
exec(_SRC[_SRC.index('CURVE = re.compile'):_SRC.index("if __name__ == '__main__':")], _G)
deck_gate = _G['deck_gate']


def row(status, mu=None, drift=0.0):
    return dict(status=status, resolved=status in ('onset', 'no_onset_to_end'), mu_onset=mu, theta_drift_rad=drift, theta_target_rad=0.1, onset_axis='posterior')


SIX = {w: row('onset', 0.10 + 0.02 * i) for i, w in enumerate(MR.WINDOWS)}


@pytest.mark.fe('MURAMPG-RULE')
def test_program_selftest_passes():
    assert MR.selftest()


@pytest.mark.fe('MURAMPG-RULE')
@pytest.mark.parametrize('window,bad', list(itertools.product(MR.WINDOWS, ('stopped_unresolved', 'not_computable_ramp', 'running', None))))
def test_one_window_without_a_solution_removes_the_design_value(window, bad):
    """Any single window that is not resolved (or was never run) leaves a lower bound from the other five, never a design value."""
    rows = dict(SIX); rows[window] = None if bad is None else row(bad)
    d = MR.design_value(rows, True, 0.03)
    assert not d['all_six'] and 'mu_min_ramp' not in d and window in d['without_value']
    others = [SIX[w]['mu_onset'] for w in MR.WINDOWS if w != window]
    assert d['lower_bound'] == max(others) and d['motions_counted'] == 5


@pytest.mark.fe('MURAMPG-RULE')
def test_design_value_needs_the_insertion_gate_and_is_the_largest_onset():
    d = MR.design_value(SIX, True, 0.03)
    assert d['all_six'] and d['mu_min_ramp'] == max(r['mu_onset'] for r in SIX.values()) and d['governing_motion'] == MR.WINDOWS[-1]
    assert not MR.design_value(SIX, False, 0.03)['all_six'], 'a design whose insertion did not reproduce must not get a value'
    drift = dict(SIX); drift[MR.WINDOWS[-1]] = row('onset', 0.29, drift=0.0011)                    # 1.1 % of the target: not counted (gate 4)
    d = MR.design_value(drift, True, 0.03)
    assert not d['all_six'] and d['excluded_gate4'] == [MR.WINDOWS[-1]] and d['lower_bound'] < 0.29


@pytest.mark.fe('MURAMPG-RULE')
def test_study_verdict_counts_designs_with_a_value():
    assert [MR.verdict(n) for n in range(4)] == ['撤回', '無法判定', '維持', '維持']


NONE6 = {w: row('no_onset_to_end') for w in MR.WINDOWS}


@pytest.mark.fe('MURAMPG-RULE')
def test_gate3_all_18_windows_without_an_onset_void_the_study():
    """Registered gate 3: all 18 windows 'no onset down to 0.03' -> the curve had no effect or the read-out is wrong: the study is void.
    The read program gave 維持 with three design values here (layer-B audit D-20261223-30)."""
    quiet = MR.design_value(NONE6, True, 0.03); assert quiet['all_six'] and quiet['mu_min_ramp'] is None      # a design value on its own
    assert MR.study_verdict({p: quiet for p in MR.DESIGNS}) == ('作廢', 3, True)
    # one window with an onset, in any design and any window, and the study is not void: the count rule decides
    for p, w in itertools.product(MR.DESIGNS, MR.WINDOWS):
        one = MR.design_value(dict(NONE6, **{w: row('onset', 0.05)}), True, 0.03)
        assert MR.study_verdict(dict({q: quiet for q in MR.DESIGNS}, **{p: one})) == ('維持', 3, False), (p, w)
    # a window that is not resolved is not 'no onset': 17 quiet windows and one stopped window are not void (the design then has no value)
    for bad in ('stopped_unresolved', 'not_computable_ramp', None):
        d = MR.design_value(dict(NONE6, AR_left=(row(bad) if bad else None)), True, 0.03)
        v, n, void = MR.study_verdict(dict({q: quiet for q in MR.DESIGNS}, p094=d)); assert (v, n, void) == ('維持', 2, False), bad
    full = MR.design_value(SIX, True, 0.03); part = MR.design_value(dict(SIX, flexion=None), True, 0.03)
    assert [MR.study_verdict(dict(p036=a, p094=b, p110=c))[0] for a, b, c in ((full, full, part), (full, part, part), (part, part, part))] == ['維持', '無法判定', '撤回']


@pytest.mark.fe('MURAMPG-RULE')
def test_side_report_margin_and_stored_read():
    """Registered side report (not a verdict): margin = 0.3 - design value, or 0.3 - lower bound marked 'at most'; hold-start posterior
    translation minus the stored mu 0.3 read at the full range of motion, only where a stored read exists."""
    rows = {w: dict(row('onset', 0.10 + 0.02 * i), posterior_mm_at_hold=0.30 + 0.01 * i, ended='NORMAL') for i, w in enumerate(MR.WINDOWS)}
    s = MR.side_report(MR.design_value(rows, True, 0.03), dict(extension=0.25), dict(extension=900.0))
    assert abs(s['margin_to_adopted']['margin'] - 0.10) < 1e-12 and s['margin_to_adopted']['kind'] == '0.3 - design value'
    i = MR.WINDOWS.index('extension'); assert abs(s['windows']['extension']['hold_minus_stored_mm'] - (0.30 + 0.01 * i - 0.25)) < 1e-12
    assert s['windows']['extension']['wall_s'] == 900.0 and s['windows']['flexion']['hold_minus_stored_mm'] is None and s['windows']['flexion']['ended'] == 'NORMAL'
    low = MR.side_report(MR.design_value(dict(rows, AR_left=None), True, 0.03), {}, {}); assert low['margin_to_adopted']['kind'].startswith('at most')
    assert MR.side_report(MR.design_value(NONE6, True, 0.03), {}, {})['margin_to_adopted']['kind'].startswith('at least')
    none = MR.side_report(MR.design_value({w: None for w in MR.WINDOWS}, True, 0.03), {}, {}); assert none['margin_to_adopted']['margin'] is None


def test_read_is_refused_when_the_study_record_exists(tmp_path):
    """One read: the program stops before any output when the study record exists (pre-registration, read-out section).
    The lane logs come first: without the three end lines nothing is read either."""
    root = str(tmp_path) + '/'; out = str(tmp_path / 'out'); os.makedirs(out)
    with pytest.raises(SystemExit) as e: MR.read_study(root, out, os.path.join(out, 'none.json'))
    assert 'lanes not finished' in str(e.value)
    for p in MR.DESIGNS: open(root + f'{MR.WSET}_lane_{p}.log', 'w').write(f'12-23 10:00 MURAMPG LANE DONE {p}\n')
    open(os.path.join(out, 'murampg.json'), 'w').write('{"verdict": "kept"}')
    with pytest.raises(SystemExit) as e: MR.read_study(root, out, os.path.join(out, 'none.json'))
    assert 'read once' in str(e.value) and os.listdir(out) == ['murampg.json'] and open(os.path.join(out, 'murampg.json')).read() == '{"verdict": "kept"}'
    # without the record and without any run folder: every window is 'not run', no design has a value, and the study is not void
    os.remove(os.path.join(out, 'murampg.json')); r = MR.read_study(root, out, os.path.join(out, 'none.json'))
    assert (r['verdict'], r['n_designs_with_value'], r['gate3_void']) == ('撤回', 0, False) and all(not d['gate2']['passed'] for d in r['designs'].values())


@pytest.mark.fe('MURAMPG-GATE2')
def test_insertion_gate_limits():
    u = [0.1, 0.0, -0.02]
    assert MR.gate2(u, 3.5, True, [0.1 + MR.M.U_READ, 0.0, -0.02], 3.5, True)['passed']
    assert not MR.gate2(u, 3.5, True, [0.1 + MR.M.U_READ + 1e-6, 0.0, -0.02], 3.5, True)['passed']
    assert not MR.gate2(u, 3.5, True, u, 3.5, False)['passed'] and not MR.gate2(u, 3.5, False, u, 3.5, True)['passed']
    assert not MR.gate2(u, 3.42, True, u, 3.5, True)['passed'], 'an insertion that stopped early must not pass'


@pytest.mark.data
@pytest.mark.fe('MURAMPG-GATE1')
def test_deck_gate_on_the_built_decks(tmp_path):
    """Live data. Every built ramp deck passes against the stored process-G insertion deck of its design. The gate must refuse (i) a friction
    curve moved before t 3.5, (ii) the deck of another design, (iii) a deck without the ramp."""
    A = os.path.join(HS, 'al_v2'); n = 0
    for p in MR.DESIGNS:
        new = os.path.join(A, MR.ISET, p, 'case.feb'); old = glob.glob(os.path.join(A, MR.SSET, p + '_gpu*', 'case.feb'))
        if not os.path.exists(new) or len(old) != 1: continue
        n += 1
        assert deck_gate(new, old[0]) == [], p
        early = tmp_path / (p + '_early.feb'); t = open(new).read()
        assert '<point>2.3,1</point><point>3.9,1</point>' in t
        early.write_text(t.replace('<point>2.3,1</point><point>3.9,1</point>', '<point>2.2,1</point><point>3.9,1</point>', 1))
        assert any('differs at or before t' in e for e in deck_gate(str(early), old[0])), p
        assert deck_gate(old[0], old[0]) == ['friction curve is not the registered one'], p
        other = next(q for q in MR.DESIGNS if q != p); oth = glob.glob(os.path.join(A, MR.SSET, other + '_gpu*', 'case.feb'))
        if len(oth) == 1: assert 'the deck differs outside the load curves' in deck_gate(new, oth[0]), (p, other)
    if n == 0: pytest.skip('no built ramp deck here')
