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
