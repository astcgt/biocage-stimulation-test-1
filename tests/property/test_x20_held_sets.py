"""Merged verdict classes (biocage-evo/ops/collect_split.py): run sets that are held out of the record.

Standing rule behind these properties (2026-12-26): whether the designs of round 2 of the design evolution enter the production record is PI
pending item 98 and is not decided. Until then the verdict chain must not take a design from a round-2 run set. What went wrong (found in a
chain run in a copied tree, before any live run): the identical-design scan read `al_v2/*/p*/case.json` of every set, so a round-2 replicate
of an archive design (p158 = p122; p159 = p086 = p100 = p142) entered the tables on the archive design's evidence: two new rows and four
changed `duplicates` fields, with no decision behind them.

Properties
  1. A design whose only run folders are in held sets has no record, and no archive design lists it as a duplicate.
  2. The hold is by the first part of the set name; an identical design in an ordinary set is pooled as before (the hold hides nothing else).
  3. No set that is the source of a stored record is held (data test on the stored tables).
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


def reads_round2(src=SRC, fixed_hold=False):
    """The source as a chain that reads round-2 tied sets has it: the two set lines changed as ops/r2_chain_mirror.py changes them."""
    for old, new in (("SETS = ('physio_rot_split2', 'physio_rot_split3', 'physio_rot_split4')", "SETS = ('physio_rot_split2', 'physio_rot_split3', 'physio_rot_split4', 'r2_tied_split', 'r2_tied_split_b', 'r2_tied_split_c')"),
                     ("ORDER = ('physio_rot_split4',", "ORDER = ('r2_tied_split_c', 'r2_tied_split_b', 'r2_tied_split', 'physio_rot_split4',")):
        assert src.count(old) == 1, f'collect_split.py changed a set line ({old[:30]}...): adapt this copy of the mirror patch'
        src = src.replace(old, new)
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
        with SPL.Box(tmp_path) as root: prop_round2_chain_pools_and_has_features(src, root)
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
    with SPL.Box(tmp_path) as root: prop_held(SRC, root, set_, with_build_copy)


def test_the_property_catches_the_scan_without_the_hold(tmp_path):
    def run(src, set_):
        with SPL.Box(tmp_path) as root: prop_held(src, root, set_, False)
    assert_catches(run, no_hold(), 'r2_tied_prerun')
    assert_catches(run, no_hold(), 'pilot_mu03_r2G')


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


@pytest.mark.data
def test_no_source_of_a_stored_record_is_in_a_held_set():
    K = extract(SPL.CS, ['R2_PREFIX'])
    f = os.path.join(E, 'results', 'method', 'split', 'comp_by_design_merged.json')
    if not os.path.exists(f): pytest.skip('no stored merge')
    held = []
    for p, c in json.load(open(f)).items():
        if not isinstance(c, dict): continue
        for w, r in (c.get('windows') or {}).items():
            s = (r or {}).get('source') or ''
            if s.split('/')[0].startswith(K.R2_PREFIX): held.append((p, w, s))
    assert not held, f'{len(held)} stored window records come from a held set (first: {held[:3]}): the hold would change the record of an archive design'
