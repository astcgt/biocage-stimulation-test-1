"""ARVAR2 (two more friction ramp windows in the facet variant: p110 flexion, p036 LB_left; pending item 107, option A): rules of the read program
and bounds of the lane and starter programs (../biocage-evo/ops/arvar2_read.py, arvar2_lane.sh, arvar2_start.sh; pre-registration
../biocage-evo/results/method/fric/ARVAR2_PREREGISTRATION.md).

Standing rules behind these properties
  - the study has exactly two windows, each the motion behind the design's lower bound in the official model: p110 flexion, p036 LB_left;
  - window outcomes, reading band, overlap rule, order rule and calibration are the functions of ops/arvar_read.py, unchanged (test_x23 holds them);
  - study verdict over the two windows: 不通過 = at least one 'not_computable'; 通過 = both are 'slip_reading'; anything else 無法判定. A window that
    is absent, cut, without a slip reading down to the end of the ramp, or whose posture was not held never gives 通過 and never gives 不通過;
  - the order of a rotation window against the design's reference window is ARVAR's order rule with other names; a rotation window without a slip
    reading can never be 'rotation_first'; without a slip reading of the reference window nothing is compared;
  - the lane runs the two windows only, builds nothing, starts no insertion, keeps the caps under the registered 16 GPU hours, never uses GPU 0 or
    GPU 2, and its helper functions and its window step are the text of ops/arvar_lane.sh (but the build branch);
  - the starter starts the lane only after BOTH lanes of the 24-cycle study have their done line, and everything that computes goes through
    scripts/5_compute/run_after_hold.sh; the read is one read.

How the production code is reached
  The pure functions are taken from the production files by name. Nothing is read from the run folders and nothing is written.
  - the stop from outside is ONE program for every phase (ops/arvar2_stop.sh; registration amendments 2 to 4): alert file first and never
    overwritten, the three sessions by their exact names, one loop that ends only after two clean looks in a row, the solver ended through
    scripts/5_compute/kill_febio.sh (SIGKILL only for a solver of the two windows that outlived it by 600 s), the launcher never ended, a queued placeholder reported and not waited for; it removes no file,
    writes no done-marker and never touches the release file; a scheduler that cannot be read is never taken as "no placeholder";
  - a window stopped from outside (no error line, no watchdog word in its log) never gives 'not_computable' under the unchanged window rule.

Not covered: the stop program's loop with live sessions, launchers and solvers (walked on stand-ins on 2026-12-30, fourth walk: every phase; a
real solver was never stopped by it); the stand-in launchers of the walk; the read of real window logs (ops/muramp_read.py has its own tests); what h47 does; the
text checks on the two shell programs hold the words of the rules, not their behaviour (the walk on stand-ins of 2026-12-30 looked at that).
"""
import os, re, subprocess, tempfile, types
from hypothesis import given, settings, strategies as st
from _harness import E, extract

RD = os.path.join(E, 'ops', 'arvar_read.py'); RD2 = os.path.join(E, 'ops', 'arvar2_read.py')
LN = os.path.join(E, 'ops', 'arvar_lane.sh'); LN2 = os.path.join(E, 'ops', 'arvar2_lane.sh'); ST2 = os.path.join(E, 'ops', 'arvar2_start.sh')
SP2 = os.path.join(E, 'ops', 'arvar2_stop.sh')
mr = extract(os.path.join(E, 'ops', 'muramp_read.py'), ['crossing'])
wo = extract(RD, ['DRIFT', 'ANSWERED', 'insertion_state', 'window_outcome'], inject=dict(crossing=mr.crossing))
rd = extract(RD, ['ROT', 'ONSET_MM', 'U_READ', 'ANSWERED', 'reading_band', 'bands_overlap', 'order_vs_flexion', 'calibration'], inject=dict(crossing=mr.crossing))
a2 = extract(RD2, ['REF', 'REF2', 'ORDER_NAME', 'study_verdict', 'order_vs_reference', 'order_count'], inject=dict(AR=types.SimpleNamespace(order_vs_flexion=rd.order_vs_flexion)),
             allow_calls=('REF2', 'ORDER_NAME'))
