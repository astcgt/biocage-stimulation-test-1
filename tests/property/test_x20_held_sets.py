"""Merged verdict classes (biocage-evo/ops/collect_split.py): run sets that are held out of the record.

State since the PI's answer to pending item 98 (2026-12-26, option A): the official chain reads the round-2 sets (they are among SETS), so the
hold below is switched off in the official program. The properties still guard the hold itself, on a copy of the source with the round-2 sets
taken out of SETS (`no_round2`): that is the state the hold was written for, and the state the program is in again if the sets are ever taken out.

Rule behind the hold (2026-12-26, before the answer): whether the designs of round 2 of the design evolution enter the production record was PI
pending item 98. Until it was decided the verdict chain must not take a design from a round-2 run set. What went wrong (found in a
chain run in a copied tree, before any live run): the identical-design scan read `al_v2/*/p*/case.json` of every set, so a round-2 replicate
of an archive design (p158 = p122; p159 = p086 = p100 = p142) entered the tables on the archive design's evidence: two new rows and four
changed `duplicates` fields, with no decision behind them.

Properties
  1. A design whose only run folders are in held sets has no record, and no archive design lists it as a duplicate.
  2. The hold is by the first part of the set name; an identical design in an ordinary set is pooled as before (the hold hides nothing else).
  3. Data test on the stored tables: while the hold is in force no source of a stored record is in a held set; while it is off (round-2 sets
     among SETS) each round-2 replicate of an archive design is pooled with it in the stored table (p158 = p122; p159 = p086 = p100 = p142).
  6. A round-2 design takes the CYC8G verdict of an identical first-round design (see prop_round2_twin_takes_the_cycle_verdict).
  5. A chain with the hold in force stops before it writes anything when a stored read-out comes from a held set (audit D-20261226-32: the rows
     come from the stored read-outs whatever SETS says, so such a chain would write rows without pooling and without design features, no error).
  4. The hold switches itself off when a round-2 set is among SETS (the round-2 mirror adds them; a decision of item 98 would too): the
     chain then pools a round-2 design with its archive twin and gives it its design features, as it did before the hold existed.
     What went wrong (layer-B audit D-20261226-27): the first form of the hold was fixed. A chain that read round-2 sets would still have
     written rows for their designs (rows come from the stored read-outs, not from the scan), but without the pooling and without the
     design features, so a design-level rule could not see them; no error.

How the production code is reached
  The sandbox of test_a4_split_classes.py: the production statements of collect_split.py run on a generated tree under pytest's temporary
  directory. Buggy twins = the production source with the hold taken out of the scan; the production source with the fixed hold put back.
  Not covered by a twin: the hold in the design-feature scan alone (in the live setting a held design has no row, so its features are never
  read; the two scans are held together).
"""
import json, os
import pytest
from hypothesis import given, settings, strategies as st
from _harness import E, extract, assert_catches
import test_a4_split_classes as SPL

SRC = SPL.SRC
HELD_NOW = ('r2_tied_prerun', 'r2_tied_split', 'r2_tied_split_b', 'r2_tied_split_c', 'pilot_mu03_r2G', 'pilot_mu03_r2GrN')     # the round-2 sets of 2026-12-26
ARCHIVE_LOOKALIKE = ('physio_rot_r2', 'physio_rot_r2_p001try', 'pilot_mu03rN', 'pilot_mu03GrN', 'physio_rot_split3')          # archive sets; two carry "r2" in the name


def no_hold(src=SRC):
    old = "    if HELD_SETS(f) or not valid(f) or 'degr' in f: continue"
    assert src.count(old) == 1, 'collect_split.py changed the hold in the identical-design scan: rewrite this buggy twin'
    return src.replace(old, "    if not valid(f) or 'degr' in f: continue")


SET_LINES = (("SETS = ('physio_rot_split2', 'physio_rot_split3', 'physio_rot_split4')", "SETS = ('physio_rot_split2', 'physio_rot_split3', 'physio_rot_split4', 'r2_tied_split', 'r2_tied_split_b', 'r2_tied_split_c')"),
             ("ORDER = ('physio_rot_split4',", "ORDER = ('r2_tied_split_c', 'r2_tied_split_b', 'r2_tied_split', 'physio_rot_split4',"))     # (without round 2, with round 2)


def no_round2(src=SRC):
    """The source with the round-2 sets taken out of SETS and ORDER: the state before the answer to item 98, in which the hold is in force."""
    for old, new in SET_LINES:
        assert src.count(new) == 1, f'collect_split.py changed a set line ({new[:30]}...): adapt SET_LINES'
        src = src.replace(new, old)
    return src


