"""Capability labels against their evidence files, label staleness (h33), the step-size arms read from their solver logs, and the
AL result collection (h22 cmd_collect).

Fixed errors behind these properties:
  FE-118  AL points whose run stopped before the test (t < 3) were scored y = 0, C = 0 and entered the surrogate;
  FE-208  the tied one-face slip bound was used as an upper bound; friction runs exceed it in flexion (PHY-05);
  FE-216  the interface-shear convergence pass was retracted: HZ 0.1 mm moves the p99 by -15.9 / +16.7 % (limit 5 %; NUM-16);
  FE-245  NUM-17 said p077 / p139 and p100 / p142 differ only in the prescribed amplitude; their inputs are byte-identical;
  FE-246  NUM-11 claimed <= 0.1 % agreement; the evidence gives mu 0.33 %, translation 0.58 % against the 1e-4 threshold;
  FE-247  PHY-01 was recorded as 18 of 22; comparison.json gives 15 of 19;
  FE-253  the conclusion 'the 1e-6 density biases the translations low by 12-26 %' was retracted (confounded with increments);
  FE-376  h33 does not mark a label stale when its EVIDENCE files change (it compares component mtimes) - noted as a tool gap;
  FE-507  stale rows hid partial states; rule 2026-11-21: reconfirmed.date is a full timestamp (a date-only value hides same-day edits);
  FE-420  the window_dt 0.025 arm (pilot_holdRh) did not halve the hold steps: the insertion deck's dtmax curve governs the hold;
  FE-470  the 0.025 cycle arm changed little: the auto stepper already ran far below it; rule: compare the actual step histories.
Decided behaviour that differs from the ledger wording:
  FE-208 / FE-247 / FE-246  the current label states follow later PI decisions (PHY-05 partial, PHY-01 threshold 'C3-C4 items within
          10 %' since 2026-11-09, NUM-11 partial): the tests check value against evidence and 'pass only inside the threshold';
  FE-470  the step arms are compared over the time segment both arms cover (the p062 small-step arm was stopped at t 3.76).

How the production code is reached
  h22 cmd_collect is taken with extract() and gets stand-ins for the state file, the post-processor and the scorers; h33 is imported.
  The data tests read the current label file, the evidence files and a fixed list of at most 16 solver logs.
"""
import json, os, re, statistics, tempfile, shutil, types
from datetime import datetime, timedelta
import pytest
from hypothesis import given, settings, strategies as st
from _harness import E, P, HS, load_module, extract, extract_source, assert_catches

LABELS = os.path.join(HS, 'platform_capabilities.json')
DOCS = [LABELS, os.path.join(HS, 'CAPABILITY_SCORECARD.md'), os.path.join(HS, 'PLATFORM_CAPABILITIES.md')]
AL = os.path.join(HS, 'al_v2')


def label(cid):
    if not os.path.exists(LABELS): pytest.skip('platform_capabilities.json is absent')
    return next(c for c in json.load(open(LABELS))['checks'] if c['id'] == cid)


def need(*paths):
    for p in paths:
        if not os.path.exists(p): pytest.skip(f'{os.path.relpath(p, P)} is absent on this machine')


class Box:
    def __init__(self, base): self.base = str(base)
    def __enter__(self): self.d = tempfile.mkdtemp(dir=self.base); return self.d
    def __exit__(self, *a): shutil.rmtree(self.d, ignore_errors=True)


# ==================================================================================================================================
# FE-118: a point that stopped before the test is invalid and never scored
# ==================================================================================================================================
H22 = os.path.join(P, 'scripts', '6_active_learning', 'h22_active_learning.py')
H22_SRC = open(H22, encoding='utf-8').read()


def collector(src):
    return extract_source(src, ['cmd_collect', 'T_ISO0'], filename=H22)


