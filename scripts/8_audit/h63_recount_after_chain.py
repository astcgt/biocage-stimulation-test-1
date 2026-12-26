#!/usr/bin/env python3
"""After a rerun of the official verdict chain: recount the cells and the document counts that quote the verdict tables.

Why (2026-12-26): three misses of one kind. A rerun changed the tables and the cells that count designs were not recounted (DIV-03 said
"not met" for three days after it was met; DIV-04 stayed "met" through two reruns after it was not). And the commit of rebuilt tables is
refused by the commit hook while the documents quote the class counts of the tables before (quality rule R5), so the recount has to be
made WITH the rerun, before its commit, by a program.

What it does (from the tables under ../biocage-evo/results/method as they stand):
  1. class counts of rule R5 (friction-check-exceeded, interface-shear, radial-mix, friction-computability), by the rule of
     scripts/8_audit/h37_qa_check.py r5_counts;
  2. DIV-03 (designs with a verdict / all designs), DIV-07 (designs with a repeated-motion verdict / designs with an 8-cycle record), by the
     rules restated in tests/property/test_x21_computable_rate_cells.py;
  3. DIV-04: runs ../biocage-evo/ops/div04_bias.py and reads its dated count file;
  4. OBS-10: designs without a class;
  5. appends one dated segment with the new numbers to the text of each of these cells in human_study/platform_capabilities.json and sets
     the date of the cell;
  6. appends one dated entry with the counts to human_study/DECISIONS.md and to ../biocage-evo/docs/DECISIONS.md;
  7. writes the scorecard (scripts/8_audit/h33_capability_audit.py) and checks rule R5 on the documents again.
State rule: a recount may turn a cell to FAIL by itself (the registered criterion is not met by the count). It never turns a cell to pass:
when a cell is fail and its count now meets the criterion, the state is left, the segment says so, and the program ends with exit 4
("a session must judge": open findings and restrictions decide between pass and partial).
Without --apply nothing is written (the counts are printed). --backup <folder> keeps a copy of every file before it is changed;
--undo <folder> puts back what the program wrote (for a caller whose commit was refused): the entry it appended to each decision record is
taken out and lines another session appended since stay; a file it rewrote is put back from its copy unless it was changed afterwards
(then it is left and named, exit 5).

usage: python3 scripts/8_audit/h63_recount_after_chain.py --note "<what rerun, why>" [--apply --backup <folder>] | --undo <folder>
exit: 0 done; 2 usage; 3 a count could not be made or a check after writing is not met (with --apply the files are put back); 4 see above.
Not covered: usage limit R21, the friction-demand document, goal texts and other texts that quote a count; the cells marked stale because a
component program changed (each needs its own check); whether pass or partial is right above a threshold."""
import hashlib, glob, json, os, re, shutil, subprocess, sys, time

P = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EV = os.path.normpath(os.path.join(P, '..', 'biocage-evo'))
SPLIT = os.path.join(EV, 'results/method/split')
REG = os.path.join(P, 'human_study/platform_capabilities.json')
DEC = os.path.join(P, 'human_study/DECISIONS.md')
EDEC = os.path.join(EV, 'docs/DECISIONS.md')
CARD = os.path.join(P, 'human_study/CAPABILITY_SCORECARD.md')
FILES = (REG, DEC, EDEC, CARD)
THRESHOLD = 0.95
FIRST_ROUND = 150            # p000 .. p149 are the designs of the first round; later numbers are round-2 designs
CYCLIC = ('PASS', 'DESIGN/cyclic-ratcheting', 'DESIGN/cyclic-displacement-limit', 'DESIGN/cyclic-displacement-limit-lowerbound')
R5_CLASSES = {'friction-check-exceeded': '__friction_check_exceeded__', 'interface-shear': '__shear_check_exceeded__',
              'radial-mix': 'DESIGN/radial-mix-excluded', 'friction-computability': '[多元]/friction-computability'}
R5_DOCS = (DEC, CARD, EDEC, os.path.join(EV, 'docs/PLAN.md'))
PID = re.compile(r'^p\d{3}$')


