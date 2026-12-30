#!/usr/bin/env python3
"""Narrow guard for ONE frozen solver process (2026-12-30, main line; an own choice, see DECISIONS).
While the process <pid> (a febio4 of this account whose working folder is <key>) is in the uninterruptible state D, the stall clock of that
one folder in the watchdog's record (human_study/watchdog_stall.json) is set to "now" about every 10 minutes, just after a watchdog cycle.
Reason: the watchdog stops a run with no progress in 45 minutes; a process in state D cannot take the signal, so the signal would wait and
end the solver at the moment the freeze ends. The guard changes no program and no other entry. It ends by itself when the process is gone,
when its folder is another one, or when it is not in state D on two looks in a row; the watchdog's rule then applies again as written.
usage: stall_guard.py <pid> <key> <record file> <log> [--look S] [--every S] [--state-file F (walk on stand-ins only)]
"""
import os, sys, json, time
pid, key, rec, logf = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
opt = dict(zip(sys.argv[5::2], sys.argv[6::2])); LOOK = float(opt.get('--look', 30)); EVERY = float(opt.get('--every', 600)); fake = opt.get('--state-file')
def log(m):
    with open(logf, 'a') as fh: fh.write(time.strftime('%F %T ') + m + '\n')
def state():
    if fake:
        try: return open(fake).read().strip() or None
        except OSError: return None
    try:
        if os.readlink(f'/proc/{pid}/cwd') != key or open(f'/proc/{pid}/comm').read().strip() != 'febio4': return None
        return open(f'/proc/{pid}/stat').read().rsplit(')', 1)[1].split()[0]
    except OSError: return None
log(f'guard for pid {pid}, folder {key} (guard pid {os.getpid()})'); notd = 0
while True:
    s = state()
    if s is None: log('the process is gone (or its folder is another one): guard ended'); break
    if s != 'D':
        notd += 1
        if notd >= 2: log(f'state {s} on two looks: the process is not frozen; guard ended, the watchdog rule applies again'); break
        time.sleep(LOOK); continue
    notd = 0
    try:
        age = time.time() - os.path.getmtime(rec); d = json.load(open(rec)); h = d.get(key)
    except (OSError, ValueError): time.sleep(5); continue
    # write only shortly after a watchdog cycle (file 5 to 200 s old), so the next cycle reads this value
    if h and time.time() - h['since'] > EVERY and 5 <= age <= 200:
        old = h['since']; h['since'] = time.time(); tmp = rec + '.guard_tmp'
        with open(tmp, 'w') as fh: json.dump(d, fh)
        os.replace(tmp, rec); log(f"state D: stall clock of this folder set from {time.strftime('%T', time.localtime(old))} to now (t {h['t']} unchanged)")
    time.sleep(LOOK)
