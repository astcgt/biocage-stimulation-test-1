"""'The insertion reached its t 3.5 checkpoint' (F13FRIC pre-registration, ../biocage-evo/results/method/fric/F13FRIC_PREREGISTRATION.md lines 44-45;
audit item D-20261223-71).

Rule behind these properties: a segmented case is started with -dump=2, so the solver writes case.dmp at the end of EVERY analysis step. A
checkpoint file is therefore present after an insertion that failed in a later step. The statement 'reached the checkpoint' needs three
facts together: the insertion's own solver log (case.log, by name) ends with the normal end line, its last converged time is 3.5, and the
checkpoint file is there. The read program must also refuse a second read of a study that holds a verdict.

How the production code is reached: ops/f13fric_read.py is imported (it has a __main__ guard and runs nothing at import); its command
'reached <folder>' is started as the lane starts it. The four real insertions of the study are the positive control; a folder built here
with the checkpoint of an earlier step is the negative control (the old test, 'the file exists', says True for it).
"""
import glob, json, os, subprocess, sys
import pytest
from _harness import E

sys.path.insert(0, os.path.join(E, 'ops'))
import f13fric_read as FR

END = '\n N O R M A L   T E R M I N A T I O N\n'
ERR = '\n E R R O R   T E R M I N A T I O N\n'


def conv(*ts): return ''.join('------- converged at time : %s\n' % t for t in ts)


def folder(tmp_path, name, log, dmp=True, other_log=None):
    d = tmp_path / name; d.mkdir()
    if log is not None: (d / 'case.log').write_text(log)
    if dmp: (d / 'case.dmp').write_text('x')
    if other_log is not None: (d / 'stderr.log').write_text(other_log)
    return str(d)


CASES = [  # name, log text, checkpoint file, expected
    ('normal end at 3.5 with the file', conv(3.4, 3.5) + END, True, True),
    ('normal end at 3.5, no file', conv(3.4, 3.5) + END, False, False),
    ('error end in a later step, file of an earlier step', conv(2.5, 3.1) + ERR, True, False),
    ('stopped with no end line, file of an earlier step', conv(2.5, 3.1), True, False),
    ('normal end at another time', conv(2.0, 2.5) + END, True, False),
    ('normal end line and no converged step', END, True, False),
    ('last converged time above 3.5', conv(3.5, 3.9) + END, True, False),
    ('no solver log', None, True, False),
]


@pytest.mark.parametrize('name,log,dmp,want', CASES, ids=[c[0] for c in CASES])
def test_reached_needs_log_end_time_and_file(tmp_path, name, log, dmp, want):
    e = FR.insertion_end(folder(tmp_path, 'c', log, dmp))
    assert e['reached'] is want
    if not want and dmp: assert os.path.exists(os.path.join(str(tmp_path), 'c', 'case.dmp'))      # the old test would have said True here


@pytest.mark.parametrize('other', ['no end mark here\n', END, ''])
def test_another_log_file_in_the_folder_changes_nothing(tmp_path, other):
    ok = folder(tmp_path, 'ok', conv(3.5) + END, other_log=other); bad = folder(tmp_path, 'bad', conv(3.1) + ERR, other_log=other)
    assert FR.insertion_end(ok)['normal'] and FR.insertion_end(ok)['reached']
    assert not FR.insertion_end(bad)['normal'] and not FR.insertion_end(bad)['reached']


def test_no_folder_is_not_reached():
    assert FR.insertion_end(None) == dict(normal=False, t_last=None, reached=False)


@pytest.mark.parametrize('log,rc', [(conv(3.4, 3.5) + END, 0), (conv(2.5, 3.1) + ERR, 1), (conv(2.5, 3.1), 1)])
def test_lane_command_exit_code(tmp_path, log, rc):
    d = folder(tmp_path, 'c', log)
    assert subprocess.run([sys.executable, os.path.join(E, 'ops/f13fric_read.py'), 'reached', d], capture_output=True).returncode == rc


@pytest.mark.parametrize('p', FR.DESIGNS)
def test_the_four_insertions_of_the_study_reached_the_checkpoint(p):
    ins = sorted(glob.glob(os.path.join(FR.R, 'pilot_mu03G', p + '_gpu*')))
    if not ins: pytest.skip('run folder not on this disk')
    e = FR.insertion_end(ins[0])
    assert e == dict(normal=True, t_last=3.5, reached=True)


def test_lane_file_uses_the_log_test_not_the_bare_file_test():
    s = open(os.path.join(E, 'ops/f13fric_lane.sh')).read()
    assert 'f13fric_read.py reached $src' in s and '[ ! -f $src/case.dmp ]' not in s


@pytest.mark.parametrize('verdict', ['作廢', '通過', '不通過', '算不出'])
def test_second_read_is_refused_and_the_record_is_unchanged(tmp_path, monkeypatch, verdict):
    f = tmp_path / 'f13fric.json'; f.write_text(json.dumps(dict(designs={}, verdict=verdict), ensure_ascii=False)); before = f.read_bytes()
    monkeypatch.setattr(FR, 'F', str(f)); monkeypatch.setattr(FR, 'BEFORE', str(tmp_path / 'none')); monkeypatch.setattr(FR, 'OUT', str(tmp_path / 'none'))
    with pytest.raises(SystemExit) as x: FR.final()
    assert 'already made' in str(x.value) and f.read_bytes() == before
