"""Case ids of new designs (PI 2026-12-11, pending item 43 U2 「照建議」).

Standing rule behind these properties (not a fixed error):
  The verdict chain keys a design on the first 4 characters of its case dir (pNNN) and has no height field. So two runs must never share
  a pNNN, and a new design must never reuse a first-round id. Ids p150+ are handed out only by ../biocage-evo/ops/alloc_case_ids.py into
  ../biocage-evo/results/round2/case_ids.json; the new-design runner (scripts/5_compute/h63_new_design_runner.py, check_case_id) accepts
  a p150-p899 id only when that table gives it to the same design and height, refuses p000-p149 (except a reproduction test of that
  design outside the round-2 sets), and refuses the test ids p900-p999 in a round-2 set.

How the production code is reached: both programs have __main__ guards and are imported. No file is written; the allocator is called
with an in-memory table and an explicit set of ids already on disk.
"""
import os
import pytest
from hypothesis import given, settings, strategies as st
from _harness import P, load_module, assert_catches

h63 = load_module(os.path.join(P, 'scripts', '5_compute', 'h63_new_design_runner.py'))
alloc = load_module(os.path.join(os.path.dirname(P), 'biocage-evo', 'ops', 'alloc_case_ids.py'))

TABLE = {'rows': [dict(id='p150', batch='b1', design='A-01', height_mm=0.8), dict(id='p151', batch='b1', design='A-01', height_mm=0.5)]}
# (pid, design, height, set, reproduce) -> accepted?
CASES = [
    (('p061', 'accept_p061', 0.8, 'dryrun_b10', True), True),        # reproduction of a first-round design, test set
    (('p061', 'A-01', 0.8, 'dryrun_b10', False), False),             # first-round id for a new design
    (('p061', 'accept_p061', 0.8, 'pilot_mu03_r2G', True), False),   # reproduction inside the round-2 set
    (('p901', 'smoke_A', 0.8, 'pilot_smokeG', False), True),         # test id in a test set
    (('p901', 'smoke_A', 0.8, 'pilot_mu03_r2G', False), False),      # test id in the round-2 set
    (('p150', 'A-01', 0.8, 'pilot_mu03_r2G', False), True),          # in the table, same design and height
    (('p150', 'A-01', 0.5, 'pilot_mu03_r2G', False), False),         # in the table for another height
    (('p150', 'A-02', 0.8, 'pilot_mu03_r2G', False), False),         # in the table for another design
    (('p152', 'A-02', 0.8, 'pilot_mu03_r2G', False), False),         # not in the table
]


def accepted(check, args):
    pid, design, h, s, rep = args
    try: check(pid, design, h, s, table=TABLE, reproduce=rep); return True
    except SystemExit: return False


def prop_case_id_rule(check):
    for args, want in CASES:
        assert accepted(check, args) == want, f'{args}: accepted {not want}, expected {want}'


def test_runner_case_id_rule():
    prop_case_id_rule(h63.check_case_id)


def test_case_id_rule_catches_a_runner_that_accepts_any_id():
    def any_id(pid, design, height, set_name, table=None, reproduce=False): return None
    assert_catches(prop_case_id_rule, any_id)


def prop_allocation(allocate, props, table, disk):
    new = allocate(props, 'b2', table, disk)
    ids = [int(r['id'][1:]) for r in new]; old = {int(r['id'][1:]) for r in table['rows']}
    assert len(new) == sum(len(p['runs']) for p in props), 'one id per (design, height)'
    assert len(set(ids)) == len(ids) and not (set(ids) & (old | disk)), 'an id was handed out twice or collides with a folder on disk'
    assert all(150 <= i < 900 for i in ids), 'an id outside p150-p899'
    again = allocate(props, 'b2', dict(rows=table['rows'] + new), disk)
    assert again == [], 'running the allocator twice handed out new ids'


PROPS = st.lists(st.fixed_dictionaries({'runs': st.lists(st.sampled_from([0.5, 0.8]), min_size=1, max_size=2, unique=True)}), min_size=1, max_size=8)


@settings(max_examples=60, deadline=None)
@given(PROPS, st.sets(st.integers(140, 175), max_size=10))
def test_allocator_hands_out_unique_new_ids(raw, disk):
    props = [dict(id=f'A-{i:02d}', source='test', family='axial_mix', runs=[dict(height_mm=h) for h in p['runs']]) for i, p in enumerate(raw)]
    prop_allocation(alloc.allocate, props, {'rows': [dict(id='p150', batch='b1', design='X', height_mm=0.8)]}, set(disk))


def test_allocation_property_catches_an_allocator_that_ignores_the_disk():
    def blind(proposals, batch, table, disk): return alloc.allocate(proposals, batch, table, set())
    props = [dict(id='A-01', source='test', runs=[dict(height_mm=0.8), dict(height_mm=0.5)])]
    assert_catches(prop_allocation, blind, props, {'rows': []}, {150, 151})
