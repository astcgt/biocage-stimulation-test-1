"""Change of ops/cyc24_preread.py (the check before the one read of the 24-cycle study; not a registered read program) after register item
D-20261228-39 of the layer-B audit 2026-12-28b, with its test. Applied to the live tree after the end line of the audit pass that was running.
usage: python3 apply_preread_d39.py <evo root> <platform root> [--check]"""
import sys, os
evo, plat = sys.argv[1], sys.argv[2]; check = '--check' in sys.argv[3:]
EDITS = {
 os.path.join(evo, 'ops/cyc24_preread.py'): [
  ('''            files = [mark, os.path.join(cd, 'launch_%s.json' % l)] + [os.path.join(w, x) for x in R.LOGS]
            if not os.path.isfile(os.path.join(cd, 'resources_%s.json' % l)):
                files += [os.path.join(cd, 'stderr_%s.log' % l), os.path.join(w, 'case.log'), os.path.normpath(os.path.join(w, L.get('archive') or 'no archive recorded'))]
''',
   '''            files = [mark, os.path.join(cd, 'launch_%s.json' % l)] + [os.path.join(w, x) for x in R.LOGS]
            # 2026-12-30: for every such leg, with or without an end record (the rule text of pending item 109 lists these files for each of them)
            files += [os.path.join(cd, 'stderr_%s.log' % l), os.path.join(w, 'case.log'), os.path.normpath(os.path.join(w, L.get('archive') or 'no archive recorded'))]
'''),
  ('''            seen = bool(look) and len(note) >= 40
''',
   '''            # 2026-12-30 (register item D-20261228-39): a note clears only a line that it quotes word for word, and only with 40 characters of
            # reason beside the quoted lines; "the mechanism could not be evaluated" is never cleared (nobody knows what the read would do with the leg)
            hard = [x for x in look if x.startswith('mechanism could not be evaluated')]; rest = note
            for x in look: rest = rest.replace(x, '')
            seen = [x for x in look if x not in hard and x in note] if len(rest.strip()) >= 40 else []
'''),
  ('''            for x in look: print('      ' + ('(looked at) ' if seen else 'LOOK ') + x)
            bad += len(mark) + len(sm) + (0 if seen else len(look))''',
   '''            for x in look: print('      ' + ('(looked at) ' if x in seen else 'LOOK (cannot be acknowledged) ' if x in hard else 'LOOK ') + x)
            bad += len(mark) + len(sm) + len(look) - len(seen)'''),
  ('''Layer-B audit 2026-12-28a (same day), two more parts.''',
   '''2026-12-30, register item D-20261228-39 of the layer-B audit 2026-12-28b (before any use; no acknowledgement file exists). (a) A note in
the acknowledgement file clears only a LOOK line that it quotes word for word; a line that comes up later is not cleared by an older note.
(b) The line "mechanism could not be evaluated" cannot be acknowledged. (c) The 40 characters are counted beside the quoted lines. Also: the
stderr log, the FEBio log and the file the leg started from are listed for every started leg that is not a gated leg, with or without an end
record (the rule text of pending item 109).
Layer-B audit 2026-12-28a (same day), two more parts.'''),
 ],
 os.path.join(plat, 'tests/property/test_x26_cyc24_preread.py'): [
  ('''    open(f, 'w').write('2026-12-28 looked at by hand: the start file was replaced by the lane at its second start, see the lane log')
    rc, last, out = run(root, capsys)
    assert (rc, last) == (0, 'PREREAD OK')''',
   '''    open(f, 'w').write('2026-12-28 looked at by hand: the start file was replaced by the lane at its second start, see the lane log')
    assert run(root, capsys)[0] == 1                                     # a reason that does not quote the line clears nothing (D-20261228-39 a)
    line = 'mechanism check fails: the file the leg started from is unchanged'
    open(f, 'w').write(line + '\\n' + 'short')
    assert run(root, capsys)[0] == 1                                     # the 40 characters are counted beside the quoted line (c)
    open(f, 'w').write('2026-12-28 looked at by hand: the start file was replaced by the lane at its second start, see the lane log\\n' + line)
    rc, last, out = run(root, capsys)
    assert (rc, last) == (0, 'PREREAD OK')'''),
 ],
}
APPEND = '''

def test_a_note_clears_only_the_lines_it_quotes(tmp_path, monkeypatch, capsys):
    """register item D-20261228-39 (a): a note written for one line does not clear a line that comes up later"""
    root = world(tmp_path, monkeypatch)
    monkeypatch.setattr(R, 'leg_mechanism', lambda p, leg, root=None: dict(leg=leg, ok=p != 'p110', checks={'the file the leg started from is unchanged': p != 'p110'}))
    f = os.path.join(root, ACK % ('p110', 'S2'))
    open(f, 'w').write('looked at by hand, the reason is written in the record entry of that day and it is long enough\\nmechanism check fails: the file the leg started from is unchanged')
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
    open(os.path.join(root, ACK % ('p110', 'S2')), 'w').write('a long written reason of more than forty characters, and the quoted line:\\n' + line[0].split(') ', 1)[1])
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
'''
plan = {}
for f, eds in EDITS.items():
    s = open(f, encoding='utf-8').read()
    for a, b in eds:
        n = s.count(a)
        if n != 1: sys.exit('anchor found %d times in %s (wanted once), nothing written:\n%s' % (n, f, a[:160]))
        s = s.replace(a, b)
    if f.endswith('test_x26_cyc24_preread.py'):
        if 'test_a_note_clears_only_the_lines_it_quotes' in s: sys.exit('the new tests are there already: nothing written')
        s = s.rstrip('\n') + '\n' + APPEND
    plan[f] = s
if check: print('every anchor found once; nothing written'); sys.exit(0)
for f, s in plan.items(): open(f, 'w', encoding='utf-8').write(s)
print('applied to', *plan)
