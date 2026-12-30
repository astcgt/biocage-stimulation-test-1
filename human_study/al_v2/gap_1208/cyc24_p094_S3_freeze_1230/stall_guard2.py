#!/usr/bin/env python3
"""Second form of the narrow guard for ONE solver process (2026-12-30 15:1x, main line; an own choice, see DECISIONS).
The first form (stall_guard.py) looked at the process state D. The freeze turned out to let processes through for a moment now and then, so the
state alone is not a safe sign. This form looks at the CPU time of the process: a solver that computes uses several cores; a solver that waits in
the GPU driver uses almost none.
Rule: while the process <pid> (a febio4 of this account in folder <key>) used less than LOW cores on average over the last WINDOW seconds, the
stall clock of that one folder in the watchdog's record is set to "now" about every EVERY seconds, shortly after a watchdog cycle. The guard ends
by itself when the process is gone, when its folder is another one, or when it used HIGH cores or more on average over a full WINDOW: it computes
again and the watchdog's 45-minute rule applies as written. Between LOW and HIGH the guard only looks. No program and no other entry is changed.
usage: stall_guard2.py <pid> <key> <record file> <log> [--look S] [--every S] [--window S] [--low C] [--high C] [--ticks-file F (walk only)]
"""
import os, sys, json, time
pid, key, rec, logf = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
opt = dict(zip(sys.argv[5::2], sys.argv[6::2])); LOOK = float(opt.get('--look', 30)); EVERY = float(opt.get('--every', 600))
WINDOW = float(opt.get('--window', 300)); LOW = float(opt.get('--low', 0.2)); HIGH = float(opt.get('--high', 1.0)); fake = opt.get('--ticks-file')
HZ = os.sysconf('SC_CLK_TCK')
def log(m):
    with open(logf, 'a') as fh: fh.write(time.strftime('%F %T ') + m + '\n')
def cpu_s():
    if fake:
        try: return float(open(fake).read().strip())
        except (OSError, ValueError): return None
    try:
        if os.readlink(f'/proc/{pid}/cwd') != key or open(f'/proc/{pid}/comm').read().strip() != 'febio4': return None
        f = open(f'/proc/{pid}/stat').read().rsplit(')', 1)[1].split(); return (int(f[11]) + int(f[12])) / HZ
    except (OSError, ValueError, IndexError): return None
log(f'guard (CPU-time form) for pid {pid}, folder {key} (guard pid {os.getpid()}); low {LOW} cores, high {HIGH} cores, window {WINDOW:.0f} s'); hist = []
while True:
    c = cpu_s(); now = time.time()
    if c is None: log('the process is gone (or its folder is another one): guard ended'); break
    hist.append((now, c)); hist = [h for h in hist if now - h[0] <= WINDOW + LOOK]
    t0, c0 = hist[0]; span = now - t0; rate = (c - c0) / span if span > 0 else 0.0
    if span >= WINDOW and rate >= HIGH:
        log(f'{rate:.2f} cores on average over {span:.0f} s: the solver computes again; guard ended, the watchdog rule applies again'); break
    if rate < LOW:
        try:
            age = now - os.path.getmtime(rec); d = json.load(open(rec)); h = d.get(key)
        except (OSError, ValueError): time.sleep(5); continue
        if h and now - h['since'] > EVERY and 5 <= age <= 200:      # shortly after a watchdog cycle, so the next cycle reads this value
            old = h['since']; h['since'] = now; tmp = rec + '.guard_tmp'
            with open(tmp, 'w') as fh: json.dump(d, fh)
            os.replace(tmp, rec); log(f"{rate:.3f} cores over {span:.0f} s (CPU time {c:.0f} s): stall clock of this folder set from {time.strftime('%T', time.localtime(old))} to now (t {h['t']} unchanged)")
    time.sleep(LOOK)