def prop_collect(f, root, points):
    """points [(t_end compress, t_end iso, normal)]: every queued point with ended runs is collected once."""
    pts = []
    for i, (tc, ti, normal) in enumerate(points):
        cases = {}
        for t, te in (('compress', tc), ('iso', ti)):
            d = os.path.join(root, f'p{i:03d}_{t}'); os.makedirs(d); cases[t] = d
            open(os.path.join(d, 'case.log'), 'w').write(''.join(f' ===== beginning time step {k + 1} : {x:g} =====\n' for k, x in enumerate(
                [x for x in (0.5, 1.0, 1.9, 2.5, 2.99, 3.05, 3.4, 5.0, 8.0) if x < te] + [te])) + (' N O R M A L   T E R M I N A T I O N\n' if normal else ' E R R O R   T E R M I N A T I O N\n'))
        pts.append(dict(id=i, status='queued', cases=cases))
    state = dict(points=pts)
    def post(cmd, **k): json.dump(dict(ok=1), open(os.path.join(cmd[-1], 'summary.json'), 'w')); return types.SimpleNamespace(returncode=0)
    f._ns.update(load=lambda: state, save=lambda s: None, log=lambda m: None, ended_dir=lambda c: c, P=root,
                 subprocess=types.SimpleNamespace(run=post, DEVNULL=None),
                 score_iso=lambda s, normal: dict(y=0.0 if not normal else 0.7, iso_failure='stop' if not normal else 'none'), score_compress=lambda s: dict(C=0.0))
    f.cmd_collect()
    for p, (tc, ti, _) in zip(state['points'], points):
        if min(tc, ti) < 3.0: assert p['status'] == 'invalid' and 'res' not in p, f'point stopped at t {min(tc, ti)} (before the test): status {p["status"]}, res {p.get("res")}'
        else: assert p['status'] == 'done' and isinstance(p['res']['y'], float), f'point that reached the test (t {min(tc, ti)}): status {p["status"]}'


T_STOP = st.sampled_from([1.0, 1.909, 2.6, 2.99, 3.05, 4.05, 13.0])       # 3.0 itself is left out: see the note of FE-118


@pytest.mark.fe('FE-118')
@settings(max_examples=40)
@given(points=st.lists(st.tuples(T_STOP, T_STOP, st.booleans()), min_size=1, max_size=4))
def test_point_that_stopped_before_the_test_is_invalid_and_unscored(tmp_path, points):
    with Box(tmp_path) as root: prop_collect(collector(H22_SRC), root, points)


@pytest.mark.fe('FE-118')
def test_collect_property_catches_scoring_every_ended_run(tmp_path):
    old = H22_SRC.replace('        if min(t_end.values()) < T_ISO0 - 1e-6:', '        if False:', 1)
    assert old != H22_SRC
    with Box(tmp_path) as root: assert_catches(prop_collect, collector(old), root, [(1.909, 1.909, False)])


# ==================================================================================================================================
# FE-208 / FE-216 / FE-246: a label is 'pass' only when its evidence is inside the threshold
# ==================================================================================================================================
def prop_not_pass_outside(state, worst, limit, what):
    assert not (state == 'pass' and worst > limit), f'{what}: state pass with evidence {worst:.4g} beyond {limit:.4g}'


@pytest.mark.data
@pytest.mark.fe('FE-208')
def test_tied_bound_exceeded_in_flexion_is_not_labelled_conservative():
    cj = os.path.join(E, 'results', 'method', 'fric', 'compare.json'); need(cj)
    rows = [r for r in json.load(open(cj)) if r.get('window') in ('flexion', 'extension') and r.get('tied_slip_bound_mm') is not None and r.get('fric_translation_mm') is not None]
    excess = max((r['fric_translation_mm'] - r['tied_slip_bound_mm'] for r in rows), default=0.0)
    lab = label('PHY-05'); txt = json.dumps(lab, ensure_ascii=False)
    prop_not_pass_outside(lab['status']['TIED']['state'], excess, 0.0, 'PHY-05 TIED (friction translation above the tied bound)')
    assert not re.search(r'upper bound|上界|保守上限', txt), 'PHY-05 still calls the tied bound an upper bound'
    assert excess > 0, 'no flexion / extension row exceeds the tied bound any more: re-read FE-208'
    assert_catches(prop_not_pass_outside, 'pass', excess, 0.0, 'PHY-05 as labelled before 2026-11-04 04:10')


