"""The recount after a rerun of the official verdict chain (scripts/8_audit/h63_recount_after_chain.py).

Standing rule behind these properties (2026-12-26): after every rerun of the chain the cells that count designs (DIV-03, DIV-07, DIV-04,
OBS-10) and the class counts quoted in the documents follow the new tables, and they are written by a program WITH the rerun. A count under
its threshold makes the cell fail. A program never makes a cell pass: above a threshold a session decides between pass and partial.

What went wrong: DIV-03 said "not met" for three days after two reruns had met it; DIV-04 stayed "met" through two reruns after it was not
(both found 2026-12-26); the commit of rebuilt tables would have been refused because three documents quoted the class counts of the tables
before (quality rule R5; found in a walk in a clone the same day).

Properties (the program runs in a small tree of its own: tables, registry, documents, and stand-ins for the scorecard program and for
ops/div04_bias.py; the official files are not touched)
  1. Under the threshold the DIV-03 cells become fail whatever they were; the last count in their text is the count of the tables; the
     documents quote the class counts of the tables afterwards (the rule of R5, restated).
  2. At or above the threshold a fail cell stays fail, the program ends with exit 4, and the text says that the state was not changed.
  3. Without --apply no file changes.
  4. --undo puts every file back, byte for byte.
  5. A failure inside (the count program of DIV-04 ends non-zero; the scorecard program ends non-zero after the registry and the records
     were written) ends with exit 3 and every file as before.
  6. DIV-04 is fail when the count file names a class over the limit; with no class over the limit a fail cell is left for a session.
Buggy twins: the program that never sets fail; the program that sets pass when the count meets the threshold; the program that does not put
the files back after a failure.

Not covered: the counting rules themselves against the official tables (tests/property/test_x21_computable_rate_cells.py restates them on
the official files); the real scorecard program and the real ops/div04_bias.py; the texts the program does not write (R21, goal texts)."""
import json, os, re, subprocess, sys, time
import pytest
from _harness import P

PROG = os.path.join(P, 'scripts', '8_audit', 'h63_recount_after_chain.py')
SRC = open(PROG, encoding='utf-8').read() if os.path.exists(PROG) else ''
pytestmark = pytest.mark.skipif(not SRC, reason='scripts/8_audit/h63_recount_after_chain.py is not in the platform repository')
OLD_COUNTS = 'friction-check-exceeded 5, interface-shear 52 (flag), radial-mix 28, friction-computability 0'
H33 = """import json, os, sys
P = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
reg = json.load(open(os.path.join(P, 'human_study/platform_capabilities.json')))
open(os.path.join(P, 'human_study/CAPABILITY_SCORECARD.md'), 'w').write('\\n'.join(f"| {c['id']} | " + ' | '.join(f"{s['state']}：{s['value']}" for s in c['status'].values()) + ' |' for c in reg['checks']) + '\\n')
"""
DIV04 = """import json, os, sys, time
E = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S = os.path.join(E, 'results/method/split')
cfg = json.load(open(os.path.join(E, 'ops/div04_standin.json')))
if cfg.get('exit'): sys.exit(cfg['exit'])
op = sorted(json.load(open(os.path.join(S, 'verdict_lists_merged.json')))['open'])
cls = lambda: {'A': dict(open=len(op), n=20, rate=len(op) / 20, over=bool(cfg['over']))}
json.dump(dict(n=20, open=op, overall=len(op) / 20, limit=2 * len(op) / 20, family=cls(), gradient=cls(), fabrication=cls(), E_soft_tercile=cls(), any_over=cfg['over']),
          open(os.path.join(S, 'div04_noncomputable_bias_' + time.strftime('%Y%m%d') + '.json'), 'w'))
"""


