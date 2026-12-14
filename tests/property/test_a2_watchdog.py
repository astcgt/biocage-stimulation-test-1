"""Watchdog of the unattended pipeline (scripts/5_compute/h23_watchdog.py: requeue_failed, stop_stalled, load_json, dump_json,
ensure_daemons).

Fixed errors behind these properties:
  FE-139  runs that no longer advanced held memory slots for hours: no stall detection;
  FE-144  jobs killed by the memory cap were never re-queued, because the wrapper had exit code 0;
  FE-160  a state file truncated to 0 bytes by the full disk crashed the watchdog in every cycle;
  FE-161  after the state file was restored, jobs of superseded sets were re-queued (fix: their retry counts were set to the maximum);
  FE-175  the watchdog restarted the active-learning loop 2060 times after the loop had ended on purpose.
The production functions are taken with `extract()` and bound to a temporary project tree. Everything that would act outside the
test is a stand-in: the process list, the kill and tmux commands (recorded, never executed) and the clock.
"""
import glob, json, os, subprocess, tempfile, time, types
import pytest
from hypothesis import assume, given, settings, strategies as st
from _harness import P, extract_source, load_module, assert_catches

H23 = os.path.join(P, 'scripts', '5_compute', 'h23_watchdog.py'); H23_SRC = open(H23, encoding='utf-8').read()
h06 = load_module(os.path.join(P, 'scripts', '5_compute', 'h06_run_cpu_batch.py'))
NAMES = ['MAX_RETRY', 'DAEMONS', 'STALL_MIN', 'STALL_DT', 'log', 'load_json', 'dump_json', 'ensure_daemons', 'terminated', 'requeue_failed', 'stop_stalled']
CONST = extract_source(H23_SRC, ['MAX_RETRY', 'DAEMONS', 'STALL_MIN', 'STALL_DT'], filename=H23)
MAX_RETRY, STALL_S, STALL_DT, CYCLE = CONST.MAX_RETRY, CONST.STALL_MIN * 60, CONST.STALL_DT, 300
WATCHED = ('al_', 'physv3_', 'physfix_', 'physrot', 'val_')          # job sets the watchdog re-queues (module docstring)
END = {'normal': ' N O R M A L   T E R M I N A T I O N\n', 'error': ' E R R O R   T E R M I N A T I O N\n'}


def reverted(old, new):
    """Production source with one expression put back to the original mistake."""
    assert H23_SRC.count(old) == 1, f'the production text this twin reverts has changed: {old!r}'
    return H23_SRC.replace(old, new)


class Recorder:
    """subprocess stand-in: answers the process list from a table, records kill / tmux commands, executes nothing."""
    def __init__(self): self.calls, self.pids = [], {}                   # pids: {pid text: working directory of a 'running FEBio'}
    def run(self, cmd, **kw):
        cmd = list(cmd); self.calls.append(cmd)
        if cmd[0] == 'pgrep' and '-f' not in cmd: return types.SimpleNamespace(stdout=' '.join(self.pids), returncode=0)
        if cmd[0] in ('kill', 'tmux'): return types.SimpleNamespace(stdout='', returncode=0)
        raise AssertionError(f'unexpected command {cmd}')
    def __getattr__(self, name): raise AssertionError(f'subprocess.{name} was used by the code under test')


class Watch:
    """The production watchdog functions bound to a temporary project tree."""
    def __init__(self, root, src=H23_SRC, replace=None):
        p = self.p = os.path.realpath(tempfile.mkdtemp(dir=root)); hs = os.path.join(p, 'human_study'); self.q = os.path.join(hs, 'queue')
        for d in ('running', 'done'): os.makedirs(os.path.join(self.q, d))
        self.sp, self.now, self.up = Recorder(), 1.7e9, set()
        inj = dict(P=p, Q=self.q, LOG=os.path.join(hs, 'watchdog.log'), RETRY=os.path.join(hs, 'watchdog_retries.json'),
                   STALL=os.path.join(hs, 'watchdog_stall.json'), alive=lambda pattern: pattern in self.up)
        self.ns = ns = extract_source(src, NAMES, inject=inj, filename=H23)._ns; ns.update(inj)
        w = self
        class OsView:                                            # os module; only the cwd link of a 'process' comes from the table
            def readlink(self, path):
                pid = path.split('/')[2]
                if pid not in w.sp.pids: raise FileNotFoundError(path)
                return w.sp.pids[pid]
            def __getattr__(self, name): return getattr(os, name)
        class TimeView:
            def time(self): return w.now
            def __getattr__(self, name): return getattr(time, name)
        ns.update(subprocess=self.sp, os=OsView(), time=TimeView())
        assert ns['P'] == p and ns['RETRY'].startswith(p) and ns['STALL'].startswith(p) and ns['LOG'].startswith(p)
        if replace: replace(ns)


