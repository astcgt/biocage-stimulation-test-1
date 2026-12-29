"""The check before the one read of the 24-cycle study (../biocage-evo/ops/cyc24_preread.py; not a registered read program).

Standing rule behind these properties (2026-12-26, extended 2026-12-28): the one read of CYC24 cannot be made again, and the read program
takes more files than its own input list asks for. The check must refuse whenever a file the read takes is gone, and its "PREREAD OK"
must mean "the read may be made now".

What went wrong: the first list (2026-12-26) left out run A's own schedule file (layer-B audit, item D-20261226-184); the check said OK
while both lanes were still running; a leg that was started and cut is read by the read program too, and with its files gone its peak
over the limit no longer stood against a pass while the check said OK (audit 2026-12-28a, item D-20261228-12); an end record that was
gone hid its leg from the check (found by hiding each file in turn, 2026-12-28).

Properties (a small stand-in tree per test; the gate evaluation of the read program is replaced by "the lane's record as it is on disk";
no real case folder is opened)
  1. A whole tree (segment 2 with a cut first leg and a gated second leg, both lanes done) gives PREREAD OK.
  2. Every file the check lists, taken away alone, gives NOT OK. Run A's schedule file is among them by name.
  3. The start mark of the cut leg taken away gives NOT OK (the lane log holds the start line).
  4. A lane without its done line gives NOT OK.
  5. A gate that no longer equals the lane's record gives NOT OK.
  6. The check writes nothing.
  7. A cut leg the read would not count (an emptied log; a mechanism check that fails) gives NOT OK, until a written reason of 40
     characters or more lies in the acknowledgement file of that leg; then the leg is printed as LOOKED AT and the answer is OK.
  8. A start mark that is gone cannot be acknowledged.
  9. An absent file of a cut leg cannot be acknowledged: a written note does not clear the case of a deleted file.

What these properties do NOT hold (short re-read of the audit 2026-12-28a): the list of property 2 is the check's own list, tied only by
a lower bound of its length and by one file name, not by a record of what the read program opens; the gate and the mechanism evaluation
are stand-ins here (the real ones run in the check on the real folders); property 6 looks inside the stand-in tree only.
"""
import json, os, sys
import pytest
from _harness import E

sys.path.insert(0, os.path.join(E, 'ops'))
import cyc24_read as R, cyc24_preread as Q


def world(root, monkeypatch):
    root = str(root)
    def put(f, text='x'):
        os.makedirs(os.path.dirname(f), exist_ok=True); open(f, 'w').write(text)
    rec = []
    for p in R.DESIGNS:
        cd, src, _ = R.paths(p, root)
        for g in R.LOGS: put(os.path.join(src, g)); put(os.path.join(src, 'w_flexion', g))
        put(os.path.join(src, 'launch.json'), '{}'); put(os.path.join(src, 'w_flexion', 'physio_schedule.json'), '{}')
        put(os.path.join(cd, 'w_flexion', 'physio_schedule.json'), '{}')
        put(os.path.join(cd, 'w_S1', 'case.json'), json.dumps(dict(params=dict(restart_source=os.path.relpath(src, root)))))
        put(os.path.join(cd, 'relay_legs.json'), json.dumps(dict(legs={'S2': dict(archive='../start_S2.dmp')})))
        put(os.path.join(cd, 'start_S2.dmp'))
        for l in ('S1', 'S2b', 'S3'):                                   # gated legs
            put(os.path.join(cd, 'resources_%s.json' % l), '{}'); put(os.path.join(cd, 'launch_%s.json' % l), '{}')
            put(os.path.join(cd, 'gate_%s.json' % l), json.dumps(dict(ok=True, checks={'normal end': True})))
            put(os.path.join(cd, 'w_' + l, 'leg_end.dmp')); put(os.path.join(cd, 'started_at_' + l)); put(os.path.join(cd, 'done_' + l))
            for g in R.LOGS: put(os.path.join(cd, 'w_' + l, g))
        put(os.path.join(cd, 'started_at_S2')); put(os.path.join(cd, 'launch_S2.json'), '{}'); put(os.path.join(cd, 'stderr_S2.log'))   # the cut leg
        put(os.path.join(cd, 'w_S2', 'case.log'))
        for g in R.LOGS: put(os.path.join(cd, 'w_S2', g))
        put(Q.lane_log(p, root), ''.join('12-28 00:00 leg %s start on GPU 3 (idle)\n' % l for l in ('S1', 'S2', 'S2b', 'S3')) + '12-28 01:00 CYC24 LANE DONE %s: three gated segments\n' % p)
        s = [os.path.join(root, 'stored_%s_%s.json' % (p, t)) for t in 'AB']
        for f in s: put(f, '{}')
        rec.append((p, tuple(s)))
    monkeypatch.setattr(R, 'stored_records', lambda p: dict(rec)[p])
    monkeypatch.setattr(R, 'leg_mechanism', lambda p, leg, root=None: dict(leg=leg, ok=True, checks={'stick-memory line in the log': True}))
    monkeypatch.setattr(R, 'gate_leg', lambda p, leg, root=None, write=True: json.load(open(os.path.join(R.paths(p, root)[0], 'gate_%s.json' % leg))))
    return root


