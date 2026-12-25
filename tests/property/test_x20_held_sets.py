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

How the production code is reached
  The sandbox of test_a4_split_classes.py: the production statements of collect_split.py run on a generated tree under pytest's temporary
  directory. Buggy twin = the production source with the hold taken out of the scan.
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
    K = extract(SPL.CS, ['HELD_PREFIX'])
    f = os.path.join(E, 'results', 'method', 'split', 'comp_by_design_merged.json')
    if not os.path.exists(f): pytest.skip('no stored merge')
    held = []
    for p, c in json.load(open(f)).items():
        if not isinstance(c, dict): continue
        for w, r in (c.get('windows') or {}).items():
            s = (r or {}).get('source') or ''
            if s.split('/')[0].startswith(K.HELD_PREFIX): held.append((p, w, s))
    assert not held, f'{len(held)} stored window records come from a held set (first: {held[:3]}): the hold would change the record of an archive design'