# ---- scenarios ----------------------------------------------------------------------------------------------------------------------
def requeue(root, jobs, state, src=H23_SRC, replace=None):
    """One requeue_failed() on a generated queue history.
    jobs: [dict(name, exits=[exit codes in scheduler.log, last counts], ended=None|'case'|'copy' (termination line in the case dir or
    its _gpu copy), busy=None|'queued'|'running', tries=count in the retry state, archived=job file in queue/done)];
    state: retry-state file 'valid' | 'empty' (0 bytes) | 'cut' (truncated) | 'absent'.  -> (re-queued names, retry counts afterwards)"""
    w = Watch(root, src, replace); hs = os.path.join(w.p, 'human_study')
    with open(os.path.join(hs, 'scheduler.log'), 'w') as f:
        f.write('10-25 12:00:00 scheduler start\n')
        for j in jobs:
            for ex in j['exits']: f.write(f'10-25 12:01:00 launch {j["name"]} on CPU (8 cores)\n10-25 12:05:00 finished {j["name"]} exit={ex}\n')
    for j in jobs:
        cd = os.path.join(w.p, 'cases', j['name']); os.makedirs(cd); os.makedirs(cd + '_gpu1'); spec = json.dumps(dict(case_dir=cd, cores=8))
        open(os.path.join(cd, 'case.log'), 'w').write('beginning time step 4 : 0.4\n' + (END['error'] if j['ended'] == 'case' else ''))
        if j['ended'] == 'copy': open(os.path.join(cd + '_gpu1', 'case.log'), 'w').write(END['normal'])
        if j['archived']: open(os.path.join(w.q, 'done', f'120500_{j["name"]}.job'), 'w').write(spec)
        if j['busy']: open(os.path.join(w.q, *(['running'] if j['busy'] == 'running' else []), j['name'] + '.job'), 'w').write('"already there"')
    text = json.dumps({j['name']: j['tries'] for j in jobs if j['tries'] is not None})
    if state != 'absent': open(w.ns['RETRY'], 'w').write(dict(valid=text, empty='', cut=text[:max(1, len(text) // 2)])[state])
    w.ns['requeue_failed']()
    again = {j['name'] for j in jobs if j['busy'] != 'queued' and os.path.exists(os.path.join(w.q, j['name'] + '.job'))}
    assert all(open(os.path.join(w.q, j['name'] + '.job')).read() == '"already there"' for j in jobs if j['busy'] == 'queued')
    return again, json.load(open(w.ns['RETRY']))


def stall_watch(root, runs, src=H23_SRC, replace=None, wipe_state_at=None):
    """runs: [[simulated-time increment per 5-min cycle]] (a shorter list stands still afterwards). Every cycle each live run logs its
    new time, then stop_stalled() runs.
    -> [dict(t=[logged time per cycle], stopped=cycle index or None, closed=log ends with a termination line, resumed=...)]"""
    w = Watch(root, src, replace); out = []; n = max(len(r) for r in runs)
    for k, incs in enumerate(r + [0.0] * (n - len(r)) for r in runs):
        d = os.path.join(w.p, 'cases', f'p{k:03d}'); os.makedirs(d); open(os.path.join(d, 'case.dmp'), 'w').write('x')
        open(os.path.join(d, 'case.log'), 'w').write(' FEBio\n'); w.sp.pids[str(7000 + k)] = d; out.append(dict(dir=d, t=[], stopped=None, incs=incs, now=1.0))
    for c in range(n):
        w.now = 1.7e9 + CYCLE * c
        for k, r in enumerate(out):
            if r['stopped'] is None:
                r['now'] = float(repr(round(r['now'] + r['incs'][c], 6))); r['t'].append(r['now'])
                open(os.path.join(r['dir'], 'case.log'), 'a').write(f'===== beginning time step {c + 1} : {r["now"]!r} =====\n')
        if c == wipe_state_at: open(w.ns['STALL'], 'w').close()                          # 0 bytes, as after a full disk
        n0 = len(w.sp.calls); w.ns['stop_stalled']()
        for cmd in w.sp.calls[n0:]:
            if cmd[0] == 'kill': out[int(cmd[1]) - 7000]['stopped'] = c; del w.sp.pids[cmd[1]]
        json.load(open(w.ns['STALL']))                                                    # the state file is valid JSON after every cycle
    for r in out:
        r['closed'] = 'E R R O R   T E R M I N A T I O N' in open(os.path.join(r['dir'], 'case.log')).read()[-400:]
        r['resumed'] = h06.febio_args(r['dir'], 'case.feb')[1]                            # would the runner restart it from its checkpoint?
    return out


def ensure(root, daemons, src=H23_SRC):
    """daemons: [dict(up=process alive, done=daemon has a done marker, marker=marker file exists)] -> indices of the daemons restarted."""
    w = Watch(root, src); table = []; os.makedirs(os.path.join(w.p, 'human_study/al'))
    for k, d in enumerate(daemons):
        done = f'human_study/al/loop{k}.done' if d['done'] else None; table.append((f'sess{k}', f'daemon{k}.py', f'python daemon{k}.py', done))
        if d['up']: w.up.add(f'daemon{k}.py')
        if d['marker']: open(os.path.join(w.p, f'human_study/al/loop{k}.done'), 'w').close()
    w.ns['DAEMONS'] = table; w.ns['ensure_daemons']()
    return sorted(int(c[c.index('-s') + 1][4:]) for c in w.sp.calls if c[:2] == ['tmux', 'new-session'])


# ---- the properties, written once -------------------------------------------------------------------------------------------------
def must_requeue(j, state):
    """Rule (module docstring; decision 2026-10-25): a watched job that left the queue without a FEBio termination line, is not
    queued or running again, has its archived job file and fewer than MAX_RETRY tries is re-queued - whatever its exit code,
    except exit 0 of the first-generation al_ jobs. Counts start from empty when there is no state file. A state file that is there
    but unreadable has lost the limits: nothing is re-queued (2026-12-08, FE-161)."""
    if state in ('empty', 'cut'): return False
    n = j['name']; tries = (j['tries'] or 0) if state == 'valid' else 0
    old_al_ok = n.startswith('al_') and not n.startswith('al_v2') and j['exits'][-1] == '0'
    return n.startswith(WATCHED) and not old_al_ok and not j['ended'] and not j['busy'] and j['archived'] and tries < MAX_RETRY


def prop_requeue_by_termination_line(requeue_impl, root, jobs, state):
    try: again, tries = requeue_impl(root, jobs, state)
    except AssertionError: raise
    except Exception as ex: raise AssertionError(f'the watchdog cycle raised {ex!r} (retry state file: {state})')
    for j in jobs:
        n = j['name']
        if j['ended']: assert n not in again, f'{n}: FEBio terminated ({j["ended"]} log), but the job was re-queued (exit {j["exits"][-1]})'
        assert (n in again) == must_requeue(j, state), f'{n} exits {j["exits"]} tries {j["tries"]} busy {j["busy"]} ended {j["ended"]}: re-queued {n in again}'
        if n in again: assert tries[n] == ((j['tries'] or 0) if state == 'valid' else 0) + 1, f'{n}: retry count {tries.get(n)} after a re-queue'
        if state == 'valid' and (j['tries'] or 0) >= MAX_RETRY: assert n not in again, f'{n}: re-queued past the retry limit'


def prop_capped_job_stays_out(requeue_impl, root, state):
    """A job of a superseded set (retry count set to the maximum, decision 2026-10-31) is not re-queued, whatever happens to the state file."""
    job = dict(name='physrotS_p033', exits=['1'], ended=None, busy=None, tries=MAX_RETRY, archived=True)
    again, _ = requeue_impl(root, [job], state)
    assert not again, f'superseded job re-queued with a retry-state file that is {state}'


def prop_stall_rule(watch, root, runs):
    """Stopped only after more than 45 min without an advance of more than STALL_DT; a run without any advance for more than 45 min
    is stopped; the log of a stopped run is closed with a termination line, so the runner does not restart it."""
    for k, r in enumerate(watch(root, runs)):
        t, s = r['t'], r['stopped']; span = lambda j, c: (c - j) * CYCLE > STALL_S
        if s is not None:
            assert any(span(j, s) and all(t[i] <= t[j] + STALL_DT for i in range(j, s + 1)) for j in range(s)), \
                f'run {k} stopped in cycle {s} although it advanced more than {STALL_DT} within every 45 min: {t[:s + 1]}'
        for j in range(len(t)):
            for c in range(j + 1, len(t)):
                if span(j, c) and max(t[j:c + 1]) <= t[j]:
                    assert s is not None and s <= c, f'run {k}: no advance from cycle {j} to {c} ({(c - j) * CYCLE // 60} min) and not stopped'
        assert r['closed'] == (s is not None), f'run {k}: stopped {s}, termination line in the log {r["closed"]}'
        if s is not None: assert not r['resumed'], f'run {k} was stopped as stalled but the runner would resume it from its checkpoint'


def prop_done_marker_stops_restarts(ensure_impl, root, daemons):
    want = [k for k, d in enumerate(daemons) if not d['up'] and not (d['done'] and d['marker'])]
    assert ensure_impl(root, daemons) == want, f'restarted {ensure_impl(root, daemons)}, must restart {want}: {daemons}'


def prop_state_load_tolerates_any_content(load, path, content, default):
    if content is not None: open(path, 'wb').write(content)
    try: got = load(path, default)
    except Exception as ex: raise AssertionError(f'loading a state file of {None if content is None else len(content)} bytes raised {ex!r}')
    try: want = json.loads(content.decode())
    except (ValueError, AttributeError): want = default
    assert got == want, f'state file content {content!r} loaded as {got!r}'


def prop_state_write_is_atomic(dump, path, old, new):
    """A write that fails half-way (a value that cannot be written, like a full disk) leaves the previous state readable."""
    dump(path, old)
    try: dump(path, dict(new, zz_last=object()))
    except TypeError: pass
    try: kept = json.load(open(path))
    except ValueError: raise AssertionError('a failed write left a truncated state file')
    assert kept == old, f'a failed write changed the state file: {kept}'
    dump(path, new); assert json.load(open(path)) == new and os.listdir(os.path.dirname(path)) == [os.path.basename(path)], 'temporary file left behind'


# ---- buggy twins: the original mistakes --------------------------------------------------------------------------------------------
EXIT0_OLD = "(ex == '0' and name.startswith('al_') and not name.startswith('al_v2'))"
def twin_exit_code_decides(root, jobs, state): return requeue(root, jobs, state, src=reverted(EXIT0_OLD, "ex == '0'"))           # before 2026-10-25
def old_load(path, default): return json.load(open(path)) if os.path.exists(path) else default                                    # before 2026-11-02
def old_dump(path, obj): json.dump(obj, open(path, 'w'))
def twin_state_read_in_place(root, jobs, state): return requeue(root, jobs, state, replace=lambda ns: ns.update(load_json=old_load))
def twin_lost_state_starts_empty(root, state): return requeue(root, [dict(name='physrotS_p033', exits=['1'], ended=None, busy=None, tries=MAX_RETRY, archived=True)], state,
                                                               src=reverted('        if os.path.exists(RETRY):', '        if False:'))                 # before 2026-12-08
def twin_no_retry_limit(root, jobs, state): return requeue(root, jobs, state, src=reverted(' or tries.get(name, 0) >= MAX_RETRY', ''))
def twin_no_stall_check(root, runs): return stall_watch(root, runs, replace=lambda ns: ns.update(stop_stalled=lambda: ns['dump_json'](ns['STALL'], {})))
def twin_wall_clock_only(root, runs): return stall_watch(root, runs, src=reverted("t > h['t'] + STALL_DT", 'False'))             # the age of the run, not its advance
def twin_marker_ignored(root, daemons): return ensure(root, daemons, src=reverted(' or (done and os.path.exists(os.path.join(P, done)))', ''))


# ---- strategies ---------------------------------------------------------------------------------------------------------------------
flag = st.booleans()
job = st.fixed_dictionaries(dict(kind=st.sampled_from(['al_v2_p{:03d}_iso', 'al_v2_p{:03d}_compress', 'al_p{:03d}', 'physrot2_p{:03d}', 'physrotS_p{:03d}',
                                                       'physv3_p{:03d}', 'physfix_p{:03d}', 'val_fsu{:03d}', 'meshconv_z{:03d}']),
                                 exits=st.lists(st.sampled_from(['0', '1', '?', '-9', '137']), min_size=1, max_size=2), ended=st.sampled_from([None, None, 'case', 'copy']),
                                 busy=st.sampled_from([None, None, None, 'queued', 'running']), tries=st.sampled_from([None, 0, 1, MAX_RETRY - 1, MAX_RETRY, MAX_RETRY + 1]),
                                 archived=st.sampled_from([True, True, True, False])))
steps = st.lists(st.tuples(st.sampled_from([0.0, 0.0, 0.0004, STALL_DT * 0.98, STALL_DT * 1.02, 0.05]), st.integers(1, 13)), min_size=1, max_size=4).map(
    lambda segs: [inc for inc, n in segs for _ in range(n)][:30])                        # phases of standstill, creep and progress


# ---- production code must satisfy the properties -----------------------------------------------------------------------------------
@pytest.mark.fe('FE-144')
@pytest.mark.fe('FE-160')
@pytest.mark.fe('FE-161')
@settings(max_examples=80)
@given(jobs=st.lists(job, max_size=6), state=st.sampled_from(['valid', 'valid', 'empty', 'cut', 'absent']))
def test_requeue_follows_the_termination_line_not_the_exit_code(tmp_path, jobs, state):
    prop_requeue_by_termination_line(requeue, tmp_path, [dict(j, name=j['kind'].format(k)) for k, j in enumerate(jobs)], state)


@pytest.mark.fe('FE-161')
def test_job_at_the_retry_limit_is_not_requeued(tmp_path):
    prop_capped_job_stays_out(requeue, tmp_path, 'valid')


@pytest.mark.fe('FE-161')
@pytest.mark.parametrize('state', ['empty', 'cut'])
def test_job_at_the_retry_limit_stays_out_when_the_state_file_is_lost(tmp_path, state):
    prop_capped_job_stays_out(requeue, tmp_path, state)


@pytest.mark.fe('FE-139')
@settings(max_examples=60)
@given(runs=st.lists(steps, min_size=1, max_size=3))
def test_run_is_stopped_only_and_always_after_45_min_without_advance(tmp_path, runs):
    """Up to 30 cycles of 5 min; increments of 0, far below, just below and just above the stall limit, and normal progress."""
    prop_stall_rule(stall_watch, tmp_path, runs)


@pytest.mark.fe('FE-160')
@settings(max_examples=30)
@given(runs=st.lists(steps, min_size=1, max_size=2), at=st.integers(0, 12))
def test_stall_check_survives_an_emptied_state_file(tmp_path, runs, at):
    """The cycle after a 0-byte watchdog_stall.json completes (stall clocks restart) and no run is stopped early."""
    for k, r in enumerate(stall_watch(tmp_path, runs, wipe_state_at=at)):
        t, s = r['t'], r['stopped']
        assert s is None or any((s - j) * CYCLE > STALL_S and all(t[i] <= t[j] + STALL_DT for i in range(j, s + 1)) for j in range(s)), f'run {k} stopped early'


@pytest.mark.fe('FE-160')
@given(content=st.one_of(st.none(), st.binary(max_size=40), st.sampled_from([b'', b'{', b'{"al_v2_p070_iso": 2', b'{"al_v2_p070_iso": 2}', b'\xff\xfe\x00', b'{}'])),
       default=st.sampled_from([{}, {'x': 1}]))
def test_state_file_of_any_content_loads_without_error(tmp_path, content, default):
    try: assume(content is None or isinstance(json.loads(content.decode()), dict))       # valid JSON of another type is no truncation
    except ValueError: pass
    w = Watch(tmp_path); path = os.path.join(tempfile.mkdtemp(dir=tmp_path), 'state.json')
    prop_state_load_tolerates_any_content(w.ns['load_json'], path, content, default)


@pytest.mark.fe('FE-160')
@given(old=st.dictionaries(st.text('abcp_0123', min_size=1, max_size=8), st.integers(0, 9), max_size=5),
       new=st.dictionaries(st.text('abcp_0123', min_size=1, max_size=8), st.integers(0, 9), max_size=5))
def test_state_file_is_written_atomically(tmp_path, old, new):
    w = Watch(tmp_path); prop_state_write_is_atomic(w.ns['dump_json'], os.path.join(tempfile.mkdtemp(dir=tmp_path), 'state.json'), old, new)


@pytest.mark.fe('FE-175')
@settings(max_examples=60)
@given(daemons=st.lists(st.fixed_dictionaries(dict(up=flag, done=flag, marker=flag)), max_size=5))
def test_done_marker_stops_the_restart_of_a_daemon(tmp_path, daemons):
    prop_done_marker_stops_restarts(ensure, tmp_path, daemons)


@pytest.mark.data
@pytest.mark.fe('FE-175')
def test_daemon_table_gives_the_al_loop_a_done_marker():
    """The production table: the active-learning loop carries its done marker; the scheduler, sampler and preflight daemons carry none."""
    by = {sess: done for sess, _, _, done in CONST.DAEMONS}
    assert by.get('biocage_al_loop') == 'human_study/al/loop.done', f'AL loop entry has no done marker: {by}'
    assert all(by[s] is None for s in ('biocage_sched', 'biocage_preflight', 'biocage_gpusamp')), f'a core daemon carries a done marker: {by}'


# ---- the properties must catch the original bugs -----------------------------------------------------------------------------------
@pytest.mark.fe('FE-139')
@pytest.mark.fe('FE-144')
@pytest.mark.fe('FE-160')
@pytest.mark.fe('FE-161')
@pytest.mark.fe('FE-175')
def test_properties_catch_the_original_bugs(tmp_path):
    oom = [dict(name='al_v2_p070_iso', exits=['0'], ended=None, busy=None, tries=None, archived=True)]       # killed by the memory cap, wrapper exit 0
    assert_catches(prop_requeue_by_termination_line, twin_exit_code_decides, tmp_path, oom, 'valid')
    assert_catches(prop_requeue_by_termination_line, twin_state_read_in_place, tmp_path, oom, 'empty')       # 0-byte watchdog_retries.json
    assert_catches(prop_capped_job_stays_out, lambda root, jobs, state: twin_lost_state_starts_empty(root, state), tmp_path, 'cut')   # FE-161: limits forgotten
    assert_catches(prop_capped_job_stays_out, twin_no_retry_limit, tmp_path, 'valid')
    assert_catches(prop_stall_rule, twin_no_stall_check, tmp_path, [[0.0] * 14])                             # p062 at t 3.419, unchanged
    assert_catches(prop_stall_rule, twin_wall_clock_only, tmp_path, [[0.05] * 14])                           # a healthy run
    d = tempfile.mkdtemp(dir=tmp_path)
    assert_catches(prop_state_load_tolerates_any_content, old_load, os.path.join(d, 'a.json'), b'', {})
    assert_catches(prop_state_write_is_atomic, old_dump, os.path.join(tempfile.mkdtemp(dir=tmp_path), 'b.json'), {'al_v2_p070_iso': 2}, {'al_v2_p070_iso': 3})
    assert_catches(prop_done_marker_stops_restarts, twin_marker_ignored, tmp_path, [dict(up=False, done=True, marker=True)])