OUTCOMES = ('slip_reading', 'no_slip_down_to', 'not_computable', 'posture_not_held', 'no_answer')
MU = st.floats(0.03, 0.3)
OUT = st.builds(lambda o, x: dict(outcome=o, kind='k', x=(x if o in ('slip_reading', 'no_slip_down_to') else None), hold_reached_valid=True), st.sampled_from(OUTCOMES), MU)
BAND = st.builds(lambda t, w1, w2, has_mid, has_bot: dict(top=t, mid=(t - w1 if has_mid else None), bottom=(t - w1 - w2 if has_mid and has_bot else None)),
                 st.floats(0.05, 0.3), st.floats(0.001, 0.02), st.floats(0.001, 0.02), st.booleans(), st.booleans())


def test_registered_windows_and_read_guards():
    s = open(RD2).read()
    assert a2.REF == (('p110', 'flexion'), ('p036', 'LB_left')) and a2.REF2 == ('p110/flexion', 'p036/LB_left')
    assert "'ARVAR2 ALL DONE' in open(log).read()" in s and "os.path.exists(out_f) or os.path.exists(mark)" in s          # one read, and only after the lane has ended
    assert "a window read-out of this study exists already" in s and "the stored study file of ARVAR does not hold the four rotation windows" in s
    assert "import arvar_read as AR" in s and "def window_outcome" not in s and "def reading_band" not in s and "def order_vs_flexion" not in s      # ARVAR's rules are used, not copied
    assert set(a2.ORDER_NAME) == {'rotation_first', 'flexion_first', 'not_separable', 'no_comparison'} and a2.ORDER_NAME['flexion_first'] == 'reference_first'


@settings(max_examples=600, deadline=None)
@given(st.dictionaries(st.sampled_from(a2.REF2), OUT))
def test_study_verdict(outs):
    v = a2.study_verdict(outs); o = [outs.get(k, {}).get('outcome') for k in a2.REF2]
    assert v in ('通過', '不通過', '無法判定')
    assert (v == '不通過') == ('not_computable' in o)
    assert (v == '通過') == (o == ['slip_reading', 'slip_reading'])
    if len(outs) < 2: assert v != '通過'                                         # a window that was not run never gives a pass


def test_named_verdicts():
    S = dict(outcome='slip_reading'); H = dict(outcome='no_slip_down_to'); two = lambda a, b: dict(zip(a2.REF2, (a, b)))
    assert a2.study_verdict(two(S, S)) == '通過' and a2.study_verdict(two(H, H)) == '無法判定' and a2.study_verdict(two(S, H)) == '無法判定'
    assert a2.study_verdict(two(S, dict(outcome='posture_not_held'))) == '無法判定' and a2.study_verdict(two(S, dict(outcome='no_answer'))) == '無法判定'
    assert a2.study_verdict(two(dict(outcome='not_computable'), dict(outcome='no_answer'))) == '不通過' and a2.study_verdict({}) == '無法判定'


@settings(max_examples=800, deadline=None)
@given(BAND, BAND, st.sampled_from(OUTCOMES), st.sampled_from(OUTCOMES), MU)
def test_order_is_the_order_rule_of_arvar(rb, fb, ro, fo, x):
    rot = dict(outcome=ro, kind='k', x=x, hold_reached_valid=True); ref = dict(outcome=fo, kind='k', x=fb.get('mid'), hold_reached_valid=True)
    got = a2.order_vs_reference(rot, rb, ref, fb)
    assert got == a2.ORDER_NAME[rd.order_vs_flexion(rot, rb, ref, fb)] and got in ('rotation_first', 'reference_first', 'not_separable', 'no_comparison')
    if fo != 'slip_reading': assert got == 'no_comparison'                       # no slip reading of the reference window: nothing is compared
    if ro != 'slip_reading': assert got != 'rotation_first' and got != 'not_separable'      # a window without a slip reading is never "first" and never "tied"
    if ro not in ('slip_reading', 'no_slip_down_to'): assert got == 'no_comparison'
    if got == 'reference_first' and ro == 'slip_reading': assert rb['top'] < fb['bottom']
    if got == 'rotation_first': assert rb['bottom'] > fb['top']


def test_order_count():
    assert a2.order_count({}) == {} and a2.order_count({'a': 'reference_first', 'b': 'not_separable', 'c': 'reference_first'}) == dict(reference_first=2, not_separable=1)


def _fn(text, name):
    first = re.search(r'^%s\(\) \{.*$' % re.escape(name), text, re.M).group(0)
    if first.rstrip().endswith('}'): return first                                   # a function written on one line
    return re.search(r'^%s\(\) \{.*?^\}' % re.escape(name), text, re.S | re.M).group(0)