def world(tmp, n_open, state03='pass', state04='fail', over=('E_soft_tercile=low',), div04_exit=0, h33_fails=False, src=None):
    """a platform root and an evolution root side by side, 20 designs of which n_open are open"""
    plat, evo = os.path.join(tmp, 'plat'), os.path.join(tmp, 'biocage-evo')
    def put(path, text):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f: f.write(text if isinstance(text, str) else json.dumps(text, indent=1, ensure_ascii=False))
    put(os.path.join(plat, 'scripts/8_audit/h63_recount_after_chain.py'), src or SRC); put(os.path.join(plat, 'scripts/8_audit/h33_capability_audit.py'), 'import sys; sys.exit(1)\n' if h33_fails else H33)
    put(os.path.join(evo, 'ops/div04_bias.py'), DIV04); put(os.path.join(evo, 'ops/div04_standin.json'), dict(over=list(over), exit=div04_exit))
    ids = ['p%03d' % i for i in range(20)]; op, fail = ids[:n_open], ids[n_open:19]
    comp = {p: {'class': '[多元]/friction-computability', 'verdict': 'open'} for p in op}
    comp.update({p: {'class': 'DESIGN/cyclic-displacement-limit', 'verdict': 'fail', 'cycles_8': {}} for p in fail}); comp['p019'] = {'class': 'PASS', 'verdict': 'pass', 'cycles_8_G': {}}
    split = os.path.join(evo, 'results/method/split')
    put(os.path.join(split, 'comp_by_design_merged.json'), comp); put(os.path.join(split, 'verdict_lists_merged.json'), dict(open=op, fail=fail, grey=[], both=['p019']))
    put(os.path.join(split, 'verdict_classes_merged.json'), dict(classes={'[多元]/friction-computability': op, 'DESIGN/radial-mix-excluded': fail[:3]}, friction_check_exceeded=fail[:2], shear_check_exceeded=fail[:4]))
    cell = lambda st, v: dict(state=st, date='2026-12-01T00:00', value=v)
    reg = dict(checks=[dict(id='DIV-03', status=dict(TIED=cell(state03, '有判定 9／9；' + OLD_COUNTS), FRIC=cell('partial' if state03 != 'fail' else 'fail', '有判定 9／9'))),
                       dict(id='DIV-07', status=dict(FRIC=cell('partial', '→ 1／9 = 11 %'))), dict(id='DIV-04', status=dict(TIED=cell(state04, 'old'))),
                       dict(id='OBS-10', status=dict(TIED=cell('pass', 'old'), FRIC=cell('partial', 'old'))), dict(id='PHY-01', status=dict(TIED=cell('pass', 'other cell')))])
    put(os.path.join(plat, 'human_study/platform_capabilities.json'), reg)
    put(os.path.join(plat, 'human_study/DECISIONS.md'), '## old entry\n- Counts for the register: ' + OLD_COUNTS + '\n')
    put(os.path.join(evo, 'docs/DECISIONS.md'), '## old\n- ' + OLD_COUNTS + '\n'); put(os.path.join(plat, 'human_study/CAPABILITY_SCORECARD.md'), '| DIV-03 | ' + OLD_COUNTS + ' |\n')
    return plat, evo


def snap(plat, evo):
    out = {}
    for root in (os.path.join(plat, 'human_study'), os.path.join(evo, 'docs'), os.path.join(evo, 'results')):
        for d, _, fs in os.walk(root):
            for f in fs: out[os.path.join(d, f)] = open(os.path.join(d, f), 'rb').read()
    return out


def run(plat, *args):
    q = subprocess.run([sys.executable, os.path.join(plat, 'scripts/8_audit/h63_recount_after_chain.py'), *args], capture_output=True, text=True)
    return q.returncode, q.stdout + q.stderr


def cells(plat):
    return {(c['id'], g): s for c in json.load(open(os.path.join(plat, 'human_study/platform_capabilities.json')))['checks'] for g, s in c['status'].items()}


def last_counts(path):
    t = open(path, encoding='utf-8').read()
    return {k: int(re.findall(k + r'(?:-provisional|-excluded)?\s+(\d+)\b', t)[-1]) for k in ('friction-check-exceeded', 'interface-shear', 'radial-mix', 'friction-computability')}