def run(root, capsys):
    rc = Q.main(root); out = capsys.readouterr().out.strip().splitlines()
    return rc, out[-1], out


def listed(root):
    fs = []
    for p in R.DESIGNS:
        fs += Q.need(p, root)[2][1:]
        for k, l, lf, d in Q.legs(p, root): fs += lf
        for l, sf in Q.started(p, root): fs += sf
    return sorted(set(fs))


def test_a_whole_tree_is_ok(tmp_path, monkeypatch, capsys):
    root = world(tmp_path, monkeypatch); rc, last, out = run(root, capsys)
    assert (rc, last) == (0, 'PREREAD OK'), out
    assert any('started leg S2 that is not a gated leg' in x for x in out)


def test_every_listed_file_taken_away_alone_refuses(tmp_path, monkeypatch, capsys):
    root = world(tmp_path, monkeypatch); fs = listed(root); still_ok = []
    a = os.path.join(R.paths('p094', root)[1], 'w_flexion', 'physio_schedule.json'); assert a in fs          # D-20261226-184
    assert len(fs) >= 2 * (13 + 3 * 7 + 8)
    for f in fs:
        os.rename(f, f + '.away'); rc, last, _ = run(root, capsys); os.rename(f + '.away', f)
        if rc != 1 or not last.startswith('PREREAD NOT OK'): still_ok.append(os.path.relpath(f, root))
    assert not still_ok, still_ok
    assert run(root, capsys)[0] == 0


def test_a_start_mark_that_is_gone_does_not_hide_the_cut_leg(tmp_path, monkeypatch, capsys):
    root = world(tmp_path, monkeypatch); os.remove(os.path.join(R.paths('p110', root)[0], 'started_at_S2'))
    rc, last, out = run(root, capsys)
    assert rc == 1 and any('ABSENT' in x and 'started_at_S2' in x for x in out), out


def test_a_lane_without_its_done_line_refuses(tmp_path, monkeypatch, capsys):
    root = world(tmp_path, monkeypatch); f = Q.lane_log('p094', root)
    open(f, 'w').write(''.join(x for x in open(f).readlines() if 'LANE DONE' not in x))
    rc, last, out = run(root, capsys)
    assert rc == 1 and any('the read is not allowed yet' in x for x in out), out


def test_a_gate_that_changed_refuses(tmp_path, monkeypatch, capsys):
    root = world(tmp_path, monkeypatch)
    monkeypatch.setattr(R, 'gate_leg', lambda p, leg, root=None, write=True: dict(ok=leg != 'S3', checks={'normal end': leg != 'S3'}))
    rc, last, out = run(root, capsys)
    assert rc == 1 and sum('GATE' in x for x in out) == 4, out          # two lines (ok, the check) for S3 of each design


def test_the_check_writes_nothing(tmp_path, monkeypatch, capsys):
    root = world(tmp_path, monkeypatch)
    snap = lambda: sorted((os.path.join(d, f), os.stat(os.path.join(d, f)).st_mtime_ns, os.path.getsize(os.path.join(d, f))) for d, _, fl in os.walk(root) for f in fl)
    a = snap(); run(root, capsys); assert snap() == a


ACK = 'human_study/al_v2/gap_1208/cyc24_preread_ack_%s_%s.txt'


def test_an_emptied_log_of_a_cut_leg_refuses(tmp_path, monkeypatch, capsys):
    root = world(tmp_path, monkeypatch); open(os.path.join(R.paths('p094', root)[0], 'w_S2', R.LOGS[0]), 'w').close()
    rc, last, out = run(root, capsys)
    assert rc == 1 and any('LOOK empty' in x for x in out) and any('the read would count it: False' in x for x in out), out
    open(os.path.join(R.paths('p094', root)[0], 'w_S2', 'case.log'), 'w').close()
    assert sum('LOOK empty' in x for x in run(root, capsys)[2]) == 2


def test_a_leg_the_read_would_not_count_refuses_until_a_written_reason(tmp_path, monkeypatch, capsys):
    root = world(tmp_path, monkeypatch)
    monkeypatch.setattr(R, 'leg_mechanism', lambda p, leg, root=None: dict(leg=leg, ok=p != 'p110', checks={'the file the leg started from is unchanged': p != 'p110'}))
    rc, last, out = run(root, capsys)
    assert rc == 1 and any('LOOK mechanism check fails: the file the leg started from is unchanged' in x for x in out), out
    f = os.path.join(root, ACK % ('p110', 'S2')); open(f, 'w').write('too short')
    assert run(root, capsys)[0] == 1
    open(f, 'w').write('2026-12-28 looked at by hand: the start file was replaced by the lane at its second start, see the lane log')
    assert run(root, capsys)[0] == 1                                     # a reason that does not quote the line clears nothing (D-20261228-39 a)
    line = 'mechanism check fails: the file the leg started from is unchanged'
    open(f, 'w').write(line + '\n' + 'short')
    assert run(root, capsys)[0] == 1                                     # the 40 characters are counted beside the quoted line (c)
    open(f, 'w').write('2026-12-28 looked at by hand: the start file was replaced by the lane at its second start, see the lane log\n' + line)
    rc, last, out = run(root, capsys)
    assert (rc, last) == (0, 'PREREAD OK') and any('LOOKED AT' in x for x in out) and any('(looked at) mechanism check fails' in x for x in out), out
    open(os.path.join(root, ACK % ('p094', 'S2')), 'w').write('a reason for a leg that has nothing to look at changes nothing at all')
    assert run(root, capsys)[0] == 0


