"""Platform capability audit: verdict of every capability object per platform configuration (PI 2026-11-01 / 11-02).

Object model (rules in human_study/PLATFORM_CAPABILITIES.md, instances in human_study/platform_capabilities.json):
  Capability ([物理] [數值] [速度] [觀測] [多元]; secondary [泛化] [時程]) -> Facets -> Checks
  Check       one measurable test: method, threshold, configs it applies to, required (blocking) or advisory,
              the platform Components it depends on, and a status per Config (pass / fail / partial / not_run / deferred + date)
  Restriction a usage limit attached to checks: 'bounded' (deviation direction and bound known -> results usable with the
              limit; upgrades the check to 有條件合格), 'exclusion' (results must not be used for X; no upgrade), 'scope'
              (sentence every conclusion must carry; secondary capabilities)
  Component   platform files; a component modified after a check's evidence date makes that check STALE: re-run it, or, if the
              change cannot affect it, add status.reconfirmed {date, note} (the evidence date itself is never moved)
Verdict of a facet for one config = worst over its required checks:
  pass -> 合格;  fail -> 不合格 (有條件合格 if a bounded restriction covers it);
  partial / not_run / stale -> 未評 (有條件合格 if a bounded restriction covers it).   Capability = worst facet.
  Order 合格 < 有條件合格 < 未評 < 不合格; secondary capabilities report 暫緩. Advisory checks are listed, never counted.
usage: python scripts/8_audit/h33_capability_audit.py              # validate, write human_study/CAPABILITY_SCORECARD.md, print summary
       python scripts/8_audit/h33_capability_audit.py impact <component id | file path> [...]   # checks to re-run after a change
       python scripts/8_audit/h33_capability_audit.py --check      # validate the registry only (exit 1 on errors)
       python scripts/8_audit/h33_capability_audit.py reconfirm <check id> <config> "<note>"   # re-date one cell after checking its numbers
Goals (2026-12-22): registry key 'goals' lists the questions the PI wants the platform to answer (PI 2026-12-13), each with the checks
  that host it. A goal without a hosting check is a registry ERROR: add a check under an existing capability, or put a new capability
  label on the PI's pending list. Scorecard section 7 shows each goal with the verdicts of its hosts; section 1a counts the required cells.
reconfirm (2026-12-22): stamps the system clock (never a typed time: a typed 02:40 was older than the 02:42 evidence file on 2026-12-21)
  and keeps the earlier note behind the new one (earlier notes were overwritten by hand before).
"""
import os, re, sys, json, time
from dataclasses import dataclass, field
from datetime import datetime

P = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REG = os.path.join(P, 'human_study/platform_capabilities.json')
SHEET = os.path.join(P, '../biocage-evo/results/method/slipout/slipout_sheet.json')


def goal_facts(sheet_path=SHEET):
    """Counts a goal answer may quote, taken from the slip-out sheet when the scorecard is written. 2026-12-24 (QA D-20261224-19): two counts typed
    into the goal answers by hand went stale (6 for 9, 70 for 73). An answer now names the count as {name}; the number is never stored in the registry."""
    try: s = json.load(open(sheet_path))
    except (OSError, ValueError): return {}
    dt = [r.get('direct_test') or {} for r in s.get('rows') or []]; c = (s.get('_meta') or {}).get('counts') or {}
    return dict(lower_bound_designs=sum(1 for d in dt if d.get('mu_onset_lower_bound') is not None),
                direct_value_designs=sum(1 for d in dt if d.get('all_six_resolved')), mu03_designs=c.get('friction_single_motion'))


def fill_answer(text, facts):
    """-> (text with every {name} replaced by its count, [names with no count]). A name with no count stays visible; it is never printed as a number."""
    miss = []
    def one(m):
        v = facts.get(m.group(1))
        if isinstance(v, bool) or not isinstance(v, int): miss.append(m.group(1)); return f'【無法計數：{m.group(1)}】'
        return str(v)
    return re.sub(r'\{(\w+)\}', one, text or ''), miss
