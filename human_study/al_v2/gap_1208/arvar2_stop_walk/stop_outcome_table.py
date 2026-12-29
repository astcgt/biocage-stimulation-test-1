import os, sys, itertools
sys.path.insert(0, 'tests/property'); from _harness import E, extract
mr = extract(os.path.join(E, 'ops', 'muramp_read.py'), ['crossing'])
rd = extract(os.path.join(E, 'ops', 'arvar_read.py'), ['DRIFT', 'ANSWERED', 'insertion_state', 'window_outcome'], inject=dict(crossing=mr.crossing))
I = dict(started=True, end_record=True, reached=True, error_end=False)
seen = {}
for rowkind, drift, endrec, drops, stick, imark in itertools.product(('none', 'before_hold', 'after_hold_onset', 'after_hold_no_onset', 'running'), (0.0, 0.5, None), (True, False), (0, 2), (True, False), (False, True)):
    if rowkind == 'none': row = None
    else:
        row = dict(ended='STOPPED' if endrec else 'running or not started', watchdog=False, hold_reached=rowkind.startswith('after'), theta_drift_rad=drift, theta_target_rad=1.0, mu_end=0.1,
                   mu_onset=0.2 if rowkind == 'after_hold_onset' else None)
        row['status'] = 'running' if not endrec else ('not_computable_ramp' if not row['hold_reached'] else ('onset' if row['mu_onset'] is not None else 'stopped_unresolved'))
        if rowkind == 'running' and endrec: continue
    win = dict(started=True, end_record=endrec, time_cap=False, interrupted_mark=imark, drops=drops, stick_memory=stick)
    o = rd.window_outcome(row, I, win); seen.setdefault((o['outcome'], o['kind']), []).append((rowkind, drift, endrec, drops, stick, imark))
for k in sorted(seen): print(k, len(seen[k]), 'e.g.', seen[k][0])
print('not_computable reached:', any(k[0] == 'not_computable' for k in seen))
