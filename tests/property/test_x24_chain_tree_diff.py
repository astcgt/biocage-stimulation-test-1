"""The comparison of two result trees (biocage-evo/ops/chain_tree_diff.py): the check after a live run of the verdict chain.

Standing rule behind these properties (2026-12-26): a rerun of the verdict chain is first made in a copied tree (the forecast); after the live run
the live tables must be the forecast. `chain_tree_diff.py <forecast> <live> --expect-equal` is that check, so it must not call two trees equal when a
design record, a class or a count differs, and it must not call them different because of a time stamp alone.

What went wrong (2026-12-26): the first live run under a waiting program was compared with its forecast by a list of class changes and a count of
changed files; the commit message then said "ten files equal" where five differed in time fields. The comparison had no program of its own.

Properties
  1. Two trees with the same tables are equal; a changed time field alone gives "time-only", and --expect-equal is met (exit 0).
  2. A changed value of one design is reported with that design's name, in a per-design dictionary, in a list of records and in a CSV row;
     --expect-equal is not met (exit 1).
  3. A file that exists in one tree only is reported and fails --expect-equal.
  4. A changed class of a design appears in the class list of the output.
Buggy twins: the program with the time fields extended by a value field ('class'); the program whose --expect-equal accepts "differs".

Not covered: files outside results/method; *.log files (left out on purpose); the meaning of a reported difference.
"""
import json, os, subprocess, sys
import pytest
from _harness import E

PROG = os.path.join(E, 'ops', 'chain_tree_diff.py')
SRC = open(PROG, encoding='utf-8').read() if os.path.exists(PROG) else ''
pytestmark = pytest.mark.skipif(not SRC, reason='ops/chain_tree_diff.py is not in the evolution repository')
COMP = 'results/method/split/comp_by_design_merged.json'


def tree(root, name, comp=None, rows=None, csv=None, extra=None, time='2026-12-26T08:25'):
    t = os.path.join(root, name)
    files = {COMP: dict(_meta=dict(time=time), **(comp or {'p001': dict(verdict='fail', **{'class': 'DESIGN/x'}), 'p150': dict(verdict='open', **{'class': '[觀測]/y'})})),
             'results/method/fric/verdicts.json': dict(generated=time, designs=rows or [dict(design='p001', v=1.0), dict(design='p150', v=2.0)]),
             'results/method/mu_req_field.csv': csv or 'design,mu\np001,0.2\np150,0.3\n', 'results/method/verdict_chain.log': f'run at {time}\n'}
    files.update(extra or {})
    for f, c in files.items():
        p = os.path.join(t, f); os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'w').write(c if isinstance(c, str) else json.dumps(c, indent=1, ensure_ascii=False))
    return t


def run(a, b, *flags, src=None, tmp=None):
    prog = PROG
    if src is not None: prog = os.path.join(tmp, 'twin.py'); open(prog, 'w').write(src)
    out = os.path.join(os.path.dirname(a), 'diff.json')
    q = subprocess.run([sys.executable, prog, a, b, '--json', out, *flags], capture_output=True, text=True)
    return q.returncode, json.load(open(out)), q.stdout


def prop_time_only(src, tmp):
    a = tree(tmp, 'a'); b = tree(tmp, 'b', time='2026-12-27T10:00')
    rc, res, _ = run(a, b, '--expect-equal', src=src, tmp=tmp)
    assert rc == 0 and res['states']['differs'] == 0 and res['states']['time-only'] == 2 and not res['class_moved'], f'time stamps alone: rc {rc}, {res["states"]}'
    rc, res, _ = run(a, a, '--expect-equal', src=src, tmp=tmp)
    assert rc == 0 and res['states']['equal'] == res['files'], f'a tree against itself: rc {rc}, {res["states"]}'


def prop_design_change(src, tmp):
    a = tree(tmp, 'a')
    b = tree(tmp, 'b', comp={'p001': dict(verdict='pass', **{'class': 'PASS'}), 'p150': dict(verdict='open', **{'class': '[觀測]/y'})},
             rows=[dict(design='p001', v=1.0), dict(design='p150', v=2.5)], csv='design,mu\np001,0.25\np150,0.3\n', time='2026-12-27T10:00')
    rc, res, out = run(a, b, '--expect-equal', src=src, tmp=tmp)
    by = {r['file']: r for r in res['rows']}
    assert rc == 1, f'--expect-equal was met although three tables differ: {out}'
    assert by[COMP]['state'] == 'differs' and by[COMP]['first_round'] == ['p001'] and by[COMP]['later'] == [], f'per-design dictionary: {by[COMP]}'
    assert by['results/method/fric/verdicts.json']['later'] == ['p150'] and by['results/method/fric/verdicts.json']['first_round'] == [], 'list of records: the changed design is not named'
    assert by['results/method/mu_req_field.csv']['first_round'] == ['p001'], 'CSV: the changed row is not named'
    assert list(res['class_moved']) == ['p001'] and res['class_moved']['p001']['B'] == ['pass', 'PASS'], f'class list: {res["class_moved"]}'
    assert res['verdict_counts_A'] == {'fail': 1, 'open': 1} and res['verdict_counts_B'] == {'open': 1, 'pass': 1}, 'verdict counts'


def test_time_fields_alone_are_not_a_difference(tmp_path): prop_time_only(None, str(tmp_path))


def test_a_changed_design_is_named_and_fails_the_check(tmp_path): prop_design_change(None, str(tmp_path))


def test_a_file_in_one_tree_only_fails_the_check(tmp_path):
    a = tree(str(tmp_path), 'a'); b = tree(str(tmp_path), 'b', extra={'results/method/split/new_table.json': dict(x=1)})
    rc, res, _ = run(a, b, '--expect-equal')
    assert rc == 1 and res['states']['only-in-B'] == 1
    rc, res, _ = run(b, a, '--expect-equal')
    assert rc == 1 and res['states']['only-in-A'] == 1


def test_the_log_file_is_left_out(tmp_path):
    a = tree(str(tmp_path), 'a'); b = tree(str(tmp_path), 'b')
    open(os.path.join(b, 'results/method/verdict_chain.log'), 'a').write('one more run\n')
    rc, res, _ = run(a, b, '--expect-equal')
    assert rc == 0 and res['files'] == 3


def test_the_properties_catch_the_buggy_twins(tmp_path):
    old = "TIME_KEYS = {'time',"
    assert SRC.count(old) == 1, 'chain_tree_diff.py changed its time fields: rewrite this buggy twin'
    with pytest.raises(AssertionError): prop_design_change(SRC.replace(old, "TIME_KEYS = {'class', 'verdict', 'v', 'time',"), str(tmp_path / 't1'))
    old = "bad = [r['file'] for r in rows if r['state'] not in ('equal', 'time-only')]"
    assert SRC.count(old) == 1, 'chain_tree_diff.py changed its --expect-equal rule: rewrite this buggy twin'
    with pytest.raises(AssertionError): prop_design_change(SRC.replace(old, "bad = [r['file'] for r in rows if r['state'] not in ('equal', 'time-only', 'differs')]"), str(tmp_path / 't2'))
    old = "            if ja == jb: rows.append(dict(file=f, state='time-only')); continue"
    assert SRC.count(old) == 1, 'chain_tree_diff.py changed its time-only rule: rewrite this buggy twin'
    with pytest.raises(AssertionError): prop_time_only(SRC.replace(old, "            pass"), str(tmp_path / 't3'))