OUT = os.path.join(P, 'human_study/CAPABILITY_SCORECARD.md')
ORDER = ['合格', '有條件合格', '未評', '不合格']
RESULT_EXT = ('.json', '.csv', '.npz', '.txt')       # evidence files whose rewrite makes a pass / partial label stale (item 27(g))
LIVING = {os.path.normpath(x) for x in ('human_study/qa/weak_spots.json', 'human_study/qa/QA_SPEC.json', 'human_study/qa/QA_STATUS.json',
          'human_study/platform_capabilities.json', 'human_study/disk_usage.json', 'human_study/gpu_samples.csv')}   # registers rewritten by their own tools
STATE_ZH = {'pass': '通過', 'fail': '不通過', 'partial': '部分', 'not_run': '未做', 'deferred': '暫緩', 'stale': '過期'}


def parse_date(s):
    if not s: return None
    return datetime.fromisoformat(s if 'T' in s else s + 'T23:59:59').timestamp()


def worst(vs):
    vs = [v for v in vs if v in ORDER]
    return max(vs, key=ORDER.index) if vs else 'n/a'


@dataclass
class Component:
    id: str
    name: str
    paths: list
    _mtime: float = None

    def mtime(self):                                    # newest file under the component's paths (None if none exist)
        if self._mtime is None:
            ts = []
            for p in self.paths:
                a = os.path.normpath(os.path.join(P, p))
                if os.path.isfile(a): ts.append(os.path.getmtime(a))
                for root, dirs, files in os.walk(a):
                    dirs[:] = [d for d in dirs if d not in ('__pycache__', '.git')]
                    ts += [os.path.getmtime(os.path.join(root, f)) for f in files]
            self._mtime = max(ts) if ts else 0.0
        return self._mtime or None


@dataclass
class Restriction:
    id: str
    type: str
    configs: list
    covers: list
    text: str
    refs: list = field(default_factory=list)


@dataclass
class Check:
    id: str
    cap: str
    facet: str
    name: str
    required: bool
    configs: list
    depends: list
    status: dict
    raw: dict

    def result(self, cfg, reg):
        """(effective state, components modified after the evidence) for one config; None if not applicable."""
        if cfg not in self.configs: return None
        st = self.status.get(cfg, {'state': 'not_run'})
        t = max([x for x in (parse_date(st.get('date')), parse_date(st.get('reconfirmed', {}).get('date'))) if x] or [0]) or None
        # depends_exclude {config: [component, ...]} (2026-12-14): a component that the check depends on for one config only (NUM-13: the gpufe
        # solver matters for the GPUFE config, not for the FEBio read-out of FRIC). Each exclusion needs a reason in depends_exclude_reason.
        deps = [c for c in self.depends if c not in (self.raw.get('depends_exclude') or {}).get(cfg, [])]
        newer = [c for c in deps if t and reg.components[c].mtime() and reg.components[c].mtime() > t]
        newer += self.evidence_newer(t) if t else []
        state = st['state']
        if newer and state in ('pass', 'partial'): state = 'stale'   # a fail label stays fail (it never looks better because it is old)
        return state, newer

    def evidence_newer(self, t):
        """Result files listed as evidence that were rewritten after the label date (PI 2026-12-08, pending item 27(g); gap of
        QA_AUDIT_2026-11-17 item 5). Counted: files with a result extension. Not counted: run directories (their mtime moves with every
        marker or archive link; FE-704 checks them), documents and logs (.md, .log: they grow all the time), code (.py: covered by the
        components) and the living registers in LIVING."""
        out = []
        for e in self.raw.get('evidence', []):
            if os.path.normpath(e) in LIVING: continue
            a = os.path.normpath(os.path.join(P, e))
            if os.path.splitext(a)[1] in RESULT_EXT and os.path.isfile(a) and os.path.getmtime(a) > t: out.append(e)
        return out

    def verdict(self, cfg, reg):
        r = self.result(cfg, reg)
        if r is None: return None
        state = r[0]
        if state == 'deferred': return '暫緩'
        if state == 'pass': return '合格'
        bounded = any(x.type == 'bounded' and self.id in x.covers and cfg in x.configs for x in reg.restrictions.values())
        if bounded: return '有條件合格'
        return '不合格' if state == 'fail' else '未評'