def reads_round2(src=SRC, fixed_hold=False):
    """The official source (it reads the round-2 tied sets since 2026-12-26); with fixed_hold the buggy twin of audit D-20261226-27."""
    for old, new in SET_LINES: assert src.count(new) == 1, f'collect_split.py changed a set line ({new[:30]}...): adapt SET_LINES'
    if fixed_hold:
        old = "HELD_PREFIX = () if any(s.startswith(R2_PREFIX) for s in SETS) else R2_PREFIX"
        assert src.count(old) == 1, 'collect_split.py changed the switch of the hold: rewrite this buggy twin'
        src = src.replace(old, 'HELD_PREFIX = R2_PREFIX')
    return src


def prop_round2_chain_pools_and_has_features(src, root):
    """A chain that reads round-2 sets: p158 (own split run in r2_tied_split) = p122 (archive split run)."""
    SPL.put_run(root, 'physio_rot_split2', 'p122_gpu1', dict(SPL.PRM), sus=SPL.SUS - 0.01, wins=SPL.GOOD())
    SPL.put_run(root, 'r2_tied_split', 'p158_gpu1', dict(SPL.PRM), sus=SPL.SUS - 0.01, wins=SPL.GOOD())
    SPL.put_friction(root, {'p122': 'pass'})
    comp = SPL.run_collect_split(root, src)
    assert 'p158' in comp and 'p122' in comp, f'a design with its own read-outs has no row: {sorted(comp)}'
    assert comp['p158'].get('duplicates') == ['p122'] and comp['p122'].get('duplicates') == ['p158'], \
        f"the round-2 design is not pooled with its archive twin: {comp['p158'].get('duplicates')}, {comp['p122'].get('duplicates')}"
    for q in ('p122', 'p158'):
        assert comp[q]['gates']['design_rule'].get('gradient'), f"{q} has no design features: a design-level rule cannot see it ({comp[q]['gates']['design_rule']})"


def test_a_chain_that_reads_round2_sets_is_not_held(tmp_path):
    with SPL.Box(tmp_path) as root: prop_round2_chain_pools_and_has_features(reads_round2(), root)


def test_the_property_catches_the_fixed_hold(tmp_path):
    def run(src):
        with SPL.Box(tmp_path) as root:
            try: prop_round2_chain_pools_and_has_features(src, root)
            except SystemExit as e: raise AssertionError(f'the chain stopped instead of pooling: {e}')     # since 2026-12-26 the fixed hold meets the stop on read-outs of a held set first
    assert_catches(run, reads_round2(fixed_hold=True))


def prop_held(src, root, set_, with_build_copy):
    """Archive design p122 with a full split run; p158 = the same parameters, its only run folder in `set_`."""
    SPL.put_run(root, 'physio_rot_split2', 'p122_gpu1', dict(SPL.PRM), sus=SPL.SUS - 0.01, wins=SPL.GOOD())
    SPL.put_run(root, set_, 'p158_gpu1', dict(SPL.PRM), sus=SPL.SUS - 0.01, wins=None)
    if with_build_copy: SPL.put_run(root, set_, 'p158', dict(SPL.PRM))            # the unrun build copy beside the run folder, as the lanes leave it
    SPL.put_friction(root, {'p122': 'pass'})
    comp = SPL.run_collect_split(root, src)
    assert 'p122' in comp, 'the archive design lost its record'
    assert 'p158' not in comp, f'p158 has a record although its only run folders are in the held set {set_}'
    assert not comp['p122'].get('duplicates'), f"p122 lists {comp['p122'].get('duplicates')} as duplicates: a held design entered the pooling"


@pytest.mark.fe('FE-204')
@settings(max_examples=30, deadline=None)
@given(set_=st.one_of(st.sampled_from(HELD_NOW), st.text('abcdefgh_0123456789', min_size=1, max_size=8).map(lambda t: 'r2_' + t),
                      st.text('abcdefghGNr', min_size=0, max_size=5).map(lambda t: 'pilot_mu03_r2' + t)), with_build_copy=st.booleans())
def test_a_design_of_a_held_set_has_no_record(tmp_path, set_, with_build_copy):
    with SPL.Box(tmp_path) as root: prop_held(no_round2(), root, set_, with_build_copy)


def test_the_property_catches_the_scan_without_the_hold(tmp_path):
    def run(src, set_):
        with SPL.Box(tmp_path) as root: prop_held(src, root, set_, False)
    assert_catches(run, no_hold(no_round2()), 'r2_tied_prerun')
    assert_catches(run, no_hold(no_round2()), 'pilot_mu03_r2G')