def prop_under_the_threshold(src, tmp):
    plat, evo = world(tmp, n_open=3, state03='pass', src=src)                      # 17 / 20 = 85 %
    rc, out = run(plat, '--note', 'test rerun', '--apply', '--backup', os.path.join(tmp, 'bk'))
    assert rc == 0, f'exit {rc}: {out[-300:]}'
    c = cells(plat)
    for g in ('TIED', 'FRIC'):
        assert c[('DIV-03', g)]['state'] == 'fail', f"DIV-03 [{g}] is {c[('DIV-03', g)]['state']} at 17 / 20"
        assert re.findall(r'有判定(?:率)?\s*(\d+)\s*／\s*(\d+)', c[('DIV-03', g)]['value'])[-1] == ('17', '20') and c[('DIV-03', g)]['date'] > '2026-12-01T00:00'
    assert re.findall(r'→\s*(\d+)\s*／\s*(\d+)\s*=', c[('DIV-07', 'FRIC')]['value'])[-1] == ('17', '17'), 'DIV-07: designs with an 8-cycle record'
    assert c[('PHY-01', 'TIED')] == dict(state='pass', date='2026-12-01T00:00', value='other cell'), 'a cell the program does not count was changed'
    want = {'friction-check-exceeded': 2, 'interface-shear': 4, 'radial-mix': 3, 'friction-computability': 3}
    for doc in (os.path.join(plat, 'human_study/DECISIONS.md'), os.path.join(plat, 'human_study/CAPABILITY_SCORECARD.md'), os.path.join(evo, 'docs/DECISIONS.md')):
        assert last_counts(doc) == want, f'{os.path.basename(os.path.dirname(doc))}/{os.path.basename(doc)} quotes {last_counts(doc)} after the recount, the tables give {want}'


def prop_never_to_pass(src, tmp):
    plat, evo = world(tmp, n_open=1, state03='fail', state04='fail', over=(), src=src)          # 19 / 20 = 95 %, no class over the limit
    rc, out = run(plat, '--note', 'test rerun', '--apply', '--backup', os.path.join(tmp, 'bk'))
    c = cells(plat)
    assert c[('DIV-03', 'TIED')]['state'] == 'fail' and c[('DIV-03', 'FRIC')]['state'] == 'fail' and c[('DIV-04', 'TIED')]['state'] == 'fail', \
        f"a fail cell was changed by the program: {[(k, v['state']) for k, v in c.items()]}"
    assert rc == 4 and 'A SESSION MUST JUDGE' in out and 'DIV-03 [TIED]' in out and 'DIV-04 [TIED]' in out, f'exit {rc}: {out[-300:]}'
    assert '不由本程式改成合格' in c[('DIV-03', 'TIED')]['value'] and '不由本程式改成合格' in c[('DIV-04', 'TIED')]['value']


def prop_failure_puts_the_files_back(src, tmp):
    for name, kw in (('count', dict(div04_exit=1)), ('card', dict(h33_fails=True))):     # before any cell is written; after the registry and both records were written
        plat, evo = world(os.path.join(tmp, name), n_open=3, src=src, **kw); before = snap(plat, evo)
        rc, out = run(plat, '--note', 'test rerun', '--apply', '--backup', os.path.join(tmp, name, 'bk'))
        assert rc == 3, f'{name}: exit {rc}: {out[-300:]}'
        assert snap(plat, evo) == before, f'{name}: a file differs after a recount that could not be made'


def test_a_count_under_the_threshold_makes_the_cells_fail_and_the_documents_follow(tmp_path): prop_under_the_threshold(None, str(tmp_path))


def test_the_program_never_sets_a_cell_to_pass(tmp_path): prop_never_to_pass(None, str(tmp_path))


def test_a_failure_inside_leaves_every_file_as_before(tmp_path): prop_failure_puts_the_files_back(None, str(tmp_path))


def test_nothing_is_written_without_apply(tmp_path):
    plat, evo = world(str(tmp_path), n_open=3); before = snap(plat, evo)
    rc, out = run(plat, '--note', 'test rerun')
    assert rc == 0 and '"with_verdict": 17' in out and snap(plat, evo) == before
    rc, out = run(plat, '--note', 'test rerun', '--apply')
    assert rc == 2 and snap(plat, evo) == before, 'the program wrote without a backup folder'
    rc, out = run(plat)
    assert rc == 2 and snap(plat, evo) == before, 'the program wrote without a note'