@dataclass
class Facet:
    id: str
    name: str
    question: str
    checks: list = field(default_factory=list)

    def verdict(self, cfg, reg):
        return worst([c.verdict(cfg, reg) for c in self.checks if c.required])


@dataclass
class Capability:
    id: str
    label: str
    name: str
    priority: str
    question: str
    facets: dict

    def verdict(self, cfg, reg):
        if not any(cfg in c.configs for f in self.facets.values() for c in f.checks): return 'n/a'
        if self.priority == 'secondary': return '暫緩'
        w = worst([f.verdict(cfg, reg) for f in self.facets.values()])
        # 2026-12-08: a configuration stopped by a PI decision (configs.<cfg>.suspended) is shown as 暫停 with its last verdict kept;
        # it is neither n/a nor passing, and its check rows stay in sections 2 and 5 (history).
        return f'暫停（停用前：{w}）' if reg.configs[cfg].get('suspended') else w


class Registry:
    def __init__(self, path=REG):
        d = json.load(open(path, encoding='utf-8'))
        self.configs = d['configs']
        self.components = {k: Component(k, v['name'], v['paths']) for k, v in d['components'].items()}
        self.restrictions = {k: Restriction(k, v['type'], v['configs'], v['covers'], v['text'], v.get('refs', []))
                             for k, v in d['restrictions'].items()}
        self.caps = {k: Capability(k, v['label'], v['name'], v['priority'], v['question'],
                                   {f: Facet(f, fv['name'], fv['question']) for f, fv in v['facets'].items()})
                     for k, v in d['capabilities'].items()}
        self.checks = {}
        self.errors, self.warnings = [], []
        self.goals = d.get('goals', {}).get('items', [])
        for c in d['checks']:
            if c['id'] in self.checks: self.errors.append(f"duplicate check id {c['id']}"); continue
            ck = Check(c['id'], c['cap'], c['facet'], c['name'], c['required'], c['configs'], c['depends'], c['status'], c)
            self.checks[ck.id] = ck
            if ck.cap not in self.caps or ck.facet not in self.caps[ck.cap].facets:
                self.errors.append(f"{ck.id}: unknown capability/facet {ck.cap}.{ck.facet}"); continue
            self.caps[ck.cap].facets[ck.facet].checks.append(ck)
        self._validate()

    def _validate(self):
        E, W = self.errors, self.warnings
        for ck in self.checks.values():
            E += [f"{ck.id}: unknown config {g}" for g in ck.configs if g not in self.configs]
            E += [f"{ck.id}: unknown component {c}" for c in ck.depends if c not in self.components]
            for g, cs in (ck.raw.get('depends_exclude') or {}).items():
                E += [f"{ck.id}: depends_exclude names config {g} that is not in its configs"] if g not in ck.configs else []
                E += [f"{ck.id}: depends_exclude {g} names {c}, which is not in its depends" for c in cs if c not in ck.depends]
                E += [f"{ck.id}: depends_exclude {g} has no reason in depends_exclude_reason"] if not (ck.raw.get('depends_exclude_reason') or {}).get(g) else []
            E += [f"{ck.id}: status for {g} not in its configs" for g in ck.status if g not in ck.configs]
            for g, st in ck.status.items():
                if st.get('state') not in STATE_ZH or st.get('state') == 'stale': E.append(f"{ck.id}/{g}: bad state {st.get('state')}")
                if st.get('state') in ('pass', 'fail', 'partial') and not st.get('date'): W.append(f"{ck.id}/{g}: {st['state']} without a date")
            for e in ck.raw.get('evidence', []):
                if not os.path.exists(os.path.normpath(os.path.join(P, e))): W.append(f"{ck.id}: evidence path missing: {e}")
            if ck.raw.get('threshold_src', '').startswith('提案'): pass  # proposals are listed in the scorecard, not warned
        for r in self.restrictions.values():
            E += [f"{r.id}: covers unknown check {c}" for c in r.covers if c not in self.checks]
            if r.type not in ('bounded', 'exclusion', 'scope'): E.append(f"{r.id}: bad type {r.type}")
        for c in self.components.values():
            if c.mtime() is None: W.append(f"component {c.id}: no files at {c.paths}")
        for cap in self.caps.values():
            for f in cap.facets.values():
                if not any(c.required for c in f.checks): W.append(f"{cap.id}.{f.id}: no required check")
        seen = set()
        for g in self.goals:
            if g.get('id') in seen: E.append(f"goal {g.get('id')}: duplicate id")
            seen.add(g.get('id'))
            E += [f"goal {g.get('id')}: host {h} is not a check" for h in g.get('hosts', []) if h not in self.checks]
            if not [h for h in g.get('hosts', []) if h in self.checks] and not g.get('not_a_check'):
                E.append(f"goal {g.get('id')}: no hosting check (add a check under an existing capability, or propose a new label to the PI)")
            if g.get('not_a_check') and g.get('hosts'): E.append(f"goal {g.get('id')}: not_a_check and hosts are both set")
            E += [f"goal {g.get('id')}: the answer names the count {{{k}}}, which cannot be counted from the slip-out sheet" for k in fill_answer(g.get('answer', ''), goal_facts())[1]]

    def progress(self):
        """Required cells per primary capability and active config: {(cap id, config): {verdict: count}}."""
        out = {}
        for cap in self.caps.values():
            if cap.priority != 'primary': continue
            for g in self.configs:
                if self.configs[g].get('suspended'): continue
                vs = [c.verdict(g, self) for f in cap.facets.values() for c in f.checks if c.required and g in c.configs]
                if vs: out[(cap.id, g)] = {v: vs.count(v) for v in ORDER if vs.count(v)}
        return out

    def impact(self, target):
        a = os.path.normpath(os.path.join(P, target)) if target not in self.components else None
        comps = [target] if a is None else [c.id for c in self.components.values()
                 if any(a == (q := os.path.normpath(os.path.join(P, p))) or a.startswith(q + os.sep) for p in c.paths)]
        return comps, [ck for ck in self.checks.values() if set(ck.depends) & set(comps)]


