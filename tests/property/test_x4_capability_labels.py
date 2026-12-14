"""Capability labels against their evidence (scripts/8_audit/h33_capability_audit.py and human_study/platform_capabilities.json).

Fixed errors behind these properties (QA audits 2026-11-11 item 3, 2026-11-17 item 5, 2026-11-21):
  FE-676  DIV-03 TIED kept 'fail 122 / grey 13 / both 3 / open 11 -> 92.6 %' while its evidence file (verdict_lists_merged.json, 13:51)
          gave 128 / 8 / 5 / 8 -> 94.6 %; h33 --check showed no error because it compares the mtime of the COMPONENT files (the code),
          not of the EVIDENCE files. The audit recorded this as a tool gap; it is still open (Check.result reads only `depends`).
  FE-653  PHY-05 TIED kept hand-typed window counts after the verdict rerun; h33 did not flag it (same gap).
  FE-704  NUM-08 FRIC was stamped 'pass' at 15:28 while its evidence window was still running (t 3.928 of 4.0, no end banner);
          re-stamped 16:17 after the normal end.

FE-676 / FE-653: the property 'an evidence file newer than the label date makes a pass / partial label stale' is run on the production
Check.result and fails there (strict expected failure = known open tool gap); a minimal reference that adds the evidence comparison
shows that the property can be met. The 'fail' state is left out on purpose: the existing scorecard rule (GUARD-H33-STALE in
test_capability_registry.py) keeps a fail label as it is, and no decision changes that.
FE-704: invariant on today's registry: every run directory named as evidence of a 'pass' label has ended (end banner in every case.log)
and ended before the newest stamp of that check.
"""
import glob, json, os, types
from datetime import datetime, timedelta
import pytest
from hypothesis import given, strategies as st
from _harness import P, HS, load_module, assert_catches

h33 = load_module(os.path.join(P, 'scripts', '8_audit', 'h33_capability_audit.py'))
T0 = datetime(2026, 11, 13, 4, 50)


def label(tmp, state, evidence_minutes):
    ev = os.path.join(str(tmp), 'verdict_lists_merged.json'); open(ev, 'w').write('{}')
    t = (T0 + timedelta(minutes=evidence_minutes)).timestamp(); os.utime(ev, (t, t))
    comp = h33.Component('C', 'collect_split.py', ['unused'], _mtime=(T0 - timedelta(days=2)).timestamp())      # code older than the label
    ck = h33.Check('DIV-03', 'DIV', 'f', 'decidable designs', True, ['TIED'], ['C'], {'TIED': {'state': state, 'date': T0.isoformat(timespec='minutes')}}, {'evidence': [ev]})
    return ck, types.SimpleNamespace(components={'C': comp}, restrictions={})


def prop_newer_evidence_makes_the_label_stale(result, tmp, state, evidence_minutes):
    ck, reg = label(tmp, state, evidence_minutes)
    got = result(ck, 'TIED', reg)[0]
    if state in ('pass', 'partial') and evidence_minutes > 0:
        assert got == 'stale', f'{state} label of {T0:%H:%M}, evidence file rewritten {evidence_minutes} min later: shown as {got}'
    else:
        assert got == state, f'{state} label shown as {got}'


def reference_with_evidence(ck, g, reg):
    """What the audit asked for: the component rule of h33 plus the evidence files."""
    state, newer = ck.result(g, reg)
    t = h33.parse_date(ck.status[g].get('date'))
    ev_new = [e for e in ck.raw.get('evidence', []) if os.path.isfile(os.path.join(P, e)) and os.path.getmtime(os.path.join(P, e)) > t]
    return ('stale' if ev_new and state in ('pass', 'partial') else state), newer + ev_new


states = st.sampled_from(['pass', 'partial', 'fail', 'not_run'])
minutes = st.integers(-600, 600).filter(lambda m: m != 0)


@pytest.mark.fe('FE-676')
@pytest.mark.fe('FE-653')
# Fixed 2026-12-08 (PI pending item 27(g)): Check.result.evidence_newer compares the evidence result files with the label date. Before the fix,
# 14 pass / partial label-configurations listed an evidence path newer than their date (counted with documents, logs and run directories).
@given(state=st.sampled_from(['pass', 'partial']), m=st.integers(1, 600))
def test_label_is_stale_when_its_evidence_file_is_newer(tmp_path, state, m):
    prop_newer_evidence_makes_the_label_stale(lambda ck, g, reg: ck.result(g, reg), tmp_path, state, m)