def test_a_start_mark_that_is_gone_cannot_be_acknowledged(tmp_path, monkeypatch, capsys):
    root = world(tmp_path, monkeypatch); os.remove(os.path.join(R.paths('p110', root)[0], 'started_at_S2'))
    open(os.path.join(root, ACK % ('p110', 'S2')), 'w').write('a long written reason that would cover a leg the read would not count')
    rc, last, out = run(root, capsys)
    assert rc == 1 and any('ABSENT' in x and 'started_at_S2' in x for x in out), out


@pytest.mark.parametrize('gone', ['stderr_S2.log', 'launch_S2.json', 'start_S2.dmp', 'w_S2/case.log', 'w_S2/' + R.LOGS[0]])
def test_an_absent_file_of_a_cut_leg_cannot_be_acknowledged(gone, tmp_path, monkeypatch, capsys):
    root = world(tmp_path, monkeypatch); os.remove(os.path.join(R.paths('p094', root)[0], gone))
    open(os.path.join(root, ACK % ('p094', 'S2')), 'w').write('2026-12-28 looked at by hand: a long written reason that must not clear an absent file')
    rc, last, out = run(root, capsys)
    assert rc == 1 and any('ABSENT' in x and os.path.basename(gone) in x for x in out) and not any('LOOKED AT' in x for x in out), out


def test_a_note_clears_only_the_lines_it_quotes(tmp_path, monkeypatch, capsys):
    """register item D-20261228-39 (a): a note written for one line does not clear a line that comes up later"""
    root = world(tmp_path, monkeypatch)
    monkeypatch.setattr(R, 'leg_mechanism', lambda p, leg, root=None: dict(leg=leg, ok=p != 'p110', checks={'the file the leg started from is unchanged': p != 'p110'}))
    f = os.path.join(root, ACK % ('p110', 'S2'))
    open(f, 'w').write('looked at by hand, the reason is written in the record entry of that day and it is long enough\nmechanism check fails: the file the leg started from is unchanged')
    assert run(root, capsys)[0] == 0
    cd = R.paths('p110', root)[0]; open(os.path.join(cd, 'w_S2', R.LOGS[0]), 'w').close()      # later: a log of the same leg is emptied
    rc, last, out = run(root, capsys)
    assert rc == 1 and last == 'PREREAD NOT OK (1)' and any('LOOK empty' in x for x in out) and any('(looked at) mechanism check fails' in x for x in out), out


def test_a_mechanism_check_that_cannot_be_evaluated_cannot_be_acknowledged(tmp_path, monkeypatch, capsys):
    """register item D-20261228-39 (b)"""
    root = world(tmp_path, monkeypatch)
    def boom(p, leg, root=None):
        if p == 'p110': raise ValueError('stand-in: the C3 log is cut inside a line')
        return dict(leg=leg, ok=True, checks={})
    monkeypatch.setattr(R, 'leg_mechanism', boom)
    rc, last, out = run(root, capsys); line = [x for x in out if 'mechanism could not be evaluated' in x]
    assert rc == 1 and line and 'cannot be acknowledged' in line[0], out
    open(os.path.join(root, ACK % ('p110', 'S2')), 'w').write('a long written reason of more than forty characters, and the quoted line:\n' + line[0].split(') ', 1)[1])
    rc, last, out = run(root, capsys)
    assert rc == 1 and not any('LOOKED AT' in x for x in out), out


def test_an_ended_leg_that_is_not_gated_is_asked_for_the_same_files(tmp_path, monkeypatch, capsys):
    """2026-12-30: stderr log, FEBio log and start file are listed for a started leg that is not a gated leg also when it has an end record"""
    root = world(tmp_path, monkeypatch)
    cd = R.paths('p094', root)[0]; open(os.path.join(cd, 'resources_S2.json'), 'w').write('{}')      # S2 ended with a record and has no gate record: a started leg that is not gated
    names = {os.path.basename(f) for f in dict(Q.started('p094', root))['S2']}
    assert {'started_at_S2', 'launch_S2.json', 'stderr_S2.log', 'case.log', 'start_S2.dmp'} <= names and len(names) == 5 + len(R.LOGS)
    os.remove(os.path.join(cd, 'stderr_S2.log')); rc, last, out = run(root, capsys)
    assert rc == 1 and any('ABSENT' in x and 'stderr_S2.log' in x for x in out), out