def test_lane_bounds():
    s = open(LN2).read(); old = open(LN).read()
    steps = re.search(r'^STEPS="([^"]+)"', s, re.M).group(1).split()
    assert steps == ['win:p110:flexion:24300', 'win:p036:LB_left:7560']
    assert sum(int(x.rsplit(':', 1)[1]) for x in steps) <= 57600 and 'BUDGET=$((57600 / SC))' in s and '[ $sum -le 57600 ]' in s
    assert 'for c in $LAST 3 5 4 1 6; do' in s and re.search(r'^LAST="".*1\|3\|4\|5\|6\)', s, re.M) and not re.search(r'\b[02]\|', re.search(r'^LAST="".*$', s, re.M).group(0))
    assert 'h18_run_gpu_case' not in s and 'h47_restart_pilot.py build' not in s and 'ARVAR2 builds nothing' in s          # no insertion, no build
    for name in ('stamp', 'used', 'free', 'pick', 'takecard', 'release_when_seen', 'fits', 'stop_solver', 'refresh'):
        assert _fn(s, name) == _fn(old, name), name                                  # the helper functions are the text of the ARVAR lane
    build = re.search(r'^  if \[ ! -f \$W/preflight\.json \]; then\n.*?\n  fi\n', _fn(old, 'win'), re.S | re.M).group(0)
    mine = re.search(r'^  \[ -f \$W/preflight\.json \] \|\| .*\n', _fn(s, 'win'), re.M).group(0)
    assert _fn(old, 'win').replace(build, mine) == _fn(s, 'win')                     # the window step differs in the build branch only
    assert 'M=$A/gap_1208/arvar2' in s and 'L=$A/pilot_arvar2_lane.log' in s and s.rstrip().endswith('echo "$(stamp) ARVAR2 ALL DONE"')
    assert 'grep -q "ARVAR2 ALL DONE" $L 2>/dev/null && { echo "the study has run' in s


def test_starter_bounds():
    s = open(ST2).read()
    assert 'until cyc24_done p094 && cyc24_done p110; do' in s and 'cyc24_done() { grep -q "CYC24 LANE DONE $1" $A/gap_1208/lane_cyc24_$1.log' in s
    assert s.index('until cyc24_done p094 && cyc24_done p110; do') < s.index('run_after_hold.sh $S 6')                 # the wait comes before the lane start
    assert 'not taken as an end' in s and 'for c in 3 5 4 1 6; do' in s
    assert len(re.findall(r'run_after_hold\.sh \$S 6 ', s)) == 1 and len(re.findall(r'run_after_hold\.sh \$SR 2 ', s)) == 1
    assert not re.search(r'^\s*(python3?|bash) \$E/arvar2_(lane|read)', s, re.M)                                          # nothing that computes is called outside the launcher
    assert '[ ! -f $M/read_run.log ]' in s and 'the read is NOT repeated' in s
    # amendment 1 of the registration (2026-12-30, audit item D-20261230-11): the lane start also waits for the answer to pending item 101, a file a
    # person writes; an empty file does not count (-s), and the wait stands between the done lines of the 24-cycle lanes and the launcher line
    gate = 'until [ -s $M/release_item101 ]; do sleep'
    assert s.count(gate) == 1 and s.index('until cyc24_done p094 && cyc24_done p110; do') < s.index(gate) < s.index('run_after_hold.sh $S 6')
    assert not re.search(r'(>|>>|touch|tee)\s*\$M/release_item101', s)                                                    # the starter never writes the file itself