@pytest.mark.fe('FE-676')
@pytest.mark.fe('FE-653')
@given(state=states, m=minutes)
def test_evidence_staleness_property_can_be_met(tmp_path, state, m):
    prop_newer_evidence_makes_the_label_stale(reference_with_evidence, tmp_path, state, m)


def twin_component_only(ck, g, reg):
    """The rule of 2026-11-17 (frozen copy): only the component files are compared with the label date."""
    st_ = ck.status.get(g, {'state': 'not_run'}); t = h33.parse_date(st_.get('date'))
    newer = [c for c in ck.depends if t and reg.components[c].mtime() and reg.components[c].mtime() > t]
    return ('stale' if newer and st_['state'] in ('pass', 'partial') else st_['state']), newer


@pytest.mark.fe('FE-676')
def test_evidence_staleness_property_catches_the_component_only_rule(tmp_path):
    assert_catches(prop_newer_evidence_makes_the_label_stale, twin_component_only, tmp_path, 'pass', 541)   # DIV-03: 04:50 label, 13:51 file


# ---- FE-704: no pass label rests on a run that had not ended -------------------------------------------------------------------------
def run_logs(path):
    return [l for l in [os.path.join(path, 'case.log')] + sorted(glob.glob(os.path.join(path, 'w_*', 'case.log'))) if os.path.exists(l)]


def check_pass_evidence_ended(checks, mtime=os.path.getmtime, read=lambda l: open(l, errors='ignore').read()[-4000:]):
    bad, n = [], 0
    for ck in checks:
        stamps = [h33.parse_date(x) for s in (ck.get('status') or {}).values() for x in (s.get('date'), (s.get('reconfirmed') or {}).get('date')) if x]
        if not any(s.get('state') == 'pass' for s in (ck.get('status') or {}).values()) or not stamps: continue
        newest = max(stamps)
        for e in ck.get('evidence', []):
            a = os.path.normpath(os.path.join(P, e))
            if not os.path.isdir(a): continue
            for l in run_logs(a):
                n += 1; tail = read(l)
                if not ('N O R M A L' in tail or 'E R R O R' in tail): bad.append(f'{ck["id"]}: evidence run {os.path.relpath(l, P)} has no end banner')
                elif mtime(l) > newest + 60: bad.append(f'{ck["id"]}: evidence run {os.path.relpath(l, P)} ended after the newest stamp of the label')
    return bad, n


@pytest.mark.data
@pytest.mark.fe('FE-704')
def test_pass_labels_rest_on_runs_that_had_ended(tmp_path):
    f = os.path.join(HS, 'platform_capabilities.json')
    if not os.path.exists(f): pytest.skip('human_study/platform_capabilities.json is absent')
    bad, n = check_pass_evidence_ended(json.load(open(f))['checks'])
    assert not bad, bad[:6]
    assert n >= 1, 'no run directory is named as evidence of a pass label: the check ran on nothing'
    # 2026-11-21 15:28: NUM-08 FRIC stamped while the static flexion window was at t 3.928 (no end banner); built under tmp_path
    rd = os.path.join(str(tmp_path), 'pilot_staticR', 'p062')
    for w, txt in (('w_extension', ' N O R M A L   T E R M I N A T I O N\n'), ('w_flexion', ' ------- converged at time : 3.928\n')):
        os.makedirs(os.path.join(rd, w)); open(os.path.join(rd, w, 'case.log'), 'w').write(txt)
    ck = dict(id='NUM-08', evidence=[rd], status=dict(FRIC=dict(state='pass', date='2026-11-21T15:28')))
    stamp = h33.parse_date('2026-11-21T15:28')
    for w in ('w_extension', 'w_flexion'): os.utime(os.path.join(rd, w, 'case.log'), (stamp - 600, stamp - 600))
    assert check_pass_evidence_ended([ck])[0], 'the check accepts a pass stamped on a run without an end banner'
    open(os.path.join(rd, 'w_flexion', 'case.log'), 'a').write(' N O R M A L   T E R M I N A T I O N\n')
    os.utime(os.path.join(rd, 'w_flexion', 'case.log'), (stamp + 36 * 60, stamp + 36 * 60))            # the run ended 16:04
    assert check_pass_evidence_ended([ck])[0], 'the check accepts a pass stamped before the evidence run ended'
    os.utime(os.path.join(rd, 'w_flexion', 'case.log'), (stamp - 60, stamp - 60))
    assert not check_pass_evidence_ended([ck])[0], 'a pass stamped after both runs ended is rejected'
