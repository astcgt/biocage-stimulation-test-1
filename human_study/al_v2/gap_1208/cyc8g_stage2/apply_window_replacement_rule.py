"""PI pending item 72 (2026-12-22, 「72 照建議」 = option 甲): add the rule 'a tied window slot of one design takes the stored read-out of a named
independent window' to a copy of evo ops/collect_split.py. The slots are listed, with their provenance, in results/method/split/window_replacements.json
(today one entry: p131 extension -> tied_cov_split/p131_gpu6/w_extension, the independent window of the coverage run TIEDCOV).
usage: python3 apply_window_replacement_rule.py <path of collect_split.py>   (edits that file in place; refuses twice)"""
import sys
MARK = 'window replacements with provenance'
a1 = "best, comp = {}, {}\n"
n1 = '''# ---- window replacements with provenance (results/method/split/window_replacements.json; PI pending item 72, 2026-12-22 「72 照建議」): a tied window
# slot of ONE design takes the stored read-out of a named independent window in place of every other candidate. p131 extension: the whole-run window is
# unstable by the current read rule; the coverage run TIEDCOV computed the same window as an independent restart of the same model, to the target
# (pending item 34 (b)). Only the listed slot is read from that set. The read-outs must be fresh like every other read-out (item 34 (c)); a design that
# shares its evidence with other ids is refused (the rule is per design).
replaced_windows = {}
_fwr = os.path.join(OUT, 'window_replacements.json')
for _p, _ws in (json.load(open(_fwr)) if os.path.exists(_fwr) else {}).items():
    if _p.startswith('_'): continue
    if _p in dup: sys.exit(f'WINDOW REPLACEMENT REFUSED: {_p} shares its evidence with {dup[_p]}. Nothing was written.')
    for _wn, _x in _ws.items():
        _f4, _f5 = os.path.join(E, _x['e04']), os.path.join(E, _x['e05']); _case = R + _x['case']
        if _wn not in WIN or pid(_case) != _p or not valid(_case): sys.exit(f'WINDOW REPLACEMENT REFUSED: {_p} {_wn} -> {_x["case"]} is not a valid window of this design. Nothing was written.')
        if not (fresh(_f4, 'e04') and fresh(_f5, 'e05')): sys.exit(f'STALE REPLACEMENT READ-OUT: {_x["e04"]} or {_x["e05"]} is older than its read program. Nothing was written.')
        _r4 = json.load(open(_f4))['windows'][_wn]; _r5 = json.load(open(_f5))['windows'][_wn]
        e04c.setdefault(_p, {})[_wn] = [(_r4, _case, -1)]; e05c.setdefault(_p, {'sus': [], 'win': {}})['win'][_wn] = [(_r5, _case, -1)]
        replaced_windows.setdefault(_p, {})[_wn] = dict(source=_x['case'], decision=_x.get('decision'))
'''
a2 = "    if unstable: c['unstable_windows'] = unstable\n"
n2 = a2 + "    if p in replaced_windows: c['window_replacements'] = replaced_windows[p]   # provenance of a replaced slot (item 72)\n"


def patch(s):
    """-> the source text of collect_split.py with the rule added."""
    assert s.count(a1) == 1 and s.count(a2) == 1 and MARK not in s, 'an anchor line is missing, or the rule is already in the file'
    return s.replace(a1, n1 + a1).replace(a2, n2)


if __name__ == '__main__':
    f = sys.argv[1]; s = open(f, encoding='utf-8').read()
    open(f, 'w', encoding='utf-8').write(patch(s)); print('rule added to', f)