@pytest.mark.fe('FE-204')
@pytest.mark.parametrize('set_', ARCHIVE_LOOKALIKE)
def test_an_identical_design_in_an_ordinary_set_is_still_pooled(tmp_path, set_):
    """The hold is not a filter on "r2" anywhere in the name, and it does not touch the pooling of archive duplicates."""
    with SPL.Box(tmp_path) as root:
        SPL.put_run(root, 'physio_rot_split2', 'p122_gpu1', dict(SPL.PRM), sus=SPL.SUS - 0.01, wins=SPL.GOOD())
        SPL.put_run(root, set_, 'p140_gpu1', dict(SPL.PRM))
        SPL.put_friction(root, {'p122': 'pass'})
        comp = SPL.run_collect_split(root, SRC)
    assert 'p140' in comp and comp['p122'].get('duplicates') == ['p140'] and comp['p140'].get('duplicates') == ['p122'], \
        f"an identical design in the set {set_} was not pooled: {sorted(comp)}, {comp['p122'].get('duplicates')}"


STOP_LINE = "if _held_ro: sys.exit("


def prop_stop_on_held_readouts(src, root):
    """The hold in force (no round-2 set among SETS) and a stored read-out of a round-2 set in the result folder: nothing may be written."""
    SPL.put_run(root, 'physio_rot_split2', 'p122_gpu1', dict(SPL.PRM), sus=SPL.SUS - 0.01, wins=SPL.GOOD())
    SPL.put_run(root, 'r2_tied_split', 'p158_gpu1', dict(SPL.PRM), sus=SPL.SUS - 0.01, wins=SPL.GOOD())
    SPL.put_friction(root, {'p122': 'pass'})
    out = os.path.join(root, 'evo', 'results', 'method', 'split', 'comp_by_design_merged.json')
    try: SPL.run_collect_split(root, src); msg = None
    except SystemExit as e: msg = str(e)
    assert msg is not None, 'the chain went on although a stored read-out comes from a held set'
    assert 'HELD SET READ-OUTS' in msg, f'the chain stopped for another reason: {msg}'
    assert not os.path.exists(out), 'the chain wrote the merged table before it stopped'


def test_a_held_chain_stops_on_readouts_of_a_held_set(tmp_path):
    with SPL.Box(tmp_path) as root: prop_stop_on_held_readouts(no_round2(), root)


def test_the_property_catches_the_chain_without_the_stop(tmp_path):
    src = no_round2()
    assert src.count(STOP_LINE) == 1, 'collect_split.py changed the stop on read-outs of a held set: rewrite this buggy twin'
    def run(s):
        with SPL.Box(tmp_path) as root: prop_stop_on_held_readouts(s, root)
    assert_catches(run, src.replace(STOP_LINE, 'if False: sys.exit('))


def test_the_official_chain_does_not_stop_on_round2_readouts(tmp_path):
    """The stop belongs to the hold: the official source reads round-2 sets and must go on (same tree as the stop test)."""
    with SPL.Box(tmp_path) as root:
        SPL.put_run(root, 'physio_rot_split2', 'p122_gpu1', dict(SPL.PRM), sus=SPL.SUS - 0.01, wins=SPL.GOOD())
        SPL.put_run(root, 'r2_tied_split', 'p158_gpu1', dict(SPL.PRM), sus=SPL.SUS - 0.01, wins=SPL.GOOD())
        SPL.put_friction(root, {'p122': 'pass'})
        comp = SPL.run_collect_split(root, SRC)
    assert 'p158' in comp and 'p122' in comp


G8_WANT = {'通過': ('pass', 'PASS'), '算不出': ('open', '[數值]/cycles-not-computable'), '持續累積': ('fail', 'DESIGN/cyclic-ratcheting'),
           '超過位移限值': ('fail', 'DESIGN/cyclic-displacement-limit'), '超過位移限值（下界）': ('fail', 'DESIGN/cyclic-displacement-limit-lowerbound')}
R2_CLAUSE = " or str((w or {}).get('set') or '').startswith(R2_PREFIX)"


def _friction_windows(root, table):
    """table: design -> (set name, g56 mark or None) written into the friction verdict file of the sandbox."""
    f = os.path.join(root, 'evo', 'results', 'method', 'fric', 'verdicts.json'); v = json.load(open(f))
    for p, (set_, g56) in table.items(): v[p]['windows'] = {w: dict(set=set_, g56=g56) for w in ('flexion', 'extension')}
    json.dump(v, open(f, 'w'))