def load(name):
    with open(os.path.join(SPLIT, name), encoding='utf-8') as f: return json.load(f)


def r5_truth(cj, comp):
    c = dict(cj['classes']); c['__friction_check_exceeded__'] = cj.get('friction_check_exceeded', []); c['__shear_check_exceeded__'] = cj.get('shear_check_exceeded', [])
    tied = {p for p, d in comp.items() if isinstance(d, dict) and (d.get('gates') or {}).get('tied_screening', {}).get('verdict') == 'pass'}
    return {k: (len(c.get(v, [])), len(set(c.get(v, [])) & tied)) for k, v in R5_CLASSES.items()}


def r5_stale(truth):
    stale = []
    for path in R5_DOCS:
        if not os.path.exists(path): continue
        txt = open(path, errors='ignore').read()
        for k, (n_all, n_tied) in truth.items():
            hits = re.findall(k + r'(?:-provisional|-excluded)?\s+(\d+)\b', txt)
            if hits and int(hits[-1]) not in (n_all, n_tied): stale.append(f'{os.path.relpath(path, P)}: last "{k} {hits[-1]}" vs {n_all}')
    return stale


def counts():
    """every number of the recount, from the tables alone"""
    lists, comp, cj = load('verdict_lists_merged.json'), load('comp_by_design_merged.json'), load('verdict_classes_merged.json')
    des = {p: v for p, v in comp.items() if PID.match(p) and isinstance(v, dict)}
    total = len(des); n = {k: len(lists.get(k, [])) for k in ('fail', 'grey', 'both', 'open')}
    assert n['fail'] + n['grey'] + n['both'] + n['open'] == total, f'the verdict lists hold {sum(n.values())} designs, the merged table {total}'
    by_class = {}
    for p in lists.get('open', []): by_class.setdefault(des[p].get('class'), []).append(p)
    queued = {p: v for p, v in des.items() if 'cycles_8' in v or 'cycles_8_G' in v}
    judged = sorted(p for p, v in queued.items() if v.get('class') in CYCLIC)
    cyc = {c: sum(1 for p in judged if des[p].get('class') == c) for c in CYCLIC}
    no_class = sorted(p for p, v in des.items() if not v.get('class'))
    r1 = lambda p: int(p[1:]) < FIRST_ROUND                      # the second reading of the two rates: the designs of the first round only (pending item 102)
    first = dict(total=sum(1 for p in des if r1(p)), with_verdict=sum(1 for k in ('fail', 'grey', 'both') for p in lists.get(k, []) if r1(p)),
                 queued=sum(1 for p in queued if r1(p)), judged=sum(1 for p in judged if r1(p)))
    return dict(total=total, lists=n, with_verdict=n['fail'] + n['grey'] + n['both'], open_by_class={k: sorted(v) for k, v in sorted(by_class.items(), key=lambda x: str(x[0]))},
                queued=len(queued), judged=len(judged), cyclic=cyc, not_judged={p: queued[p].get('class') for p in sorted(set(queued) - set(judged))},
                no_class=no_class, r5=r5_truth(cj, comp), open=sorted(lists.get('open', [])), first=first)


def div04():
    q = subprocess.run([sys.executable, os.path.join(EV, 'ops/div04_bias.py')], capture_output=True, text=True, cwd=EV)
    if q.returncode: raise RuntimeError('ops/div04_bias.py ended with exit %d: %s' % (q.returncode, (q.stderr or q.stdout)[-300:]))
    f = sorted(glob.glob(os.path.join(SPLIT, 'div04_noncomputable_bias_????????.json')))[-1]
    return f, json.load(open(f))


def pct(a, b): return f'{100.0 * a / b:.1f} %'


