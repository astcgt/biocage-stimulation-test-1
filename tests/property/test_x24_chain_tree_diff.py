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
  5. A file that differs only in the absolute path of the folder that holds its tree (a read-out names its program file and its run folder, a stored
     error text names the file of its traceback) gives "tree-path-only" and meets the check; a changed value beside the path does not.
  6. --expect-forecast (the check of a live run against its forecast): met when nothing differs but time fields and tree paths; not met when a table
     differs, when a file of the forecast is absent, or when the live tree holds a file the forecast does not, unless that file was named beforehand
     (--allow-only-in-b). A new file that git does not track yet in the live tree is seen.
Buggy twins: the program with the time fields extended by a value field ('class'); the program whose --expect-equal accepts "differs"; the program
that does not take the tree path out; the program whose --expect-forecast accepts any new file, or does not ask for the forecast's files.

What went wrong (2026-12-26, second case): the forecast and the other line's mirror tree were called "equal but p131" from the class list while 84 rows
of the friction table named another tied source; 258 files that differed only in the path of their tree hid them among "differs".

Not covered: files outside results/method; *.log files (left out on purpose); the meaning of a reported difference.
"""
import json, os, re, subprocess, sys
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
    old = "STAMP_KEYS = {'time',"
    assert SRC.count(old) == 1, 'chain_tree_diff.py changed its time fields: rewrite this buggy twin'
    with pytest.raises(AssertionError): prop_design_change(SRC.replace(old, "STAMP_KEYS = {'class', 'verdict', 'time',"), str(tmp_path / 't1'))
    old = "bad = [r['file'] for r in rows if r['state'] not in ('equal', 'time-only', 'tree-path-only', 'commit-only')]"
    assert SRC.count(old) == 1, 'chain_tree_diff.py changed its --expect-equal rule: rewrite this buggy twin'
    with pytest.raises(AssertionError): prop_design_change(SRC.replace(old, "bad = [r['file'] for r in rows if r['state'] not in ('equal', 'time-only', 'tree-path-only', 'differs')]"), str(tmp_path / 't2'))
    old = "            if ja == jb: rows.append(dict(file=f, state='time-only')); continue"
    assert SRC.count(old) == 1, 'chain_tree_diff.py changed its time-only rule: rewrite this buggy twin'
    with pytest.raises(AssertionError): prop_time_only(SRC.replace(old, "            pass"), str(tmp_path / 't3'))


# ---- 5: the path of the tree --------------------------------------------------------------------------------------------------------------------
def with_paths(root, name, v=1.0):
    """a tree in its own folder <root>/<name>/evo whose read-out and error text name that folder (as the read programs do)"""
    w = os.path.join(root, name)
    return tree(w, 'evo', extra={'results/method/obs01/TIED__p001__flexion.e04.json': dict(case=f'{w}/platform/human_study/al_v2/s/p001/w_flexion', provenance=f'{w}/evo/methods/e04.py', v=v),
                                 'results/method/split/s__p001__flexion.e05.err': f'Traceback\n  File "{w}/evo/methods/e05.py", line 74\nValueError\n'})


def prop_tree_path(src, tmp):
    a = with_paths(tmp, 'one'); b = with_paths(tmp, 'two')
    rc, res, out = run(a, b, '--expect-equal', src=src, tmp=tmp)
    assert rc == 0 and res['states']['tree-path-only'] == 2 and res['states']['differs'] == 0, f'the path of the tree alone: rc {rc}, {res["states"]}'
    c = with_paths(tmp, 'three', v=1.5)
    rc, res, out = run(a, c, '--expect-equal', src=src, tmp=tmp)
    assert rc == 1 and res['states']['differs'] == 1 and res['states']['tree-path-only'] == 1, f'a changed value beside the path: rc {rc}, {res["states"]}'


def test_the_path_of_the_tree_alone_is_not_a_difference(tmp_path): prop_tree_path(None, str(tmp_path))


def test_a_kept_forecast_with_the_token_compares_like_its_tree(tmp_path):
    a = with_paths(str(tmp_path), 'one'); b = with_paths(str(tmp_path), 'two')
    for d, _, fs in os.walk(a):                                    # the kept copy: the folder of the tree replaced by the token in every file
        for f in fs:
            q = os.path.join(d, f); t = open(q).read(); open(q, 'w').write(t.replace(os.path.join(str(tmp_path), 'one'), '<work>'))
    kept = os.path.join(str(tmp_path), 'elsewhere', 'evo'); os.makedirs(os.path.dirname(kept)); os.rename(a, kept)
    rc, res, _ = run(kept, b, '--expect-equal')
    assert rc == 0 and res['states']['tree-path-only'] == 2 and res['states']['differs'] == 0, f'kept forecast against a tree: rc {rc}, {res["states"]}'


# ---- 6: the check of a live run against its forecast ------------------------------------------------------------------------------------------
def prop_expect_forecast(src, tmp):
    fc = with_paths(tmp, 'forecast'); live = with_paths(tmp, 'live')
    for d, _, fs in os.walk(live):                                 # a later run: other time stamps
        for f in fs:
            q = os.path.join(d, f); t = open(q).read(); open(q, 'w').write(t.replace('2026-12-26T08:25', '2026-12-27T10:00'))
    rc, res, out = run(fc, live, '--expect-forecast', src=src, tmp=tmp)
    assert rc == 0 and 'EXPECT-FORECAST MET' in out, f'the live tree is the forecast but for time and path: rc {rc}: {out[-300:]}'
    new = os.path.join(live, 'results/method/e10/cyc24/build.json'); os.makedirs(os.path.dirname(new)); open(new, 'w').write('{}')
    rc, _, out = run(fc, live, '--expect-forecast', src=src, tmp=tmp)
    assert rc == 1 and 'not named beforehand' in out, f'a file the forecast does not hold was accepted: rc {rc}: {out[-300:]}'
    rc, _, out = run(fc, live, '--expect-forecast', '--allow-only-in-b', 'results/method/e10/cyc24/*', src=src, tmp=tmp)
    assert rc == 0, f'a file named beforehand was not accepted: rc {rc}: {out[-300:]}'
    os.remove(os.path.join(live, 'results/method/mu_req_field.csv'))
    rc, _, out = run(fc, live, '--expect-forecast', '--allow-only-in-b', 'results/method/e10/cyc24/*', src=src, tmp=tmp)
    assert rc == 1 and 'forecast are absent' in out, f'an absent file of the forecast was accepted: rc {rc}: {out[-300:]}'


def test_a_live_run_is_checked_against_its_forecast(tmp_path): prop_expect_forecast(None, str(tmp_path))


def test_a_changed_table_or_class_fails_the_forecast_check(tmp_path):
    a = tree(str(tmp_path), 'a')
    b = tree(str(tmp_path), 'b', comp={'p001': dict(verdict='pass', **{'class': 'PASS'}), 'p150': dict(verdict='open', **{'class': '[觀測]/y'})})
    rc, _, out = run(a, b, '--expect-forecast')
    assert rc == 1 and 'files differ' in out and 'class lists differ' in out, f'rc {rc}: {out[-300:]}'


def test_a_new_file_that_git_does_not_track_yet_is_seen(tmp_path):
    fc = tree(str(tmp_path), 'fc'); live = tree(str(tmp_path), 'live')
    g = lambda *c: subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t.invalid', *c], cwd=live, capture_output=True, text=True, check=True)
    g('init', '-q'); g('add', '-A'); g('commit', '-q', '--no-verify', '-m', 'tables')
    rc, _, out = run(fc, live, '--expect-forecast')
    assert rc == 0, f'a committed tree equal to the forecast: rc {rc}: {out[-300:]}'
    open(os.path.join(live, 'results/method/split/new__p150__flexion.e04.json'), 'w').write('{}')            # the run wrote it; not committed yet
    rc, _, out = run(fc, live, '--expect-forecast')
    assert rc == 1 and 'not named beforehand' in out, f'an untracked new file of the live tree was not seen: rc {rc}: {out[-300:]}'


def test_the_forecast_properties_catch_their_buggy_twins(tmp_path):
    old = "        ba, bb = no_root(ba, rs), no_root(bb, rs)"
    assert SRC.count(old) == 1, 'chain_tree_diff.py changed its tree-path rule: rewrite this buggy twin'
    with pytest.raises(AssertionError): prop_tree_path(SRC.replace(old, "        pass"), str(tmp_path / 't1'))
    old = "    if ob: bad.append("
    assert SRC.count(old) == 1, 'chain_tree_diff.py changed its --expect-forecast rule: rewrite this buggy twin'
    with pytest.raises(AssertionError): prop_expect_forecast(SRC.replace(old, "    if False: bad.append("), str(tmp_path / 't2'))
    old = "    if oa: bad.append("
    assert SRC.count(old) == 1, 'chain_tree_diff.py changed its --expect-forecast rule: rewrite this buggy twin'
    with pytest.raises(AssertionError): prop_expect_forecast(SRC.replace(old, "    if False: bad.append("), str(tmp_path / 't3'))


def prop_simulation_time_is_a_value(src, tmp):
    """audit 2026-12-26c, finding D-20261226-114: the program took out every field named `time`; the shear read-outs store the SIMULATION time of the
    state they read under that name (a number). A read-out taken at another state must show as a difference; a clock time (text) must not."""
    rd = lambda t, stamp: {'results/method/shear/p001.json': dict(time=stamp, wall_s=3.0 if t == 5.0 else 9.0, windows=[dict(design='p001', window='flexion', time=t, shear_req_MPa=2.5)])}
    a = tree(tmp, 'a', extra=rd(5.0, '2026-12-26T08:00')); b = tree(tmp, 'b', extra=rd(5.0, '2026-12-27T10:00'), time='2026-12-27T10:00')
    rc, res, _ = run(a, b, '--expect-equal', src=src, tmp=tmp)
    assert rc == 0 and res['states']['differs'] == 0, f'clock time and duration alone: rc {rc}, {res["states"]}'
    c = tree(tmp, 'c', extra=rd(5.05, '2026-12-26T08:00'))
    rc, res, out = run(a, c, '--expect-equal', src=src, tmp=tmp)
    by = {r['file']: r for r in res['rows']}
    assert rc == 1 and by['results/method/shear/p001.json']['state'] == 'differs', f'a read-out at another simulation time was not seen: rc {rc}, {by["results/method/shear/p001.json"]}'
    rc, res, out = run(a, c, '--expect-forecast', src=src, tmp=tmp)
    assert rc == 1, 'the forecast check was met although a read-out was taken at another simulation time'


def test_a_numeric_time_is_compared_and_a_clock_time_is_not(tmp_path): prop_simulation_time_is_a_value(None, str(tmp_path))


def test_the_simulation_time_property_catches_the_program_before_the_fix(tmp_path):
    from _harness import git_source
    before = git_source(E, '08fe3dd', 'ops/chain_tree_diff.py')
    if before is None: pytest.skip('the commit before the fix is not in this clone')
    assert "TIME_KEYS = {'time'," in before
    with pytest.raises(AssertionError): prop_simulation_time_is_a_value(before, str(tmp_path))


def prop_commit_of_the_tree(src, tmp):
    """first official rerun, 2026-12-26 15:04 (stopped at its gate 4, everything put back): the forecast came from a copied tree that was no git
    tree, so every new read-out had provenance/git = '' there and the commit hash in the live tree; 1420 files differed in that field alone.
    The commit a read-out names is not a table value when the same record names its program by content. Anything else in the record still counts."""
    rd = lambda git, sha='aa11', mu=0.21, dirty=False: {'results/method/fric/set__p150__flexion.e04.json':
            dict(design='p150', window='flexion', mu_req=mu, provenance=dict(git=git, script_dirty=dirty, script_sha256=sha, case_feb='c0'))}
    fc = tree(tmp, 'fc', extra=rd('')); live = tree(tmp, 'live', extra=rd('94f82a4d2489'))
    rc, res, out = run(fc, live, '--expect-forecast', src=src, tmp=tmp)
    assert rc == 0 and res['states']['commit-only'] == 1 and res['states']['differs'] == 0, f'the commit of the tree alone: rc {rc}, {res["states"]}: {out[-200:]}'
    for name, other in (('another program', rd('94f82a4d2489', sha='bb22')), ('a changed value', rd('94f82a4d2489', mu=0.22)), ('a changed program file', rd('94f82a4d2489', dirty=True)),
                        ('no content hash of the program', {k: dict(v, provenance=dict(git='94f82a4d2489')) for k, v in rd('').items()})):
        a = tree(tmp, 'fc_' + name.replace(' ', '_'), extra=rd('') if name != 'no content hash of the program' else {k: dict(v, provenance=dict(git='')) for k, v in rd('').items()})
        b = tree(tmp, 'live_' + name.replace(' ', '_'), extra=other)
        rc, res, out = run(a, b, '--expect-forecast', src=src, tmp=tmp)
        assert rc == 1 and res['states']['differs'] == 1 and res['states'].get('commit-only', 0) == 0, f'{name}: accepted as the forecast: rc {rc}, {res["states"]}'


def test_the_commit_a_read_out_names_is_not_a_table_value(tmp_path): prop_commit_of_the_tree(None, str(tmp_path))


def prop_named_difference(src, tmp):
    """a tracked file of another study (its registration) can be newer than the forecast: accepted only when it is named beforehand"""
    doc = 'results/method/e10/CYC24_PREREGISTRATION.md'
    fc = tree(tmp, 'fc', extra={doc: 'registration\n'}); live = tree(tmp, 'live', extra={doc: 'registration\namendment 2\n'})
    rc, _, out = run(fc, live, '--expect-forecast', src=src, tmp=tmp)
    assert rc == 1 and '1 files differ' in out, f'a file that differs and is not named was accepted: rc {rc}: {out[-200:]}'
    rc, _, out = run(fc, live, '--expect-forecast', '--allow-differs', doc, src=src, tmp=tmp)
    assert rc == 0 and 'named beforehand (--allow-differs)' in out, f'a named file was not accepted: rc {rc}: {out[-200:]}'
    live2 = tree(tmp, 'live2', extra={doc: 'registration\namendment 2\n'}, csv='design,mu\np001,0.2\np150,0.9\n')           # the name covers that file only
    rc, _, out = run(fc, live2, '--expect-forecast', '--allow-differs', doc, src=src, tmp=tmp)
    assert rc == 1 and '1 files differ' in out, f'a changed table was accepted under the name of another file: rc {rc}: {out[-200:]}'


def test_a_difference_is_accepted_only_for_a_file_named_beforehand(tmp_path): prop_named_difference(None, str(tmp_path))


def test_the_rules_of_the_first_rerun_catch_their_buggy_twins(tmp_path):
    from _harness import git_source
    before = git_source(E, '94f82a4', 'ops/chain_tree_diff.py')              # the program of the first official rerun: it stopped on the commit field
    if before is None: pytest.skip('the commit of the first rerun is not in this clone')
    with pytest.raises((AssertionError, KeyError)): prop_commit_of_the_tree(before, str(tmp_path / 't1'))
    old = "    if isinstance(p, dict) and 'git' in p and isinstance(p.get('script_sha256'), str) and p['script_sha256']:"
    assert SRC.count(old) == 1, 'chain_tree_diff.py changed its commit rule: rewrite this buggy twin'
    with pytest.raises(AssertionError): prop_commit_of_the_tree(SRC.replace(old, "    if isinstance(p, dict) and 'git' in p:"), str(tmp_path / 't2'))      # takes the field out without a content hash
    old = "    d = [r['file'] for r in rows if r['state'] == 'differs' and not any(fnmatch.fnmatchcase(r['file'], g) for g in allow_differs)]"
    assert SRC.count(old) == 1, 'chain_tree_diff.py changed its --allow-differs rule: rewrite this buggy twin'
    with pytest.raises(AssertionError): prop_named_difference(SRC.replace(old, "    d = [r['file'] for r in rows if r['state'] == 'differs' and not allow_differs]"), str(tmp_path / 't3'))


def test_the_official_rerun_program_text_after_the_audit_finding():
    """audit 2026-12-26c, finding D-20261226-114 (text properties of ops/chain98_live.sh; its behaviour is walked in a clone, logs
    human_study/al_v2/gap_1208/chain98_live_walk*_1226.log): a stop from outside is caught or found at the next call, files of another study are
    neither moved nor committed, and the alert does not say "restored" without a check. Re-read of 14:12 (the one point left): the window
    read-outs of ARVAR under results/method/muramp are files of another study too, and "are the tables committed" is asked of git, so that a
    stop inside the commit (walk 4) or a tree that is not clean after it never undoes the recount of committed tables."""
    t = open(os.path.join(E, 'ops', 'chain98_live.sh'), encoding='utf-8').read()
    assert 'flock -n 8' in t and "trap 'on_stop TERM' TERM; trap 'on_stop INT' INT; trap 'on_stop HUP' HUP" in t           # one run at a time; catchable stops
    assert t.index('stamp > "$M/run.started"') < t.index('child bash ops/verdict_chain_full.sh') and 'if [ -f "$M/run.started" ]; then' in t   # a stop that cannot be caught is found at the next call
    assert 'git add -- results/method' not in t and t.count('--pathspec-from-file="$M/commit_files.txt"') >= 2            # the commit names its files
    assert "'results/method/fric/arvar*'" in t and "'results/method/e10/cyc24/*'" in t and 'results/method/e10/cyc24.json' in t
    assert "'results/method/muramp/pilot_arvarr__*'" in t                                                                   # ops/arvar_read.py writes its window read-outs there
    ar = open(os.path.join(E, 'ops', 'arvar_read.py'), encoding='utf-8').read()
    assert re.search(r"^ISET, WSET, .* = 'pilot_arvar', 'pilot_arvarr',", ar, re.M) and "f'{WSET}__{p}__{w}.json'" in ar, \
        'ops/arvar_read.py names its window read-outs another way: the FOREIGN list of chain98_live.sh must follow'
    r = t[t.index('restore() {'):t.index('on_stop() {')]
    assert r.index('if foreign "$f"; then') < r.index('mv "$f" "$M/unexpected_new/$f"') and 'RESTORE NOT COMPLETE' in r and 'return 1' in r
    assert 'tables restored"' not in t and t.count('$RESTORED') >= 6                                                        # every alert after a restore quotes what the restore found
    assert 'git checkout -q -- "$f"' not in t and not any('checkout' in l and 'DECISIONS' in l for l in r.splitlines())     # the decision record is undone by the recount program, never by a checkout
    assert 'tables_committed() {' in t and 'git rev-parse HEAD > "$M/head_before_commit.txt"' in t and 'rm -f "$M/head_before_commit.txt"' in t
    s_ = t[t.index('on_stop() {'):t.index('child() {')]; n_ = t[t.index('if [ -f "$M/run.started" ]; then'):t.index('say "RUN START')]; g6 = t[t.index('git rev-parse HEAD > "$M/head_before_commit.txt"'):t.index('say "gate 6 met')]
    for part in (s_, n_): assert part.index('|| tables_committed; then after_commit_alert') < part.index('restore;')            # git is asked before anything is put back
    assert g6.count('restore') == 1 and 'if ! tables_committed; then restore;' in g6                                           # after the commit exists, gate 6 puts nothing back
    # first official rerun (15:04): a tracked file of another study may differ from the forecast; the run must not have changed it; a restore and the commit leave it alone
    g4 = t[t.index('stage "gate 4 (comparison with the forecast)"'):t.index('say "gate 4 met"')]
    assert g4.index('d=$(foreign_changed') < g4.index('python3 ops/chain_tree_diff.py') and 'a+=(--allow-only-in-b "$g" --allow-differs "$g")' in g4
    assert 'while IFS= read -r f; do foreign "$f" || echo "$f"; done > "$M/restore_tracked.txt"' in r and 'foreign "${l:3}" && continue; echo "${l:3}"; done' in t[t.index('run_files() {'):t.index('restore() {')]
