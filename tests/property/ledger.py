"""Ledger of the fixed errors: human_study/qa/FIXED_ERRORS.json (source of truth) -> human_study/qa/FIXED_ERRORS.md (for reading).

One row per error that was found and fixed in this project (mined 2026-12-07 from the two decision logs, the eleven semantic
audit reports, the QA system table, the retracted-claims register, the git history and the session notes).
Each row ends in exactly one status:
  tested            a property test exists (tests = [file::function]); catches_bug says whether the test was shown to fail on the
                    original mistake (a 'buggy twin')
  covered_by_guard  the row is a document error whose class is checked by an automatic guard that has its own property test
  duplicate_of      the same error as another row (seen through another source)
  why_not           no code test is possible (needs a simulation run, or is an operating habit, or is a wording correction);
                    why_not says so and names what guards it now
  open              the source records the error but no fix: still a hole
  pending           a code test is possible and not written yet

usage: python3 tests/property/ledger.py merge <result.json> [...]   # apply test-writer result files (rows: id, status, tests, ...)
       python3 tests/property/ledger.py render                      # rewrite FIXED_ERRORS.md and print the counts
       python3 tests/property/ledger.py check                       # exit 1 when the ledger and the test files disagree
       python3 tests/property/ledger.py pending [text]              # rows still without a test whose code field contains text (e.g. h19_scheduler)
"""
import ast, collections, glob, json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(os.path.dirname(HERE))
LEDGER = os.path.join(P, 'human_study', 'qa', 'FIXED_ERRORS.json'); MD = os.path.join(P, 'human_study', 'qa', 'FIXED_ERRORS.md')
STATUS = ('tested', 'covered_by_guard', 'duplicate_of', 'why_not', 'open', 'pending')
ZH = dict(tested='已有屬性測試', covered_by_guard='由自動守門檢查涵蓋（守門本身有屬性測試）', duplicate_of='與另一列是同一個錯誤', why_not='無法寫成程式測試（附原因與現行守門）',
          open='來源沒有記錄修正：仍是洞', pending='可以寫測試，尚未寫')
AREA = dict(V='判定與指標程式', B='模型組裝與重啟程式', O='排程、守門與稽核程式')


def load(): return json.load(open(LEDGER, encoding='utf-8'))