def test_undo_puts_every_file_back(tmp_path):
    plat, evo = world(str(tmp_path), n_open=3); before = snap(plat, evo); bk = os.path.join(str(tmp_path), 'bk')
    rc, _ = run(plat, '--note', 'test rerun', '--apply', '--backup', bk)
    assert rc == 0 and snap(plat, evo) != before
    rc, _ = run(plat, '--undo', bk)
    assert rc == 0 and snap(plat, evo) == before, 'a file differs after --undo (a count file made new by the recount must be removed too)'


def test_div04_is_fail_when_a_class_is_over_the_limit(tmp_path):
    plat, evo = world(str(tmp_path), n_open=3, state04='pass', over=('gradient=both',))
    rc, out = run(plat, '--note', 'test rerun', '--apply', '--backup', os.path.join(str(tmp_path), 'bk'))
    st = cells(plat)[('DIV-04', 'TIED')]; name = 'div04_noncomputable_bias_' + time.strftime('%Y%m%d') + '.json'
    seg = [x for x in st['value'].split('｜') if name in x][-1]
    assert rc == 0 and st['state'] == 'fail' and 'gradient=both' in seg and re.search(r'open 3(?!\d)', seg) and re.search(r'(?<![\d.])0\.300(?!\d)', seg), f'exit {rc}; DIV-04 {st["state"]}: {seg[-200:]}'


def test_the_properties_catch_the_buggy_twins(tmp_path):
    old = "'fail' if rate < THRESHOLD else None, rate >= THRESHOLD), ('DIV-03', 'FRIC'): (s03, 'fail' if rate < THRESHOLD else None,"
    assert SRC.count(old) == 1, 'h63 changed its state rule: rewrite this buggy twin'
    with pytest.raises(AssertionError): prop_under_the_threshold(SRC.replace(old, "None, rate >= THRESHOLD), ('DIV-03', 'FRIC'): (s03, None,"), str(tmp_path / 't1'))
    old = "elif meets and st.get('state') == 'fail': judge.append("
    assert SRC.count(old) == 1, 'h63 changed its never-to-pass rule: rewrite this buggy twin'
    with pytest.raises(AssertionError): prop_never_to_pass(SRC.replace(old, "elif meets and st.get('state') == 'fail': st['state'] = 'pass'; judge.append("), str(tmp_path / 't2'))
    old = "        undo(backup); print(f'h63: NOT DONE, files put back: {ex}'); return 3"
    assert SRC.count(old) == 1, 'h63 changed its failure path: rewrite this buggy twin'
    with pytest.raises(AssertionError): prop_failure_puts_the_files_back(SRC.replace(old, "        print(f'h63: NOT DONE: {ex}'); return 3"), str(tmp_path / 't3'))


def test_both_denominators_are_written_when_round_2_designs_are_in_the_tables(tmp_path):
    """audit 2026-12-26c, item D-20261226-106: whether round-2 designs (p150 and later) count in the denominators is not decided (pending item 102).
    The cell text gives both readings; the state follows the criterion as written (all designs), so the open question cannot raise a state."""
    plat, evo = world(str(tmp_path), n_open=2)                                    # 18 / 20 = 90 % of all designs
    split = os.path.join(evo, 'results/method/split')
    for f in os.listdir(split):                                                   # the two open designs become round-2 designs
        t = open(os.path.join(split, f), encoding='utf-8').read().replace('p000', 'p150').replace('p001', 'p151'); open(os.path.join(split, f), 'w', encoding='utf-8').write(t)
    rc, out = run(plat, '--note', 'test rerun', '--apply', '--backup', os.path.join(str(tmp_path), 'bk'))
    assert rc == 0, f'exit {rc}: {out[-300:]}'
    c = cells(plat); v = c[('DIV-03', 'TIED')]['value']
    assert re.findall(r'有判定(?:率)?\s*(\d+)\s*／\s*(\d+)', v)[-1] == ('18', '20')
    assert '只算第一輪的 18 個設計）：18／18 = 100.0 %' in v and '待決第 102 題' in v
    assert c[('DIV-03', 'TIED')]['state'] == 'fail' and c[('DIV-03', 'FRIC')]['state'] == 'fail'      # 100 % under the other reading does not keep the cell at pass
    d = open(os.path.join(plat, 'human_study/DECISIONS.md'), encoding='utf-8').read()
    assert 'first-round designs only: 18 / 18 = 100.0 %' in d and 'pending item 102' in d
    plat2, evo2 = world(str(tmp_path / 'w2'), n_open=2)                           # no round-2 design: one reading, no second sentence
    run(plat2, '--note', 'test rerun', '--apply', '--backup', os.path.join(str(tmp_path), 'bk2'))
    assert '只算第一輪' not in cells(plat2)[('DIV-03', 'TIED')]['value']


