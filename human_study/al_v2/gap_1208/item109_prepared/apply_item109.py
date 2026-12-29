"""Prepared change of pending item 109, option A (the PI's blanket answer of 2026-12-29): NOT applied to the live tree.
It is applied on the read day of the 24-cycle study, after both lanes printed CYC24 LANE DONE and before the one read, together with the
dated amendment 4 of the registration (text: amendment4_draft.md in this folder) and one layer-B audit pass that reads the change.
usage: python3 apply_item109.py <evo root> <platform root> [--check]      --check: only say whether every anchor is found exactly once
It changes two files: <evo>/ops/cyc24_read.py and <platform>/tests/property/test_x22_cyc24_rules.py. Every replacement wants its anchor exactly
once; if one is not found, nothing is written. Running it twice is refused (the first anchor is gone after the first run).

NOTES (2026-12-30)
Prepared change of pending item 109, option A (PI 2026-12-29 「都依照建議」, blanket answer; record: human_study/DECISIONS.md 2026-12-29 23:59).
NOT applied. Made on 2026-12-30 while no leg of the 24-cycle study was cut and no file was absent (check before the read: absent 0).

Files here
  apply_item109.py        applies the change to <evo>/ops/cyc24_read.py and <platform>/tests/property/test_x22_cyc24_rules.py (anchors wanted once;
                          --check writes nothing). Tried on a copied tree on 2026-12-30: test_x22 223 passed, 8 skipped (143 passed before the
                          change in the same copy; 17 fail when the new line is taken out); test_x26 14 passed; the read program's --test OK.
                          The patched file list on the REAL folders (read-only, 2026-12-30 00:2x): five started legs, 7 files each, absent 0.
  cyc24_read_item109.diff the resulting diff of ops/cyc24_read.py (see the file), for the reader.
  amendment4_draft.md     the text of the dated amendment 4 of results/method/e10/CYC24_PREREGISTRATION.md (the date is put in on the day).

Steps on the read day, in this order (the read-day rule of RESUME_CHECKPOINT.md):
  1. both lane logs hold CYC24 LANE DONE; no leg is still to run (the lane calls ops/cyc24_read.py before and after every leg: no edit before that).
  2. python3 apply_item109.py <evo> <platform> --check, then without --check; append amendment4_draft.md (dated) to the registration;
     python3 -u tests/property/run.py tests/property/test_x22_cyc24_rules.py and test_x26_cyc24_preread.py; python3 ops/cyc24_read.py --test.
  3. commit both repositories by explicit paths; DECISIONS.md entry.
  4. ONE layer-B audit pass that reads this change (amendment 3 of the registration asks for it) and ops/cyc24_preread.py.
  5. python3 ops/cyc24_preread.py prints PREREAD OK the same day; then the one read; then CYC24_CONCLUSION_AUDIT.md and postflight --check.

Rule detail fixed on 2026-12-30 (absent 0 that day): an absent file is a read error of the design (never a pass, never 未定) and the leg is STILL
read. A computed peak over the limit keeps its fail only where the mechanism check still holds and the peak can still be read: a leg with an
end record whose absent file is the stderr log, the FEBio log or the start file (three cells of table (1c) of the draft amendment; every other
cell is no answer). The first draft of this change raised an error before the
peaks were read; for a leg WITH an end record (its mechanism checks come from the record) that would have turned "over the limit" into "no
answer". Shown with the real mechanism function on links to the real leg p110 S1, files hidden in turn: with the end record, stderr log or
FEBio log gone -> mechanism ok; launch record gone -> not ok; without the end record, stderr log or FEBio log gone -> not ok.
What the tests do not show: in the stand-in case folder of test_x22 the mechanism check is a stand-in (mech=False stands for what the real
function gives for a leg without an end record that lost one of those files).
Not covered by the rule text: a deleted start mark (started_at_<leg>). The read program then does not see the leg at all. The check before the
read catches it from the lane log's start line and cannot be acknowledged.
"""
import sys, os
evo, plat = sys.argv[1], sys.argv[2]; check = '--check' in sys.argv[3:]
EDITS = {
 os.path.join(evo, 'ops/cyc24_read.py'): [
  # 1. the list of files a started leg must have left (rule text fixed on 2026-12-28 06:49, pending item 109)
  ('''def largest_any_state(wd, src, t_from):''',
   '''def leg_files(cd, leg):
    """amendment 4 (pending item 109, option A; rule text fixed on 2026-12-28, before any leg was cut): the files a STARTED leg that is not the
    gated leg of its segment must have left: its launch record, its stderr log, its FEBio log, the file it started from, its three node logs."""
    L = ((jload(os.path.join(cd, 'relay_legs.json')) or {}).get('legs') or {}).get(leg) or {}; wd = os.path.join(cd, 'w_' + leg)
    return [os.path.join(cd, 'launch_%s.json' % leg), os.path.join(cd, 'stderr_%s.log' % leg), os.path.join(wd, 'case.log'),
            os.path.normpath(os.path.join(wd, L.get('archive') or 'no archive recorded'))] + [os.path.join(wd, g) for g in LOGS]


def absent_leg_files(cd, leg):
    """amendment 4: the files of leg_files() that are not there (paths relative to the case folder). One absent file is a read error of the
    design: 'the leg computed nothing' and 'its folder was emptied afterwards' cannot be told apart, so the design is never a pass (and never 未定).
    What the leg computed is still read. A computed peak over the limit keeps its fail (超過位移限值（下界）) only where the mechanism check of
    amendment 2 still holds and the peak can still be read: a leg with an end record whose absent file is the stderr log, the FEBio log or the
    start file. In every other case the design is 沒有答案 (table (1c) of amendment 4)."""
    return [os.path.relpath(f, cd) for f in leg_files(cd, leg) if not os.path.isfile(f)]


def largest_any_state(wd, src, t_from):'''),
  # 2. the read of every started leg that is not the gated leg of its segment
  ('''            try:
                m = leg_mechanism(p, l, root); o.update(mechanism_ok=m['ok'], mechanism_checks=m['checks'], rotation=m['rotation'])
                cut = os.path.join(cd, 'w_' + l)''',
   '''            gone = absent_leg_files(cd, l)                   # amendment 4: an absent file is a read error (never a pass); what the leg computed is still read below (a computed fail stays only where the mechanism check still holds: table (1c) of amendment 4)
            if gone: o['absent_files'] = gone; errors.append('%s: amendment 4: a started leg with %d absent file(s) (%s)' % (l, len(gone), ', '.join(gone)))
            try:
                m = leg_mechanism(p, l, root); o.update(mechanism_ok=m['ok'], mechanism_checks=m['checks'], rotation=m['rotation'])
                cut = os.path.join(cd, 'w_' + l)'''),
  ('''                have = [g for g in LOGS if os.path.isfile(os.path.join(cut, g)) and os.path.getsize(os.path.join(cut, g)) > 0]
                if not have: o['note'] = 'the leg left no log with a state: it computed nothing that can be read'; continue''',
   '''                have = [g for g in LOGS if os.path.isfile(os.path.join(cut, g)) and os.path.getsize(os.path.join(cut, g)) > 0]
                if not have: o['note'] = 'the leg left no log with a state: it computed nothing that can be read' + ('; node logs are absent: listed as a read error (amendment 4)' if gone else ''); continue'''),
 ],
 os.path.join(plat, 'tests/property/test_x22_cyc24_rules.py'): [
  # 3. the stand-in case folder gets the files amendment 4 asks for; `gone` names the ones a route takes away
  ('''def leg(k, peaks=None, record='normal', marker=None, gate=True, mech=True, logs=True, started=True, raises=False):''',
   '''def leg(k, peaks=None, record='normal', marker=None, gate=True, mech=True, logs=True, started=True, raises=False, gone=()):
    # gone (amendment 4): files of the leg that are taken away after it was made: 'launch', 'stderr', 'case.log', 'archive', or the name of a node log'''),
  ('''    return dict(k=k, peaks=seg_peaks(k) if peaks is None else peaks, record=record, marker=marker, gate=gate, mech=mech, logs=logs, started=started, raises=raises)''',
   '''    return dict(k=k, peaks=seg_peaks(k) if peaks is None else peaks, record=record, marker=marker, gate=gate, mech=mech, logs=logs, started=started, raises=raises, gone=tuple(gone))'''),
  ('''        if d['started']: open(os.path.join(cd, 'started_at_' + l), 'w').write('0')''',
   '''        if d['started']: open(os.path.join(cd, 'started_at_' + l), 'w').write('0')
        # amendment 4: the launch record, the stderr log, the FEBio log and the file the leg started from (named in relay_legs.json)
        names = {'launch': os.path.join(cd, 'launch_%s.json' % l), 'stderr': os.path.join(cd, 'stderr_%s.log' % l), 'case.log': os.path.join(cd, 'w_' + l, 'case.log'), 'archive': os.path.join(cd, 'start_%s.dmp' % l)}
        for f in names.values(): open(f, 'w').write('x')
        for g in d.get('gone', ()): os.remove(names[g] if g in names else os.path.join(cd, 'w_' + l, g))'''),
  ('''    for t in ('storedA', 'storedB'): json.dump(dict(_tag=t), open(os.path.join(str(tmp), t + '.json'), 'w'))''',
   '''    json.dump(dict(legs={l: dict(archive='../start_%s.dmp' % l) for l in legs}), open(os.path.join(cd, 'relay_legs.json'), 'w'))
    for t in ('storedA', 'storedB'): json.dump(dict(_tag=t), open(os.path.join(str(tmp), t + '.json'), 'w'))'''),
  ('''        if legs[l]['record'] != 'normal' and legs[l]['logs'] is True and not legs[l]['raises']: assert r['_made']['read_partial_' + l]['drop_last'] == [l]''',
   '''        if legs[l].get('gone'): assert o.get('absent_files') and any(e.startswith(l + ': amendment 4') for e in r['read_errors'])      # an absent file is always a read error
        if legs[l]['record'] != 'normal' and legs[l]['logs'] is True and not legs[l]['raises'] and not any(g in R.LOGS for g in legs[l].get('gone', ())): assert r['_made']['read_partial_' + l]['drop_last'] == [l]'''),
  ('''    'a stopped start that left no logs, complete':        (dict(S1=leg(1), S2=leg(2, logs=False, **OUT), S2b=leg(2), S3=leg(3)), R.PASS, [], ['S2']),''',
   '''    'a stopped start that left no logs, complete':        (dict(S1=leg(1), S2=leg(2, logs=False, **OUT), S2b=leg(2), S3=leg(3)), R.NOANS, [], ['S2']),      # amendment 4: absent logs are never a pass
    # amendment 4. mech=False stands for what the real mechanism check gives when a leg WITHOUT an end record has lost its launch record, stderr log, FEBio log or start file
    'amendment 4: cut leg over the limit, launch record gone':     (dict(S1=leg(1), S2=leg(2, seg_peaks(2, upto=3, c10e=2.10), mech=False, gone=('launch',), **CUT), S2b=leg(2), S3=leg(3)), R.NOANS, [], ['S2']),
    'amendment 4: cut leg over the limit, stderr log gone':        (dict(S1=leg(1), S2=leg(2, seg_peaks(2, upto=3, c10e=2.10), mech=False, gone=('stderr',), **CUT), S2b=leg(2), S3=leg(3)), R.NOANS, [], ['S2']),
    'amendment 4: cut leg over the limit, FEBio log gone':         (dict(S1=leg(1), S2=leg(2, seg_peaks(2, upto=3, c10e=2.10), mech=False, gone=('case.log',), **CUT), S2b=leg(2), S3=leg(3)), R.NOANS, [], ['S2']),
    'amendment 4: cut leg over the limit, start file gone':        (dict(S1=leg(1), S2=leg(2, seg_peaks(2, upto=3, c10e=2.10), mech=False, gone=('archive',), **CUT), S2b=leg(2), S3=leg(3)), R.NOANS, [], ['S2']),
    'amendment 4: cut leg over the limit, one node log gone':      (dict(S1=leg(1), S2=leg(2, seg_peaks(2, upto=3, c10e=2.10), gone=(R.LOGS[1],), **CUT), S2b=leg(2), S3=leg(3)), R.NOANS, [], ['S2']),
    # a leg WITH an end record takes its mechanism checks from the record: with the stderr log, the FEBio log or the start file gone its computed peak over
    # the limit keeps the fail (three cells); with the launch record or a node log gone the design is no answer (routes below)
    'amendment 4: ended leg over the limit, stderr log gone':      (dict(S1=leg(1), S2=leg(2, seg_peaks(2, upto=4, c10e=1.2), record='killed', gate=False, gone=('stderr',))), R.FAIL_LB, [1.2], []),
    'amendment 4: cut leg over the limit, cage node log gone':     (dict(S1=leg(1), S2=leg(2, seg_peaks(2, upto=3, c10e=2.10), gone=(R.LOGS[0],), **CUT), S2b=leg(2), S3=leg(3)), R.NOANS, [], ['S2']),
    'amendment 4: cut leg over the limit, C3 rotation log gone':   (dict(S1=leg(1), S2=leg(2, seg_peaks(2, upto=3, c10e=2.10), mech=False, gone=(R.LOGS[2],), **CUT), S2b=leg(2), S3=leg(3)), R.NOANS, [], ['S2']),
    'amendment 4: ended leg over the limit, FEBio log gone':        (dict(S1=leg(1), S2=leg(2, seg_peaks(2, upto=4, c10e=1.2), record='killed', gate=False, gone=('case.log',))), R.FAIL_LB, [1.2], []),
    'amendment 4: ended leg over the limit, start file gone':       (dict(S1=leg(1), S2=leg(2, seg_peaks(2, upto=4, c10e=1.2), record='killed', gate=False, gone=('archive',))), R.FAIL_LB, [1.2], []),
    # with an end record the real mechanism check is False when the launch record or the C3 rotation log is gone (real leg p110 S1, 2026-12-30): the leg does not count
    'amendment 4: ended leg over the limit, launch record gone':    (dict(S1=leg(1), S2=leg(2, seg_peaks(2, upto=4, c10e=1.2), record='killed', gate=False, mech=False, gone=('launch',))), R.NOANS, [], ['S2']),
    'amendment 4: ended leg over the limit, C3 rotation log gone':  (dict(S1=leg(1), S2=leg(2, seg_peaks(2, upto=4, c10e=1.2), record='killed', gate=False, mech=False, gone=(R.LOGS[2],))), R.NOANS, [], ['S2']),
    'amendment 4: ended leg over the limit, cage node log gone':    (dict(S1=leg(1), S2=leg(2, seg_peaks(2, upto=4, c10e=1.2), record='killed', gate=False, gone=(R.LOGS[0],))), R.NOANS, [], ['S2']),
    'amendment 4: ended leg over the limit, endplate node log gone': (dict(S1=leg(1), S2=leg(2, seg_peaks(2, upto=4, c10e=1.2), record='killed', gate=False, gone=(R.LOGS[1],))), R.NOANS, [], ['S2']),
    'amendment 4: ended leg under the band, stderr log gone':      (dict(S1=leg(1), S2=leg(2, seg_peaks(2, upto=4), record='killed', gate=False, gone=('stderr',))), R.NOANS, [0.6], []),
    'amendment 4: stopped start under the band, a file gone':      (dict(S1=leg(1), S2=leg(2, seg_peaks(2, upto=3), gone=('archive',), **OUT), S2b=leg(2), S3=leg(3)), R.NOANS, [0.6], []),'''),
 ],
}
plan = {}
for f, eds in EDITS.items():
    s = open(f, encoding='utf-8').read()
    for a, b in eds:
        n = s.count(a)
        if n != 1: sys.exit('anchor found %d times in %s (wanted once), nothing written:\n%s' % (n, f, a[:160]))
        s = s.replace(a, b)
    plan[f] = s
if check: print('every anchor found once; nothing written'); sys.exit(0)
for f, s in plan.items(): open(f, 'w', encoding='utf-8').write(s)
print('applied to', *plan)