@pytest.mark.data
@pytest.mark.fe('FE-216')
def test_shear_convergence_label_is_not_pass_while_a_variant_is_outside_tolerance():
    f = os.path.join(E, 'results', 'method', 'numconv', 'e07', 'compare_p062_flexion.json'); need(f)
    rows = [v for v in json.load(open(f)).values() if v.get('tol')]
    worst = max(max(abs(v.get('dev_layer_p99_pct') or 0), abs(v.get('dev_band_p99_pct') or 0)) / (100 * v['tol']) for v in rows)
    prop_not_pass_outside(label('NUM-16')['status']['FRIC']['state'], worst, 1.0, 'NUM-16 FRIC (largest deviation / tolerance)')
    assert worst > 1.0
    assert_catches(prop_not_pass_outside, 'pass', worst, 1.0, 'NUM-16 as written at 04:40 on 2026-11-04')


@pytest.mark.data
@pytest.mark.fe('FE-246')
def test_gpu_cpu_agreement_label_is_not_pass_beyond_its_threshold():
    f = os.path.join(HS, 'figures', 'febio_agreement', 'figure_data.json'); need(f)
    lv = json.load(open(f))['tied_design_level']; worst = max(v['worst']['max'] for v in lv.values() if (v.get('worst') or {}).get('max') is not None)
    lab = label('NUM-11'); thr = float(re.search(r'≤\s*([0-9.eE-]+)', lab['threshold']).group(1))
    prop_not_pass_outside(lab['status']['TIED']['state'], worst, thr, 'NUM-11 TIED (largest relative difference)')
    assert worst > thr
    assert_catches(prop_not_pass_outside, 'pass', worst, thr, "NUM-11 with the 2026-11-02 '<= 0.1 %' pass")


# ==================================================================================================================================
# FE-247: PHY-01 value = what comparison.json gives; pass only when every C3-C4 item is inside 10 %
# ==================================================================================================================================
def phy01_truth(comp):
    items = [(f'{mode}/{k}', v['diff_pct']) for mode, d in comp.items() for k, v in d.items() if v.get('diff_pct') is not None]
    n_in = sum(abs(x) <= 10.0 for _, x in items)
    c34 = all(abs(x) <= 10.0 for k, x in items if 'C3C4' in k or 'C3-C4' in k)
    return n_in, len(items), c34


def prop_phy01(lab, comp):
    n_in, n, c34 = phy01_truth(comp)
    for cfg, s in lab['status'].items():
        assert f'{n_in}/{n}' in s.get('value', ''), f'PHY-01 {cfg}: value {s.get("value", "")[:40]!r}, comparison.json gives {n_in}/{n}'
        assert (s['state'] == 'pass') == c34, f'PHY-01 {cfg}: state {s["state"]}, C3-C4 items all within 10 %: {c34}'


@pytest.mark.data
@pytest.mark.fe('FE-247')
def test_phy01_value_and_state_follow_the_comparison_file():
    f = os.path.join(HS, 'validation', 'results', 'comparison.json'); need(f)
    comp = json.load(open(f)); lab = label('PHY-01')
    prop_phy01(lab, comp)
    old = dict(lab, status={c: dict(s, value=s['value'].replace(f'{phy01_truth(comp)[0]}/{phy01_truth(comp)[1]}', '18/22')) for c, s in lab['status'].items()})
    assert_catches(prop_phy01, old, comp)
    bad = json.loads(json.dumps(comp)); bad['extension']['facet_force_C3C4']['diff_pct'] = 12.0
    assert_catches(prop_phy01, lab, bad)