def save(d): json.dump(d, open(LEDGER, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def test_index():
    """{file::function: set of fe ids} for every test function in tests/property (read with ast; nothing is imported)."""
    out = {}
    for f in sorted(glob.glob(os.path.join(HERE, 'test_*.py'))):
        for node in ast.parse(open(f, encoding='utf-8').read()).body:
            if isinstance(node, ast.FunctionDef) and node.name.startswith('test_'):
                ids = set()
                for dec in node.decorator_list:
                    if isinstance(dec, ast.Call) and ast.unparse(dec.func).endswith('mark.fe'):
                        ids |= {a.value for a in dec.args if isinstance(a, ast.Constant)}
                out[f'{os.path.basename(f)}::{node.name}'] = ids
    return out


def xfail_tests():
    """Names (file::function) of the tests marked as a strict expected failure: the test exists and shows that the fix is incomplete or missing."""
    out = set()
    for f in sorted(glob.glob(os.path.join(HERE, 'test_*.py'))):
        for node in ast.parse(open(f, encoding='utf-8').read()).body:
            if isinstance(node, ast.FunctionDef) and node.name.startswith('test_') and any(isinstance(dec, ast.Call) and ast.unparse(dec.func).endswith('mark.xfail') for dec in node.decorator_list):
                out.add(f'{os.path.basename(f)}::{node.name}')
    return out


def problems(d=None):
    """Disagreements between the ledger and the test files (empty list = consistent)."""
    d = d or load(); rows = d['rows']; ids = {r['id'] for r in rows}; tests = test_index(); bad = []
    if len(ids) != len(rows): bad.append('duplicate ledger ids')
    for r in rows:
        s = r.get('status')
        if s not in STATUS: bad.append(f"{r['id']}: status {s!r}"); continue
        if s in ('tested', 'covered_by_guard'):
            if not r.get('tests'): bad.append(f"{r['id']}: {s} without a test")
            bad += [f"{r['id']}: test not found: {t}" for t in r.get('tests', []) if t.split('[')[0] not in tests]
        if s == 'duplicate_of' and r.get('duplicate_of') not in ids: bad.append(f"{r['id']}: duplicate_of {r.get('duplicate_of')!r} is not a ledger id")
        if s == 'why_not' and len(r.get('why_not') or '') < 20: bad.append(f"{r['id']}: why_not without a reason")
    marked = {i for v in tests.values() for i in v if i.startswith('FE-')}
    bad += [f'test mark {i} is not a ledger id' for i in sorted(marked - ids)]
    return bad


def merge(files):
    d = load(); by = {r['id']: r for r in d['rows']}; n = 0
    for f in files:
        for x in json.load(open(f, encoding='utf-8')):
            r = by.get(x.get('id'))
            if r is None: print('unknown id', x.get('id'), 'in', f); continue
            if x.get('status') not in STATUS: print('bad status', x.get('status'), 'for', x.get('id')); continue
            r['status'] = x['status']
            for k in ('tests', 'catches_bug', 'why_not', 'duplicate_of', 'note'):
                if x.get(k) not in (None, '', []): r[k] = x[k]
            n += 1
    d['updated'] = time.strftime('%Y-%m-%dT%H:%M'); save(d); print('merged', n, 'rows')


def render():
    d = load(); rows = d['rows']; c = collections.Counter(r['status'] for r in rows)
    code = [r for r in rows if r['kind'] in ('pure-function', 'file-logic', 'data-invariant')]
    L = ['# 修過的錯誤登記表（每一列對應一個屬性測試，或一個「為什麼不能測」的理由）', '',
         f"自動產生 {time.strftime('%Y-%m-%d %H:%M')}，`tests/property/ledger.py render`；完整欄位在 `human_study/qa/FIXED_ERRORS.json`，**不要手改本檔**。",
         '測試在 `tests/property/`，執行方式：`python3 tests/property/run.py`（品質檢查 h37 的 R24 每次完整檢查都會跑）。', '',
         '直覺圖像：每修好一個錯，就在那個位置裝一個警報器。警報器不只認得「上次那一個錯」，而是用程式自動產生幾百種輸入去試同一條規則；',
         '而且每個警報器都先拿「當初的錯誤版本」試過一次，確認它真的會響。', '',
         f'## 總表（共 {len(rows)} 列）', '', '| 狀態 | 列數 | 其中在設計判定路徑上 |', '|---|---|---|']
    for s in STATUS:
        L.append(f"| {ZH[s]} | {c.get(s, 0)} | {sum(r['status'] == s and r['path'] == 'verdict' for r in rows)} |")
    t = [r for r in rows if r['status'] == 'tested']; xf = xfail_tests(); inc = [r for r in t if any(x.split('[')[0] in xf for x in r.get('tests', []))]
    L += ['', f"- 可以寫成程式測試的列（純函式、檔案邏輯、結果檔不變量）：{len(code)} 列；已有測試 {sum(r['status'] == 'tested' for r in code)}、判為重複 {sum(r['status'] == 'duplicate_of' for r in code)}、尚未寫 {sum(r['status'] == 'pending' for r in code)}。",
          f"- 已有測試的 {len(t)} 列中，{sum(bool(r.get('catches_bug')) for r in t)} 列的測試已證明「拿當初的錯誤版本來跑會失敗」。",
          f"- 已有測試的列中，{len(inc)} 列帶有「預期失敗」的測試：測試存在，並顯示當初的修正不完整或問題仍在（仍是洞，見下表）。",
          f"- 「無法寫成程式測試」的列是依錯誤類型（求解器／操作程序／文件）歸類的，沒有逐列複核。",
          f"- 來源：{'；'.join(d.get('sources', []))}。", '']
    if inc:
        L += ['## 測試顯示修正不完整的列（仍是洞）', '', '| 編號 | 路徑 | 標題 | 預期失敗的測試 |', '|---|---|---|---|']
        L += [f"| {r['id']} | {'判定' if r['path'] == 'verdict' else '周邊'} | {r['title']} | {'<br>'.join(x for x in r['tests'] if x.split('[')[0] in xf)} |" for r in inc]
        L.append('')
    for s, head in (('open', '## 來源沒有記錄修正的錯誤（仍是洞）'), ('pending', '## 尚未寫測試的列')):
        sel = [r for r in rows if r['status'] == s]
        if not sel: continue
        L += [head, '', '| 編號 | 路徑 | 區域 | 標題 | 來源 |', '|---|---|---|---|---|']
        L += [f"| {r['id']} | {'判定' if r['path'] == 'verdict' else '周邊'} | {AREA.get(r.get('area'), '')} | {r['title']} | {r['source']} |" for r in sel]
        L.append('')
    L += ['## 已有測試的列', '', '| 編號 | 路徑 | 標題 | 測試 | 抓得到原錯誤 |', '|---|---|---|---|---|']
    L += [f"| {r['id']} | {'判定' if r['path'] == 'verdict' else '周邊'} | {r['title']} | {'<br>'.join(r.get('tests', []))} | {'是' if r.get('catches_bug') else '未證明'} |" for r in t]
    open(MD, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print({s: c.get(s, 0) for s in STATUS}, '->', os.path.relpath(MD, P))


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'render'
    if cmd == 'merge': merge(sys.argv[2:]); render()
    elif cmd == 'render': render()
    elif cmd == 'pending':
        key = sys.argv[2] if len(sys.argv) > 2 else ''
        for r in load()['rows']:
            if r['status'] == 'pending' and key in (r.get('code') or ''): print(f"{r['id']}  {r['path']:10s}  {r['title']}  |  {r.get('code')}")
    elif cmd == 'check':
        b = problems(); print('\n'.join(b) or 'ledger and tests agree'); sys.exit(1 if b else 0)
    else: sys.exit(__doc__)