def prop_undo_keeps_the_lines_of_others(src, tmp):
    """audit 2026-12-26c (finding D-20261226-114, restore): other sessions append to the decision records while a rerun is under way. An undo
    must take out the entry of the recount only."""
    plat, evo = world(tmp, n_open=3, src=src); dec = os.path.join(plat, 'human_study/DECISIONS.md'); reg = os.path.join(plat, 'human_study/platform_capabilities.json')
    before_reg = open(reg, 'rb').read(); bk = os.path.join(tmp, 'bk')
    rc, out = run(plat, '--note', 'test rerun', '--apply', '--backup', bk); assert rc == 0, out[-300:]
    with open(dec, 'a', encoding='utf-8') as f: f.write('\n## an entry of another session, appended after the recount\n- its line\n')
    rc, out = run(plat, '--undo', bk)
    t = open(dec, encoding='utf-8').read()
    assert 'an entry of another session' in t and '- its line' in t, 'the undo removed the lines another session appended'
    assert 'count cells and class counts after a rerun' not in t and t.startswith('## old entry'), 'the entry of the recount is still in the record'
    assert open(reg, 'rb').read() == before_reg and rc == 0, f'registry not put back or exit {rc}: {out[-200:]}'


def test_an_undo_takes_out_its_own_entry_only(tmp_path): prop_undo_keeps_the_lines_of_others(None, str(tmp_path))


def test_an_undo_leaves_and_names_a_file_changed_after_the_recount(tmp_path):
    plat, evo = world(str(tmp_path), n_open=3); reg = os.path.join(plat, 'human_study/platform_capabilities.json'); bk = os.path.join(str(tmp_path), 'bk')
    rc, out = run(plat, '--note', 'test rerun', '--apply', '--backup', bk); assert rc == 0, out[-300:]
    r = json.load(open(reg, encoding='utf-8')); r['checks'][-1]['status']['TIED']['value'] = 'changed by another session'; open(reg, 'w', encoding='utf-8').write(json.dumps(r, indent=1, ensure_ascii=False) + '\n')
    rc, out = run(plat, '--undo', bk)
    assert rc == 5 and 'NOT put back' in out and 'platform_capabilities.json' in out
    assert 'changed by another session' in open(reg, encoding='utf-8').read()
    assert 'count cells and class counts after a rerun' not in open(os.path.join(plat, 'human_study/DECISIONS.md'), encoding='utf-8').read()


def test_the_undo_property_catches_a_whole_file_copy_back(tmp_path):
    old = "            if f not in app: continue                                   # this program appended nothing to it: the difference is another party's lines\n"
    assert SRC.count(old) == 1, 'h63 changed its undo of the decision records: rewrite this buggy twin'
    a = SRC.index(old); b = SRC.index("        elif f in after and digest(f) != after[f]")
    twin = SRC[:a] + "            shutil.copy2(src, f)\n" + SRC[b:]
    with pytest.raises(AssertionError): prop_undo_keeps_the_lines_of_others(twin, str(tmp_path))
