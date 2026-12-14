"""Tied screening stage of the new-design runner (PI 2026-12-11 「43 照建議」, pending item 43 U4; built 2026-12-12).

Standing rule behind these properties (not a fixed error):
  A new design is read by the same compression gate as the 149 first-round designs only when its tied runs are built by the same rule:
  params = settings + the first-round reference class + the template keys + mesh, height, genes; split amplitudes = h28 rot_targets()
  from the design's OWN prerun (per-window fallback only where the prerun did not reach that peak, as in the first round). A design
  with no finished prerun at all must be refused, not given the fallback amplitude in every window.

How the production code is reached: h63 has a __main__ guard and is imported; h28 is imported by h63.load_h28() with an empty argument
list. The data tests read the first-round params files (physio_v3, physio_rot_split2); nothing is written.
"""
import os
from _harness import P, load_module, assert_catches

h63 = load_module(os.path.join(P, 'scripts', '5_compute', 'h63_new_design_runner.py'))
S = h63.settings()


def test_tied_composer_gives_back_every_first_round_params_file():
    for stage in h63.TIED_STAGES:
        tmpl, ref = h63.template_ref(S, h63.TIED_STAGES[stage]['ref'], h63.TIED_STAGES[stage]['extra'])
        st = h63.tied_selftest(S, stage, tmpl, ref)
        assert st['n_files'] >= 40 and not st['differing'], (stage, st['n_files'], st['differing'][:3])


def prop_refuses_without_prerun(amplitudes, h28):
    rot, info = amplitudes(h28, 'p062', 'no_such_prerun_set_x8')
    assert rot is None and 'refused' in info, 'a design with no finished prerun got amplitudes'
    rot, info = amplitudes(h28, 'p062', 'physio_v3')
    assert rot is not None and info['windows_on_fallback'] == [], 'p062 has a complete prerun: its amplitudes come from it'


def test_split_amplitudes_need_the_designs_own_prerun():
    prop_refuses_without_prerun(h63.tied_amplitudes, h63.load_h28())


def test_refusal_property_catches_a_silent_fallback():
    def silent(h28, pid, prerun_set, prev_set=None):
        rot = h28.rot_targets(pid, v3=os.path.join(P, h63.AL, prerun_set))      # every window on the fallback when the set is empty
        return rot, dict(windows_on_fallback=[])
    assert_catches(prop_refuses_without_prerun, silent, h63.load_h28())


def test_round2_tied_sets_refuse_test_ids_and_first_round_ids():
    for s in h63.TIED_ROUND2_SETS:
        for pid, rep in (('p901', False), ('p062', True)):
            try: h63.check_case_id(pid, 'A-01', 0.8, s, table={'rows': []}, reproduce=rep); ok = True
            except SystemExit: ok = False
            assert not ok, f'{pid} accepted in the round-2 tied set {s}'


def test_round2_tied_classes_equal_their_first_round_classes():
    c = S['classes']; a = 'human_study/al_v2/'
    for new, src in (('r2_tied_prerun', 'physio_v3'), ('r2_tied_split', 'physio_rot_split2'), ('r2_tied_split_b', 'physio_rot_split3'), ('r2_tied_split_c', 'physio_rot_split4')):
        assert c[a + new + '/'] == c[a + src + '/'], new