def segments(c, d4file, d4, note, now):
    """the dated text segment of each cell and the state the count asks for (None = leave)"""
    n = c['lists']; rate = c['with_verdict'] / c['total']; r5 = c['r5']; fr = c['first']
    head = f'{now}（{note}；由 scripts/8_audit/h63_recount_after_chain.py 從正式表重數）：'
    opens = '、'.join(f'{k} {len(v)}' for k, v in c['open_by_class'].items())
    s03 = (head + f"{c['total']} 個設計，有判定 {c['with_verdict']}／{c['total']} = {pct(c['with_verdict'], c['total'])}"
           f"（不合格 {n['fail']}、灰區 {n['grey']}、通過 {n['both']}），還沒有判定 {n['open']}（{opens}）。"
           + ('低於 95 % → 不合格。' if rate < THRESHOLD else '達到 95 %；狀態不由本程式改成合格，要由工作階段依未結問題與使用限制判定。')
           + (f"另一種讀法（只算第一輪的 {fr['total']} 個設計）：{fr['with_verdict']}／{fr['total']} = {pct(fr['with_verdict'], fr['total'])}。第二輪設計算不算進分母還沒有決定"
              "（待決第 102 題，實作時自選）；本格的狀態照判準文字「全部設計」這個讀法定。" if fr['total'] and fr['total'] != c['total'] else '')
           + f"類別計數：friction-check-exceeded {r5['friction-check-exceeded'][0]}、interface-shear {r5['interface-shear'][0]}（旗標）、"
             f"radial-mix-excluded {r5['radial-mix'][0]}、friction-computability {r5['friction-computability'][0]}。灰區算有判定、門檻 95 % 都是沿用的讀法（待決第 100 題）。")
    r7 = c['judged'] / c['queued'] if c['queued'] else 0.0
    s07 = (head + f"有 8 圈紀錄的設計 {c['queued']} 個；有反覆動作判定 {c['judged']} 個（通過 {c['cyclic']['PASS']}、持續累積 {c['cyclic']['DESIGN/cyclic-ratcheting']}、"
           f"超過位移限值 {c['cyclic']['DESIGN/cyclic-displacement-limit']}、下界不通過 {c['cyclic']['DESIGN/cyclic-displacement-limit-lowerbound']}）"
           f"→ {c['judged']}／{c['queued']} = {pct(c['judged'], c['queued'])}，" + ('低於 95 % → 不合格。' if r7 < THRESHOLD else '達到 95 %；狀態不由本程式改成合格。')
           + '沒有反覆動作判定的：' + ('、'.join(f'{p}（{k}）' for p, k in c['not_judged'].items()) or '無') + '。分母只算有 8 圈紀錄的設計（待決第 100 題）。'
           + (f"只算第一輪設計：{fr['judged']}／{fr['queued']} = {pct(fr['judged'], fr['queued'])}（第二輪設計算不算還沒有決定，待決第 102 題；狀態照全部設計定）。" if fr['queued'] and fr['queued'] != c['queued'] else ''))
    over = d4['any_over']; lo = d4.get('left_out', []); loo = d4.get('left_out_open', [])
    per = '；'.join(f"{k} " + '、'.join(f"{v} {x['open']}／{x['n']}（{x['rate']:.3f}）" for v, x in d4[k].items()) for k in ('family', 'gradient', 'fabrication', 'E_soft_tercile'))
    s04 = (head + f"ops/div04_bias.py → ../biocage-evo/results/method/split/{os.path.basename(d4file)}：{d4['n']} 設計，open {len(d4['open'])}，整體 {d4['overall']:.3f}，上限 {d4['limit']:.3f}；{per}"
           f" → 超過上限的類別：{'、'.join(over) if over else '沒有'}。"
           + (f"只數在參數表（human_study/al_v2/points.json）裡的設計；另有 {len(lo)} 個設計不在參數表裡（第二輪自由設計），其中 {len(loo)} 個沒有判定，不放進分類（待決第 102 題，實作時自選）。" if lo else '')
           + ('' if over else '沒有類別超過上限；狀態不由本程式改成合格。'))
    s10 = (head + f"{c['total']} 個設計全部有類別，沒有類別的 {len(c['no_class'])} 個" + (f"（{'、'.join(c['no_class'][:10])}）" if c['no_class'] else '')
           + f"。不合格 {n['fail']}、灰區 {n['grey']}、還沒有判定 {n['open']}、通過 {n['both']}。")
    return {('DIV-03', 'TIED'): (s03, 'fail' if rate < THRESHOLD else None, rate >= THRESHOLD), ('DIV-03', 'FRIC'): (s03, 'fail' if rate < THRESHOLD else None, rate >= THRESHOLD),
            ('DIV-07', 'FRIC'): (s07, 'fail' if r7 < THRESHOLD else None, r7 >= THRESHOLD), ('DIV-04', 'TIED'): (s04, 'fail' if over else None, not over),
            ('OBS-10', 'TIED'): (s10, 'fail' if c['no_class'] else None, False), ('OBS-10', 'FRIC'): (s10, 'fail' if c['no_class'] else None, False)}