def cell(ck, cfg, reg):
    r = ck.result(cfg, reg)
    if r is None: return '—'
    s = STATE_ZH[r[0]] + (f"（{','.join(r[1])} 已改動）" if r[1] else '')
    v = ck.status.get(cfg, {}).get('value')
    return s + (f"：{v}" if v else '')


def render(reg):
    cfgs = list(reg.configs)
    L = [f"# 平台能力計分表（自動產生 {time.strftime('%Y-%m-%d %H:%M')}）", '',
         '由 `scripts/8_audit/h33_capability_audit.py` 從 `human_study/platform_capabilities.json` 產生，**不要手改**。'
         '判定規則見 `PLATFORM_CAPABILITIES.md`。門檻來源標「提案」的數字由 PI 拍板（[決定]）。', '',
         '## 1. 總表（能力 × 平台配置）', '', '| 能力 | ' + ' | '.join(f"{g} {reg.configs[g]['name']}" for g in cfgs) + ' |',
         '|---|' + '---|' * len(cfgs)]
    for cap in reg.caps.values():
        L.append(f"| **{cap.label}** {cap.name} | " + ' | '.join(cap.verdict(g, reg) for g in cfgs) + ' |')
    L += [f"- 配置 {g} 已暫停：{reg.configs[g]['suspended']['text']}" for g in cfgs if reg.configs[g].get('suspended')]
    L += ['', '面向層級（必要檢查的最差者）：', '', '| 能力.面向 | ' + ' | '.join(cfgs) + ' |', '|---|' + '---|' * len(cfgs)]
    for cap in reg.caps.values():
        if cap.priority != 'primary': continue
        for f in cap.facets.values():
            L.append(f"| {cap.label} {f.name} | " + ' | '.join(f.verdict(g, reg) for g in cfgs) + ' |')
    pr = reg.progress(); act = [g for g in cfgs if not reg.configs[g].get('suspended')]
    L += ['', '## 1a. 完成進度（必要檢查的格數；主要能力、未暫停的配置）', '', '| 能力 | 配置 | 必要檢查 | ' + ' | '.join(ORDER) + ' | 還沒合格的檢查 |', '|---|---|---|' + '---|' * (len(ORDER) + 1)]
    for (cid, g), cnt in pr.items():
        cap = reg.caps[cid]; rest = [c.id for f in cap.facets.values() for c in f.checks if c.required and g in c.configs and c.verdict(g, reg) != '合格']
        L.append(f"| {cap.label} | {g} | {sum(cnt.values())} | " + ' | '.join(str(cnt.get(v, 0)) for v in ORDER) + f" | {', '.join(rest) or '—'} |")
    for g in act:
        tot = {v: sum(cnt.get(v, 0) for (c, gg), cnt in pr.items() if gg == g) for v in ORDER}; n = sum(tot.values())
        L.append(f"| **合計** | {g} | {n} | " + ' | '.join(f"{tot[v]}" for v in ORDER) + f" | 合格 {tot['合格']}／{n}，合格或有條件合格 {tot['合格'] + tot['有條件合格']}／{n} |")
    L += ['', '## 2. 擋住合格的必要檢查', '', '| 檢查 | 能力 | 配置 | 判定 | 狀態 | 參照 |', '|---|---|---|---|---|---|']
    for ck in reg.checks.values():
        if not ck.required or reg.caps[ck.cap].priority != 'primary': continue
        for g in ck.configs:
            v = ck.verdict(g, reg)
            if v in ('未評', '不合格', '有條件合格'):
                L.append(f"| {ck.id} {ck.name} | {reg.caps[ck.cap].label} | {g} | {v} | {cell(ck, g, reg)} | {', '.join(ck.raw.get('refs', []))} |")
    stale = [(ck, g, r[1]) for ck in reg.checks.values() for g in ck.configs if (r := ck.result(g, reg)) and r[1]]
    L += ['', '## 3. 證據過期（元件或證據結果檔在標籤日期之後被修改：重跑，或核對數字後更新日期並註記）', '']
    L += [f"- {ck.id} {ck.name} [{g}]：{', '.join((f'{c}（{reg.components[c].name}）' if c in reg.components else f'證據檔 {c}') for c in cs)}" for ck, g, cs in stale] or ['- 無']
    L += ['', '## 4. 使用限制', '', '| 編號 | 類型 | 配置 | 涵蓋檢查 | 內容 |', '|---|---|---|---|---|']
    tz = {'bounded': '界定（可升為有條件合格）', 'exclusion': '禁用', 'scope': '範圍聲明'}
    L += [f"| {r.id} | {tz[r.type]} | {','.join(r.configs)} | {','.join(r.covers)} | {r.text} |" for r in reg.restrictions.values()]
    L += ['', '## 5. 檢查目錄', '']
    for cap in reg.caps.values():
        L += [f"### {cap.label} {cap.name}" + ('（次要，暫緩）' if cap.priority == 'secondary' else ''), '', cap.question, '']
        for f in cap.facets.values():
            L += [f"**{f.name}** — {f.question}", '', '| ID | 檢查 | 方法 | 門檻（來源） | 必要 | ' + ' | '.join(cfgs) + ' |',
                  '|---|---|---|---|---|' + '---|' * len(cfgs)]
            for ck in f.checks:
                r = ck.raw
                L.append(f"| {ck.id} | {ck.name} | {r['method']} | {r['threshold']}（{r.get('threshold_src') or '—'}） | "
                         f"{'是' if ck.required else '診斷'} | " + ' | '.join(cell(ck, g, reg) for g in cfgs) + ' |')
            L.append('')
    L += ['## 6. 登錄檔檢查', ''] + [f"- 錯誤：{e}" for e in reg.errors] + [f"- 警告：{w}" for w in reg.warnings]
    if not (reg.errors or reg.warnings): L.append('- 無')
    if reg.goals:
        L += ['', '## 7. 平台目標對照（負責人列的問題 ↔ 承接它的檢查；沒有檢查承接的目標是登錄檔錯誤）', '', '| 目標 | 問題 | 承接的檢查與目前判定 | 目前能回答到哪裡 |', '|---|---|---|---|']
        for g in reg.goals:
            hs = '；'.join(f"{h} " + '、'.join(f"{c}:{reg.checks[h].verdict(c, reg)}" for c in reg.checks[h].configs if not reg.configs[c].get('suspended'))
                           for h in g.get('hosts', []) if h in reg.checks) or f"（不是檢查：{g.get('not_a_check')}）"
            L.append(f"| {g['id']} | {g['text']}（{g.get('source', '')}） | {hs} | {fill_answer(g.get('answer', ''), goal_facts())[0]} |")
    return '\n'.join(L) + '\n'