# ==================================================================================================================================
# FE-245 / FE-253: a withdrawn statement appears in a current document only with its retraction
# ==================================================================================================================================
def segments(txt): return [s for s in re.split(r'[｜。\n]', txt) if s.strip()]


RETRACT = ('撤回', '更正', 'retracted', 'withdrawn', '錯')


def prop_claim_only_with_retraction(texts, must_all, claim):
    """Every segment of a current document that names all of `must_all` and matches `claim` also says it was retracted."""
    hits = [s.strip()[:160] for t in texts for s in segments(t) if all(m in s for m in must_all) and re.search(claim, s) and not any(r in s for r in RETRACT)]
    assert not hits, f'withdrawn statement without its retraction: {hits[:2]}'


def current_texts():
    return [open(d, encoding='utf-8').read() for d in DOCS if os.path.exists(d)]


@pytest.mark.data
@pytest.mark.fe('FE-245')
# Fixed 2026-12-08: the NUM-17 FRIC value carries the correction marker next to the withdrawn wording.
def test_identical_inputs_are_never_described_as_differing_in_amplitude():
    f3 = os.path.join(AL, 'physio_fric3'); need(f3)
    for a, b in (('p077', 'p139'), ('p100', 'p142')):
        assert open(os.path.join(f3, a + '_params.json'), 'rb').read() == open(os.path.join(f3, b + '_params.json'), 'rb').read(), f'{a} / {b} inputs differ: re-read FE-245'
    for pair in (('p077', 'p139'), ('p100', 'p142')): prop_claim_only_with_retraction(current_texts(), pair, r'振幅不同|only (in )?the (prescribed )?amplitude|amplitude differs')


@pytest.mark.fe('FE-245')
@pytest.mark.fe('FE-253')
def test_retraction_check_catches_a_bare_withdrawn_statement():
    assert_catches(prop_claim_only_with_retraction, ['NUM-17：p077 0.456 vs p139 0.634（相同設計參數，振幅不同）'], ('p077', 'p139'), r'振幅不同')
    prop_claim_only_with_retraction(['p077 / p139 相同輸入（複本）'], ('p077', 'p139'), r'振幅不同')
    assert_catches(prop_claim_only_with_retraction, ['1e-6 密度使平移偏低 12–26 %'], ('12',), r'(密度|density).*12\s*[–-]\s*26|12\s*[–-]\s*26.*(密度|density)')


@pytest.mark.data
@pytest.mark.fe('FE-253')
def test_density_conclusion_appears_only_as_retracted():
    prop_claim_only_with_retraction(current_texts(), ('12',), r'(密度|density).*12\s*[–-]\s*26|12\s*[–-]\s*26.*(密度|density)')


# ==================================================================================================================================
# FE-376: a label whose evidence changed after its date is stale, whatever its state (known open gap)
# ==================================================================================================================================
h33 = load_module(os.path.join(P, 'scripts', '8_audit', 'h33_capability_audit.py'))
T0 = datetime(2026, 11, 10, 12, 0, 0)


def evidence_case(root, state, ev_minutes):
    ev = os.path.join(root, 'ev.json'); open(ev, 'w').write('{}'); ts = (T0 + timedelta(minutes=ev_minutes)).timestamp(); os.utime(ev, (ts, ts))
    ck = h33.Check('X-01', 'NUM', 'f', 'check', True, ['FRIC'], ['C'], {'FRIC': {'state': state, 'date': T0.isoformat(timespec='minutes')}}, {'evidence': ['ev.json']})
    reg = types.SimpleNamespace(components={'C': h33.Component('C', 'component', ['unused'], _mtime=(T0 - timedelta(days=3)).timestamp())}, restrictions={})
    return ck, reg


def prop_evidence_change_makes_stale(result, root, state, ev_minutes):
    ck, reg = evidence_case(root, state, ev_minutes); got = result(ck, 'FRIC', reg)[0]
    want = 'stale' if ev_minutes > 0 and state in ('pass', 'partial') else state     # a fail label stays fail (PI 2026-12-08, item 27(g); GUARD-H33-STALE)
    assert got == want, f'{state} label, evidence changed {ev_minutes} min after the label date: shown {got}'


