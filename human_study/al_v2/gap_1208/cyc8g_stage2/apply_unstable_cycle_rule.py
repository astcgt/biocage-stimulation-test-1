"""F13 step 1 (2026-12-22): add the rule 'unstable tied window + computed 8-cycle peak over 1.0 mm -> DESIGN/cyclic-displacement-limit-lowerbound'
to a copy of evo ops/collect_split.py. usage: python3 apply_unstable_cycle_rule.py <path of collect_split.py>   (edits that file in place; refuses twice)
The dry run of 2026-12-22 applied it to a temporary tree; the live file is edited with this same script together with the CYC8G stage-2 chain run."""
import sys
MARK = 'F13 step 1'
anchor = "    gq8 = [q for q in dup.get(p, [p]) if q in cyc8g] if g56_switched(p) else []; use_g8 = bool(gq8)   # CYC8G (see above)\n"
new = anchor + '''    # F13 step 1 (2026-12-22; PI 2026-12-14 convergence rule, same reasoning as the compression-under-friction branch above): a design held open only
    # by an unstable TIED window fails when its real-friction 8-cycle record already has a computed peak over 1.0 mm in any direction (item 45 (a)).
    # The friction runs do not use the unstable tied window, and that window cannot turn the fail into a pass, so it needs no fix. Only for a record
    # whose parent is the design's own insertion process (not for a G56-switched design: its production-parent record is superseded, item 68 (b)).
    if c['class'] == '[數值]/unstable-window' and not g56_switched(p) and any(x.get('over_limit_peaks') for x in recs.values()):
        move('fail', 'DESIGN/cyclic-displacement-limit-lowerbound', '黏死窗口不穩定（' + c['reason'][:60] + '…），但真實摩擦的 8 圈運算已算出的峰值中任何方向平移超過 1.0 毫米（PI 2026-12-14 第 45 題 (a)；PI 2026-12-14「會碰到這種收斂問題的設計都是不合格的設計，那就不需要解決，直接貼不合格標籤」）：' +
             '; '.join(f"{q} {pk['source']} 第 {pk['cycle']} 圈{'屈曲' if pk['window'] == 'flexion' else '後伸'}峰值 {pk['inplane_mm']:.2f} mm（8 圈母流程：{x.get('route')}）" for q, x in recs.items() for pk in (x.get('over_limit_peaks') or [])[:1]))
'''


def patch(s):
    """-> the source text of collect_split.py with the rule added (the property test of the rule uses the same function before the live edit)."""
    assert s.count(anchor) == 1 and MARK not in s, 'anchor line missing, or the rule is already in the file'
    return s.replace(anchor, new)


if __name__ == '__main__':
    f = sys.argv[1]; s = open(f, encoding='utf-8').read()
    open(f, 'w', encoding='utf-8').write(patch(s)); print('rule added to', f)