def main(argv):
    # 2026-12-24: an unknown argument used to fall through to the default mode, which rewrites the scorecard (a '--help' did that on 2026-12-23)
    if argv and argv[0] not in ('impact', 'reconfirm', '--check'):
        print(f"unknown argument {argv[0]!r}: nothing done. usage: no argument (write the scorecard) | --check | impact <path>... | reconfirm <check id> <config> \"<note>\""); return 2
    reg = Registry(REG)
    if argv[:1] == ['impact']:
        for t in argv[1:]:
            comps, cks = reg.impact(t)
            print(f"{t}: components {comps or 'none'}")
            for ck in cks: print(f"  re-run {ck.id:7s} {reg.caps[ck.cap].label}{'' if ck.required else '(診斷)'} {ck.name}  [{','.join(ck.configs)}]")
            print(f"  capabilities affected: {sorted({reg.caps[c.cap].label for c in cks})}")
        return 0
    if argv[:1] == ['reconfirm']:
        if len(argv) != 4 or argv[1] not in reg.checks or argv[2] not in reg.checks[argv[1]].configs or not argv[3].strip():
            print('usage: reconfirm <check id> <config> "<note: what was checked against which file>"'); return 2
        d = json.load(open(REG, encoding='utf-8')); ck = next(c for c in d['checks'] if c['id'] == argv[1]); st = ck['status'].setdefault(argv[2], {'state': 'not_run'})
        old = st.get('reconfirmed'); now = time.strftime('%Y-%m-%dT%H:%M')
        st['reconfirmed'] = {'date': now, 'note': f"{time.strftime('%Y-%m-%d %H:%M')}：{argv[3].strip()}" + (f" ｜前一次註記（{old.get('date')}）：{old.get('note', '')}" if old else '')}
        open(REG, 'w', encoding='utf-8').write(json.dumps(d, indent=1, ensure_ascii=False) + '\n')
        new = Registry(REG); r = new.checks[argv[1]].result(argv[2], new); print(f"{argv[1]} [{argv[2]}] reconfirmed {now}; state now {r[0]}" + (f"; still newer: {r[1]}" if r[1] else '')); return 0
    for e in reg.errors: print('ERROR', e)
    for w in reg.warnings: print('warn ', w)
    if argv[:1] == ['--check']: return 1 if reg.errors else 0
    open(OUT, 'w', encoding='utf-8').write(render(reg))
    for cap in reg.caps.values():
        print(f"{cap.label:6s} " + '  '.join(f"{g}:{cap.verdict(g, reg)}" for g in reg.configs))
    print('wrote', os.path.relpath(OUT, P))
    return 1 if reg.errors else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