def reference_result(ck, g, reg):
    """Not production code: the component rule of h33 plus the evidence mtimes (shows that the property can be met)."""
    st_ = ck.status[g]; t = h33.parse_date(st_['date'])
    ev = [e for e in ck.raw.get('evidence', []) if os.path.exists(os.path.join(h33.P, e)) and os.path.getmtime(os.path.join(h33.P, e)) > t]
    s, newer = ck.result(g, reg)
    return ('stale' if ev and st_['state'] in ('pass', 'partial') else s), newer + ev


@pytest.mark.fe('FE-376')
# Fixed 2026-12-08 (PI pending item 27(g)): Check.result also compares the evidence result files with the label date. A fail label stays
# fail (the scorecard never shows a fail label as better because it is old), so the property covers pass / partial for the 'stale' part.
@settings(max_examples=20)
@given(state=st.sampled_from(['pass', 'partial', 'fail']), ev=st.integers(1, 20000))
def test_label_whose_evidence_changed_is_stale(tmp_path, monkeypatch, state, ev):
    monkeypatch.setattr(h33, 'P', str(tmp_path)); prop_evidence_change_makes_stale(lambda ck, g, reg: ck.result(g, reg), str(tmp_path), state, ev)


@pytest.mark.fe('FE-376')
def test_evidence_staleness_property_catches_a_label_only_reader(tmp_path, monkeypatch):
    monkeypatch.setattr(h33, 'P', str(tmp_path))
    assert_catches(prop_evidence_change_makes_stale, lambda ck, g, reg: (ck.status[g]['state'], []), str(tmp_path), 'pass', 60)   # 'pass' since 2026-12-08: a fail label stays fail


@pytest.mark.fe('FE-376')
@settings(max_examples=20)
@given(state=st.sampled_from(['pass', 'partial', 'fail']), ev=st.integers(-20000, 20000).filter(lambda x: x != 0))
def test_evidence_staleness_property_can_be_met(tmp_path, monkeypatch, state, ev):
    monkeypatch.setattr(h33, 'P', str(tmp_path)); prop_evidence_change_makes_stale(reference_result, str(tmp_path), state, ev)


# ==================================================================================================================================
# FE-507: reconfirmed.date is a full timestamp
# ==================================================================================================================================
def date_only_reconfirmations(checks):
    return [(c['id'], g, s['reconfirmed'].get('date')) for c in checks for g, s in c.get('status', {}).items()
            if s.get('reconfirmed') and 'T' not in (s['reconfirmed'].get('date') or '')]


def prop_full_timestamps(checks):
    bad = date_only_reconfirmations(checks)
    assert not bad, f'{len(bad)} reconfirmed dates without a time (h33 parse_date reads them as 23:59:59, hiding same-day edits): {bad[:4]}'


@pytest.mark.fe('FE-507')
def test_date_only_reconfirmation_hides_a_same_day_edit():
    """The mechanism behind the rule: a component edited at 15:00 on the day of a date-only reconfirmation is not shown stale."""
    st_ = {'state': 'pass', 'date': '2026-11-03T10:00', 'reconfirmed': {'date': '2026-11-04', 'note': 'x'}}
    ck = h33.Check('X-01', 'NUM', 'f', 'check', True, ['TIED'], ['C'], {'TIED': st_}, {})
    reg = types.SimpleNamespace(components={'C': h33.Component('C', 'c', ['unused'], _mtime=datetime(2026, 11, 4, 15, 0).timestamp())}, restrictions={})
    assert ck.result('TIED', reg)[0] == 'pass'                                  # hidden: the reason for full timestamps
    st_['reconfirmed']['date'] = '2026-11-04T09:00'; assert ck.result('TIED', reg)[0] == 'stale'
    assert_catches(prop_full_timestamps, [{'id': 'X-01', 'status': {'TIED': st_ | {'reconfirmed': {'date': '2026-11-04'}}}}])