def digest(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()


def undo(folder):
    """put back what this program wrote, and nothing another party wrote in the meantime. The two decision records are append-only and other
    sessions append to them: only the entry this program appended is taken out. A file this program rewrote (registry, scorecard, count file)
    is put back from its copy unless someone changed it after the recount wrote it. Returns the files it had to leave."""
    back = json.load(open(os.path.join(folder, 'h63_backup.json'))); app = back.get('appended', {}); after = back.get('after', {}); left = []
    for i, f in enumerate(back['files']):
        src = os.path.join(folder, f'h63_file_{i}')
        if not os.path.exists(src) or not os.path.exists(f) or open(f, 'rb').read() == open(src, 'rb').read(): continue
        if f in (DEC, EDEC):
            if f not in app: continue                                   # this program appended nothing to it: the difference is another party's lines
            t = open(f, encoding='utf-8').read()
            if t.count(app[f]) == 1: open(f, 'w', encoding='utf-8').write(t.replace(app[f], ''))
            else: left.append(f + ': the appended entry was not found exactly once, left as it is')
        elif f in after and digest(f) != after[f]: left.append(f + ': changed after the recount wrote it, left as it is')
        else: shutil.copy2(src, f)
    for f in back.get('made', []):
        if os.path.exists(f): os.remove(f)
    print(f"h63: files put back from {folder}" + (f"; NOT put back: {'; '.join(left)}" if left else ''))
    return left


def main(argv):
    if '--undo' in argv:
        return 5 if undo(argv[argv.index('--undo') + 1]) else 0
    if '--note' not in argv or not argv[argv.index('--note') + 1].strip(): print(__doc__); return 2
    note = argv[argv.index('--note') + 1].strip(); apply = '--apply' in argv
    backup = argv[argv.index('--backup') + 1] if '--backup' in argv else None
    if apply and not backup: print('--apply needs --backup <folder>'); return 2
    try: c = counts()
    except Exception as ex: print(f'h63: the counts could not be made: {ex}'); return 3
    print(json.dumps({k: v for k, v in c.items() if k != 'open'}, ensure_ascii=False))
    if not apply: print('h63: nothing written (no --apply); DIV-04 not counted (its program writes a file)'); return 0
    os.makedirs(backup, exist_ok=True); d4name = os.path.join(SPLIT, 'div04_noncomputable_bias_' + time.strftime('%Y%m%d') + '.json')
    files = list(FILES) + [d4name]; made = []
    for i, f in enumerate(files):
        if os.path.exists(f): shutil.copy2(f, os.path.join(backup, f'h63_file_{i}'))
        else: made.append(f)
    back = dict(files=files, made=made, time=time.strftime('%Y-%m-%d %H:%M'), appended={}, after={})
    def save(): json.dump(back, open(os.path.join(backup, 'h63_backup.json'), 'w'), indent=1, ensure_ascii=False)
    def append(f, text):
        back['appended'][f] = text; save()
        with open(f, 'a', encoding='utf-8') as h: h.write(text)
    save()
    try:
        d4file, d4 = div04()
        if sorted(d4['open'] + d4.get('left_out_open', [])) != c['open']: raise RuntimeError('the count file of ops/div04_bias.py was not made from the current open list')
        now = time.strftime('%Y-%m-%d %H:%M'); seg = segments(c, d4file, d4, note, now)
        reg = json.load(open(REG, encoding='utf-8')); judge = []
        for ck in reg['checks']:
            for cfg in list(ck.get('status', {})):
                if (ck['id'], cfg) not in seg: continue
                text, to_state, meets = seg[(ck['id'], cfg)]; st = ck['status'][cfg]
                st['value'] = (st.get('value') or '') + ' ｜' + text; st['date'] = time.strftime('%Y-%m-%dT%H:%M:%S')   # with seconds (2026-12-26: a minute stamp 15:56 was older than the tables of 15:56:10 this program had just read, so the cell showed as stale at once)
                if to_state and st.get('state') != to_state: st['state_before_' + time.strftime('%Y%m%d%H%M')] = st.get('state'); st['state'] = to_state
                elif meets and st.get('state') == 'fail': judge.append(f"{ck['id']} [{cfg}]")
        open(REG, 'w', encoding='utf-8').write(json.dumps(reg, indent=1, ensure_ascii=False) + '\n')
        r5 = c['r5']; n = c['lists']
        line = (f"friction-check-exceeded {r5['friction-check-exceeded'][0]}, interface-shear {r5['interface-shear'][0]} (flag), radial-mix {r5['radial-mix'][0]}, "
                f"friction-computability {r5['friction-computability'][0]}")
        body = (f"- Written by `scripts/8_audit/h63_recount_after_chain.py` at the rerun, before its commit. Reason of the rerun: {note}.\n"
                f"- Tables: {c['total']} designs: fail {n['fail']}, grey {n['grey']}, open {n['open']}, pass {n['both']}. Counts for the register: {line}.\n"
                f"- Cells recounted from the tables (text segment appended, date set): DIV-03 {c['with_verdict']} / {c['total']} = {pct(c['with_verdict'], c['total'])}"
                + (f" (first-round designs only: {c['first']['with_verdict']} / {c['first']['total']} = {pct(c['first']['with_verdict'], c['first']['total'])}; which denominator counts is not decided, pending item 102; the state follows all designs)" if c['first']['total'] != c['total'] else '') + "; "
                f"DIV-07 {c['judged']} / {c['queued']} = {pct(c['judged'], c['queued'])}; DIV-04 from `../biocage-evo/results/method/split/{os.path.basename(d4file)}` "
                f"({d4['n']} designs counted, open {len(d4['open'])}, limit {d4['limit']:.3f}, classes over the limit: {', '.join(d4['any_over']) or 'none'}"
                + (f"; {len(d4.get('left_out', []))} designs without a point in the parameter table are left out, {len(d4.get('left_out_open', []))} of them open" if d4.get('left_out') else '') + "); OBS-10 designs without a class: "
                f"{len(c['no_class'])}.\n"
                f"- State rule of the program: a count under its threshold sets the cell to fail; a cell is never set to pass by the program."
                + (f" Cells that are fail while their count meets the criterion, left for a session: {', '.join(judge)}." if judge else '') + "\n"
                f"- Not done by the program: usage limit R21, the friction-demand document, the cells marked stale for a changed component program.\n")
        append(DEC, f"\n## {now} Main line: count cells and class counts after a rerun of the official verdict chain (written by a program)\n" + body)
        append(EDEC, f"\n## {now} official verdict tables rebuilt (platform human_study/DECISIONS.md, entry of the same time)\n"
                     f"- {note}. Tables: {c['total']} designs: fail {n['fail']}, grey {n['grey']}, open {n['open']}, pass {n['both']}; {line}.\n")
        q = subprocess.run([sys.executable, os.path.join(P, 'scripts/8_audit/h33_capability_audit.py')], capture_output=True, text=True, cwd=P)
        if q.returncode: raise RuntimeError('the scorecard program ended with exit %d: %s' % (q.returncode, q.stdout[-300:]))
        stale = r5_stale(c['r5'])
        if stale: raise RuntimeError(f'rule R5 is still not met after writing: {stale}')
        back['after'] = {f: digest(f) for f in files if f not in (DEC, EDEC) and os.path.exists(f)}; save()
    except Exception as ex:
        undo(backup); print(f'h63: NOT DONE, files put back: {ex}'); return 3
    print(f"h63: cells and documents written; {'A SESSION MUST JUDGE: ' + ', '.join(judge) if judge else 'no cell left for a session'}")
    return 4 if judge else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