def test_stop_program_words():
    s = open(SP2).read(); code = '\n'.join(l for l in s.splitlines() if not l.lstrip().startswith('#'))
    assert 'SESS="biocage_arvar2_start$SFX biocage_arvar2$SFX biocage_arvar2_read$SFX"' in code and 'WINS="p110:flexion p036:LB_left"' in code
    assert 'tmux kill-session -t "=$s"' in code and 'tmux has-session -t "=$s"' in code                                   # exact names: no prefix match on the other sessions
    assert code.index('> $M/alert') < code.index('while :; do')                                                           # the alert file comes before anything is stopped
    assert 'if [ -s $M/alert ]; then say "an alert is there already and is kept as it is' in code                         # an alert that is there is not overwritten
    assert '[ $clean -ge 2 ] && break' in code and 'clean=0;' in code                                                     # two clean looks in a row, not one look
    assert 'if [ -z "$P" ] && [ -z "$S" ]; then' in code                                                                  # joint condition: no process AND no session
    assert 'bash scripts/5_compute/kill_febio.sh $WS/$wf' in code
    kills = re.findall(r'(?:^|[;&|(\s])((?:kill|pkill|pgrep|killall)\s[^;|&]*)', code, re.M)
    assert kills == ['kill -9 $q 2>/dev/null '] and 'os.kill' not in code                                               # one direct signal only: SIGKILL for a solver ...
    assert code.index('-lt $KILL_AFTER ]; then bash scripts/5_compute/kill_febio.sh') < code.index('kill -9 $q')          # ... that outlived kill_febio.sh by KILL_AFTER s
    assert "awk -v w=\"$wf\" '$1 == \"solver\" && $3 == w { print $2 }'" in code and 'KILL_AFTER=600' in code           # and only a solver of the two window folders
    assert "script = first if (ip in ('bash', 'sh', 'dash') or ip.startswith('python')) else None" in code              # a viewer of a program file is not the program
    assert not re.search(r'(^|[;&|\s])(rm|mv|touch)\s', code, re.M)                                                       # no file is removed, moved or made by hand
    assert set(re.findall(r'gpusched (\w+)', code)) == {'status'}                                                             # the scheduler is only read
    assert 'release_item101' in code and not re.search(r'(>|>>|tee)\s*\$M/release_item101', code)
    assert not re.search(r'(lane|read|all)\.done\s*$|>\s*\$M/(lane|read|all)\.done', code, re.M)                          # no done-marker is written
    for k in ("'launcher'", "'inner'", "'solver'", "'starter'", "'lane'", "'read'"): assert k in code                      # what a look counts
    assert "if comm == solver and cwd in wdirs" in code and "rp(os.path.join(cwd, argv[i + 2])) in cases" in code         # every match is tied to the root's own folders