@pytest.mark.data
@pytest.mark.fe('FE-507')
# Fixed 2026-12-08: the eight date-only reconfirmation stamps were completed as T00:00 (the most conservative time of that day).
def test_every_reconfirmed_date_is_a_full_timestamp():
    need(LABELS); prop_full_timestamps(json.load(open(LABELS))['checks'])


# ==================================================================================================================================
# FE-420 / FE-470: a step-size arm is a step test only if the solver actually took smaller steps
# ==================================================================================================================================
def increments(log, a=3.5, b=1e9):
    ts = [float(x) for x in re.findall(r'converged at time : ([\d.eE+-]+)', open(log, errors='ignore').read())]
    return [(t0, t1 - t0) for t0, t1 in zip(ts, ts[1:]) if t1 > t0 and t0 >= a - 1e-9 and t1 <= b + 1e-6]


def prop_half_step_hold(arm, dt):
    """Largest converged step in the hold segment t 3.95-4.4 of every window log of a half-step arm <= the requested step."""
    big = {k: max(d for _, d in inc) for k, inc in arm.items() if inc and max(d for _, d in inc) > dt * 1.001 + 1e-5}
    assert not big, f'half-step arm (dt {dt}): hold steps larger than requested: {big}'


HOLD = {'pilot_holdQR': 0.025}                                   # true half-step arm (DECISIONS 2026-11-18, dtmax_windows [[3.9, 3.91, 0.05], [4.4, 4.5, 0.025]])


@pytest.mark.data
@pytest.mark.fe('FE-420')
def test_half_step_arm_takes_half_steps_in_the_hold():
    logs = {s: {f'{p}/{w}': os.path.join(AL, s, p, 'w_' + w, 'case.log') for p in ('p062', 'p139') for w in ('extension', 'flexion')} for s in ('pilot_holdQR', 'pilot_holdRh', 'pilot_holdR')}
    need(*[f for d in logs.values() for f in d.values()])
    inc = {s: {k: increments(f, 3.95, 4.4) for k, f in d.items()} for s, d in logs.items()}
    for s, dt in HOLD.items():
        prop_half_step_hold(inc[s], dt)
        ref = max(d for v in inc['pilot_holdR'].values() for _, d in v); arm = max(d for v in inc[s].values() for _, d in v)
        assert arm <= 0.6 * ref, f'{s}: largest hold step {arm} is not about half of the reference arm {ref}'
    assert_catches(prop_half_step_hold, inc['pilot_holdRh'], 0.025)          # the window_dt 0.025 arm run as the half-step test


def prop_step_arm(arm, ref, end):
    """Median step of the arm <= 0.5 x the median step of the reference arm over the time segment both cover (t 3.5 ... end)."""
    a = statistics.median(d for _, d in arm); r = statistics.median(d for t, d in ref if t + d <= end + 1e-9)
    assert a <= 0.5 * r, f'step arm median {a:.5f} s vs reference {r:.5f} s over t 3.5-{end:.3f}: not a step test'


@pytest.mark.data
@pytest.mark.fe('FE-470')
def test_small_step_cycle_arm_takes_smaller_steps_than_the_reference():
    pairs = {p: (os.path.join(AL, 'pilot_cyc3vdt', p, 'w_flexion', 'case.log'), os.path.join(AL, 'pilot_cyc3vr', p, 'w_flexion', 'case.log')) for p in ('p062', 'p124')}
    need(*[f for v in pairs.values() for f in v])
    for p, (fa, fr) in pairs.items():
        arm, ref = increments(fa), increments(fr); end = max(t + d for t, d in arm)
        prop_step_arm(arm, ref, end)
        assert_catches(prop_step_arm, [(t, min(d, 0.025)) for t, d in ref], ref, 9.5)     # the dtmax 0.025 arm: the auto stepper was already below it