def prop_round2_twin_takes_the_cycle_verdict(src, root, verdict, with_twin=True):
    """6. p159 (round 2, run under process G from the start: friction windows of a round-2 set, no g56 mark) is the same design as p086 (first
    round, G56-switched, with a CYC8G verdict). Both get the class of that verdict. What went wrong (forecast run of 2026-12-26 in a copied
    tree, before any live run): p159 stood as "8 cycles not run" while p086 = p100 = p142 failed on p086's computed peaks.
    with_twin False: a round-2 design with no identical design among the CYC8G read-outs stays "8 cycles not run"."""
    if with_twin: SPL.put_run(root, 'physio_rot_split2', 'p086_gpu1', dict(SPL.PRM), sus=SPL.SUS - 0.01, wins=SPL.GOOD())
    SPL.put_run(root, 'r2_tied_split', 'p159_gpu1', dict(SPL.PRM), sus=SPL.SUS - 0.01, wins=SPL.GOOD())
    SPL.put_friction(root, {'p086': 'pass', 'p159': 'pass'} if with_twin else {'p159': 'pass'})
    _friction_windows(root, dict({'p159': ('pilot_mu03_r2GrN', None)}, **({'p086': ('pilot_g56Gr', dict(source='pilot_g56Gr/p086'))} if with_twin else {})))
    d = os.path.join(root, 'evo', 'results', 'method', 'e10'); os.makedirs(d, exist_ok=True)
    json.dump(dict(gate2=dict(ok=True), designs={'p086': dict(verdict=verdict, confirmed=verdict == '通過', why=[], record='pilot_cyc8g56GNdt/p086 (run A)',
                                                               runs=dict(A=dict(state='steady', max_inplane_mm=0.6, peak_posterior_mm=[0.6] * 8)))} if with_twin else {}),
              open(os.path.join(d, 'cyc8g.json'), 'w'))
    comp = SPL.run_collect_split(root, src)
    if not with_twin:
        assert (comp['p159']['verdict'], comp['p159']['class']) == ('open', '[觀測]/cycles-not-run'), f"a round-2 design without an 8-cycle record of its own or of an identical design: {comp['p159']['class']}"
        return
    for q in ('p086', 'p159'):
        assert (comp[q]['verdict'], comp[q]['class']) == G8_WANT[verdict], f"{q}: {comp[q]['verdict']} {comp[q]['class']}; the CYC8G verdict {verdict} of the identical design p086 gives {G8_WANT[verdict]}"


@pytest.mark.parametrize('verdict', sorted(G8_WANT))
def test_a_round2_design_takes_the_cycle_verdict_of_its_identical_design(tmp_path, verdict):
    with SPL.Box(tmp_path) as root: prop_round2_twin_takes_the_cycle_verdict(SRC, root, verdict)


def test_a_round2_design_without_a_twin_record_stays_cycles_not_run(tmp_path):
    with SPL.Box(tmp_path) as root: prop_round2_twin_takes_the_cycle_verdict(SRC, root, '通過', with_twin=False)


def test_the_property_catches_the_rule_without_round2(tmp_path):
    assert SRC.count(R2_CLAUSE) == 1, 'collect_split.py changed the rule that gives a round-2 design the CYC8G verdict of its identical design: rewrite this buggy twin'
    def run(src, verdict):
        with SPL.Box(tmp_path) as root: prop_round2_twin_takes_the_cycle_verdict(src, root, verdict)
    assert_catches(run, SRC.replace(R2_CLAUSE, ''), '超過位移限值（下界）')
    assert_catches(run, SRC.replace(R2_CLAUSE, ''), '通過')


TWINS_STORED = (('p158', 'p122'), ('p159', 'p086'), ('p159', 'p100'), ('p159', 'p142'))       # round-2 replicates of archive designs (results/round2/case_ids.json, role "replicate")


@pytest.mark.data
def test_stored_records_agree_with_the_state_of_the_hold():
    K = extract(SPL.CS, ['SETS', 'R2_PREFIX'])
    hold_in_force = not any(s.startswith(K.R2_PREFIX) for s in K.SETS)
    f = os.path.join(E, 'results', 'method', 'split', 'comp_by_design_merged.json')
    if not os.path.exists(f): pytest.skip('no stored merge')
    comp = {p: c for p, c in json.load(open(f)).items() if isinstance(c, dict)}
    held = []
    for p, c in comp.items():
        for w, r in (c.get('windows') or {}).items():
            s = (r or {}).get('source') or ''
            if s.split('/')[0].startswith(K.R2_PREFIX): held.append((p, w, s))
    if hold_in_force:
        assert not held, f'{len(held)} stored window records come from a held set (first: {held[:3]}): the hold would change the record of an archive design'
        return
    for a, b in TWINS_STORED:
        if a not in comp: continue                                  # the table was written before the round-2 sets were read: the next chain run adds the row
        assert b in (comp[a].get('duplicates') or []) and a in (comp[b].get('duplicates') or []), \
            f"{a} and {b} are the same design but the stored table does not pool them: {comp[a].get('duplicates')}, {comp.get(b, {}).get('duplicates')}"
    assert not held or any(a in comp for a, _ in TWINS_STORED), 'stored window records come from round-2 sets but no round-2 replicate has a row'