def _stop(root, bindir, *args):
    env = dict(os.environ, ARVAR_PLATFORM=root, PATH=bindir + os.pathsep + os.environ['PATH'], ARVAR_STANDIN_SFX='_standin_t%d' % os.getpid())   # own session names: tmux names are machine-wide
    r = subprocess.run(['bash', SP2] + list(args), env=env, capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout + r.stderr


def test_stop_program_on_an_empty_stand_in():
    """No session, no process: the program must refuse what it should, write the alert once, keep an alert that is there, report a queued
    placeholder without waiting, and the list mode must write nothing. (The scheduler here is a three-line stand-in; nothing real is called.)"""
    with tempfile.TemporaryDirectory() as d:
        root = os.path.join(d, 'root'); b = os.path.join(d, 'bin'); M = os.path.join(root, 'human_study/al_v2/gap_1208/arvar2'); os.makedirs(os.path.dirname(M)); os.makedirs(b)
        q = os.path.join(d, 'queued')
        open(os.path.join(b, 'gpusched'), 'w').write('#!/bin/bash\necho "=== 佇列 ==="\n[ -f %s ] && echo "  biocage        hold_biocage_arvar2_standin_t%d cpu thr=6"\n'
                                                     'echo "=== 執行中 ==="\necho "=== 已完成 ==="\necho "  biocage        hold_biocage_arvar2_standin_t%d pid=1 cpu 存活"\n' % (q, os.getpid(), os.getpid()))
        os.chmod(os.path.join(b, 'gpusched'), 0o755)
        rc, o = _stop(root, b, 'stop', 'a reason that is long enough'); assert rc == 2 and 'not a stand-in folder' in o          # the switch is refused without the stand-in mark
        open(os.path.join(root, 'THIS_IS_A_STAND_IN'), 'w').close()
        r = subprocess.run(['bash', SP2, 'list'], env=dict(os.environ, PATH=b + os.pathsep + os.environ['PATH'], ARVAR_PLATFORM=root, ARVAR_STANDIN_SFX=''), capture_output=True, text=True); assert r.returncode == 0 and 'root ' + os.path.realpath(root) in r.stdout   # empty = the default ending
        r = subprocess.run(['bash', SP2, 'list'], env=dict(os.environ, PATH=b + os.pathsep + os.environ['PATH'], ARVAR_PLATFORM=root, ARVAR_STANDIN_SFX='x'), capture_output=True, text=True); assert r.returncode == 2 and 'must begin with _standin' in r.stdout
        for a in ((), ('stop',), ('stop', 'short'), ('stop', 'a reason that is long enough', 'x'), ('halt', 'a reason that is long enough'), ('list', 'x')):
            rc, o = _stop(root, b, *a); assert rc == 2 and 'usage' in o, (a, rc, o)
        rc, o = _stop(root, b, 'list'); assert rc == 0 and 'sessions: none' in o and 'processes: none' in o and 'placeholders: none' in o and not os.path.exists(M)   # list writes nothing
        rc, o = _stop(root, b, 'stop', 'first reason of the test'); log = open(M + '/stop.log').read().splitlines()
        assert rc == 0 and log[-1].endswith('ARVAR2 STOP DONE placeholders none') and 'on two looks in a row' in o
        first = open(M + '/alert').read(); assert first.count('\n') == 1 and first.rstrip().endswith('first reason of the test')
        open(q, 'w').close(); rc, o = _stop(root, b, 'stop', 'second reason of the test')
        assert rc == 0 and open(M + '/alert').read() == first and 'kept as it is' in o                                           # the alert that is there is kept
        assert open(M + '/stop.log').read().splitlines()[-1].endswith('ARVAR2 STOP DONE placeholders queued') and 'not waited for' in o
        assert sorted(os.listdir(M)) == ['alert', 'stop.lock', 'stop.log']                                                       # nothing else is written
        open(M + '/all.done', 'w').close(); rc, o = _stop(root, b, 'stop', 'third reason of the test'); assert rc == 3 and 'has ended' in o
        os.remove(M + '/all.done'); open(os.path.join(b, 'gpusched'), 'w').write('#!/bin/bash\nexit 1\n')                        # a scheduler that cannot be read is never "no placeholder"
        rc, o = _stop(root, b, 'list'); assert rc == 0 and 'placeholder: UNREADABLE' in o
        rc, o = _stop(root, b, 'stop', 'fourth reason of the test'); assert rc == 4 and 'could NOT BE READ' in o and open(M + '/stop.log').read().splitlines()[-1].endswith('placeholders unreadable')


ROWS = st.one_of(st.none(), st.builds(
    lambda ended, hold, onset, drift, st_: dict(ended=ended, watchdog=False, hold_reached=hold, mu_onset=(0.2 if onset else None), mu_end=0.1, theta_drift_rad=drift, theta_target_rad=1.0, status=st_),
    st.sampled_from(('STOPPED', 'running or not started', 'NORMAL')), st.booleans(), st.booleans(), st.one_of(st.none(), st.floats(-0.5, 0.5)),
    st.sampled_from(('running', 'not_computable_ramp', 'onset', 'stopped_unresolved', 'no_onset_to_end'))))
WINS = st.builds(lambda e, i, d, s_: dict(started=True, end_record=e, time_cap=False, interrupted_mark=i, drops=d, stick_memory=s_), st.booleans(), st.booleans(), st.sampled_from((0, 2)), st.booleans())


@settings(max_examples=800, deadline=None)
@given(ROWS, WINS)
def test_a_window_stopped_from_outside_is_never_not_computable(row, win):
    """Registration amendment 4: a stop by ops/arvar2_stop.sh ends the solver with SIGTERM; its log then has no error line and no watchdog word
    (muramp_read.read: ended 'STOPPED' with an end record, 'running or not started' without). Whatever else the window holds, the unchanged rule
    must not turn a stop from outside into 'not_computable', the one outcome that gives the study verdict 不通過."""
    ins = dict(started=True, end_record=True, reached=True, error_end=False)
    o = wo.window_outcome(row, ins, win)
    assert o['outcome'] != 'not_computable'
    if o['outcome'] == 'slip_reading': assert row['hold_reached'] and row['status'] == 'onset' and win['end_record'] and not win['interrupted_mark'] and not win['drops'] and win['stick_memory']


def test_the_line_between_a_stop_and_a_stall():
    I = dict(started=True, end_record=True, reached=True, error_end=False); W = dict(started=True, end_record=True, time_cap=False, interrupted_mark=False, drops=0, stick_memory=True)
    r = lambda ended, wd=False: dict(ended=ended, watchdog=wd, hold_reached=False, status='not_computable_ramp', mu_onset=None, mu_end=None, theta_drift_rad=0.0, theta_target_rad=1.0)
    k = lambda row: (lambda o: (o['outcome'], o['kind']))(wo.window_outcome(row, I, W))
    assert k(r('STOPPED')) == ('no_answer', 'cut_before_hold')                                    # ended from outside before the hold
    assert k(r('ERROR')) == ('not_computable', 'stalled_before_hold') and k(r('STOPPED', True)) == ('not_computable', 'stalled_before_hold')   # the solver's own error, the watchdog's stall rule

