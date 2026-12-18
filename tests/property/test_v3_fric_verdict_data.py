"""Friction verdicts: the rules of the script body of biocage-evo/ops/fric_compare.py, checked on its result files.

The verdict rules (which window row wins a (design, window) slot, the production-law fallback, the mu 0.3 bookkeeping, the
replicate groups) are statements of the script body: they cannot be executed without running the script, which scans the run
tree and rewrites the results. Each rule is therefore written once as a check on the DATA (verdicts.json together with the
window rows of compare.json) and applied to
  - the result files on disk (the rule must hold; the number of records it applied to is asserted, so an empty population is seen),
  - a small in-memory example with the original mistake (the check must fail there: `assert_catches`).
The frozen mu 0.35 verdict file (verdicts_mu035_2026-11-20.json) is checked too where it holds records the current file lacks
(inherited and unified replicate members).

Fixed errors behind these checks (DECISIONS 2026-11-10 .. 2026-11-22):
  FE-344  a window of the reference set without a result let the superseded production-law row win unflagged (p036 / p148 passed);
  FE-385  the winner of a window ignored whether a row reached an evaluation point (a failed route-E row would displace a usable row);
  FE-361  the first-increment pattern vetoed the production-law fallback (p036 flexion stayed without a verdict);
  FE-472  a mu 0.3 row that reached no evaluation point took the slot and displaced the fallback (p095 / p104 turned open);
  FE-468  an unusable mu 0.3 window fell back silently to the mu 0.35 result;       FE-469  mu03_not_run ignored the 1 mm limit;
  FE-467 / FE-489  the friction coefficient of a verdict window was not on record per window;
  FE-359 / FE-394  the fallback margin of another population was applied, its basis did not state the approximation;
  FE-398  a design's insertion process was derived from windows of an old set that are not required (p109 counted twice);
  FE-356 / FE-357  the insertion-stopped scans overwrote designs that had window rows / had no process-G record;
  FE-358  placeholder rows without case_dir;
  FE-360 / FE-381 / FE-386 / FE-404 / FE-405 / FE-406 / FE-409 / FE-413  replicate (identical-deck) groups: one result per deck,
          own result kept under own keys, boundary grey only for posterior-limit fails within the noise band, signed posterior.
The bands (BOUNDARY, REPL_NOISE) and the limits are read from the program; no check and no example here fixes their values.
"""
import copy, glob, json, os, re
import pytest
from _harness import E, HS, RES, extract, assert_catches

C = extract(os.path.join(E, 'ops', 'fric_compare.py'),
            ['SETS', 'MU03_SETS', 'SMALL_STEP_SETS', 'G56_SETS', 'MU', 'BOUNDARY', 'STICK_SETS', 'FALLBACK_SRC', 'FALLBACK_ONLY', 'REPL_NOISE', 'GREY_LO', 'GREY_HI', 'RANK', 'LIM_ANY', 'REQ'],
            allow_calls=('MU', 'RANK', 'BOUNDARY', 'REPL_NOISE'))
# 2026-12-15 (QA D-20261215-12): small-step windows (pending item 39 b, MU03_DT_STEP 通過) hold whitelisted mu 0.3 slots; they are stick-law
# route-E windows at mu 0.3 outside SETS (they never compete by RANK; fric_compare.py places them after the ranking, flag small_step).
SMALL = tuple(C.SMALL_STEP_SETS); G56 = tuple(C.G56_SETS); MU_ALL = dict(C.MU, **{s: 0.3 for s in SMALL + G56})
# 2026-12-18 (G56 switch-over, PI pending item 56): process-G windows hold BOTH required slots of a switched design, flag g56 (source, replaced slot)
ROUTE_E = tuple(s for s in C.FALLBACK_SRC if s.endswith('r'))            # stick-law sets with the relative window drive that have a fallback source
OWN_ONLY = ('open_reason', 'computability', 'soft_face_locking', 'soft_face_locking_evidence', 'soft_face_locking_note', 'first_increment_pattern')
ORDER = {'fail': 0, 'grey': 1, 'pass': 2}
AL = os.path.join(HS, 'al_v2')
pytestmark = pytest.mark.data


def load(rel):
    path = os.path.join(RES, rel)
    if not os.path.exists(path): pytest.skip(f'result file {rel} is absent')
    with open(path) as f: return json.load(f)


def designs(verd): return {p: d for p, d in verd.items() if not p.startswith('_')}
def reached(r): return bool(r.get('fric_reached') or r.get('rom_reached'))
def own_wins(d): return {w: x for w, x in (d.get('windows') or {}).items() if not x.get('inherited_from')}


def read_out(x):
    """(signed posterior, in-plane translation) of a verdict window at its evaluation point."""
    if x.get('eval_point') == '1.5Nm': return x.get('post_at_1p5Nm'), x.get('u_h_at_1p5Nm')
    if x.get('eval_point') == 'ROM': return x.get('post_at_rom'), x.get('u_h_at_rom')
    return None, None


def by_window(rows):
    out = {}
    for r in rows: out.setdefault((r['design'], r['window']), []).append(r)
    return out


# ---- the checks, written once (each returns the number of records it applied to) -------------------------------------------------
def check_verdict_follows_its_windows(verd):
    """PI rule: a window above a limit -> fail; else a required window without an evaluation point -> open; else grey zone -> grey; else pass."""
    n = 0
    for p, d in designs(verd).items():
        v = d.get('own_verdict', d['verdict']); wins = d.get('windows') or {}; exceed, grey = [], []
        for w, x in wins.items():
            n += 1
            assert x.get('set') in C.SETS or (x.get('set') in SMALL and x.get('small_step')) or (x.get('set') in G56 and x.get('g56')), f'{p} {w}: no source set on record'
            assert bool(x['usable']) == (x['eval_point'] is not None), f'{p} {w}: usable {x["usable"]} with evaluation point {x["eval_point"]}'
            post, uh = read_out(x)
            if not x['usable']:
                assert not x.get('bad') and not x.get('grey'), f'{p} {w}: a window marked unusable supplies a verdict value'; continue
            assert post is not None and uh is not None, f'{p} {w}: usable window without a read-out at its evaluation point'
            if uh > C.LIM_ANY or post > C.GREY_HI: exceed.append(w)
            elif C.GREY_LO <= post <= C.GREY_HI: grey.append(w)
        missing = [w for w in C.REQ if not (wins.get(w) or {}).get('usable')]
        want = 'fail' if exceed else ('open' if missing else ('grey' if grey else 'pass'))
        assert v == want, f'{p}: verdict {v}, but its windows give {want} (above a limit {exceed}, no evaluation point {missing}, grey zone {grey})'
    return n


def check_no_unflagged_superseded_row(verd, rows):
    """FE-344: where a stick-law row exists in ANY form (also a no-result placeholder), a production-law row holds the slot only as a flagged fallback."""
    bw = by_window(rows); n = 0
    for p, d in designs(verd).items():
        for w, x in own_wins(d).items():
            stick = [r for r in bw.get((p, w), []) if r['set'] in C.STICK_SETS]
            if not stick: continue
            n += 1
            if x['set'] in C.STICK_SETS or x['set'] in SMALL or x['set'] in G56: continue
            fb = x.get('fallback')
            only_mu03 = all(r['set'] in C.MU03_SETS for r in stick) and any(str(s).startswith(w + ':') for s in d.get('mu03_not_computable', []))
            assert (fb and fb.get('source') and fb.get('margin_mm')) or only_mu03, \
                f'{p} {w}: production-law row of {x["set"]} holds the slot unflagged although a stick-law row exists ({sorted({r["set"] for r in stick})})'
    return n


def check_usable_stick_row_wins(verd, rows):
    """FE-385 / FE-472: a stick-law row that reached an evaluation point always holds the slot (the highest-ranked such row); a row that reached none never displaces it."""
    bw = by_window(rows); n = 0
    for p, d in designs(verd).items():
        for w, x in own_wins(d).items():
            if x['set'] in C.MU03_SETS: assert x['usable'], f'{p} {w}: a mu 0.3 row that reached no evaluation point holds the slot'
            if x['set'] in SMALL:
                assert x['usable'] and x.get('small_step'), f'{p} {w}: a small-step slot without an evaluation point or without its flag'
                assert not any(r['set'] in C.MU03_SETS and reached(r) for r in bw.get((p, w), [])), f'{p} {w}: small-step slot although a production-step mu 0.3 window reached an evaluation point'
                n += 1; continue
            if x['set'] in G56:   # G56 whole-design switch: both required windows from process G, each with an evaluation point and its provenance
                assert x['usable'] and (x.get('g56') or {}).get('source'), f'{p} {w}: a G56 slot without an evaluation point or without its source'
                assert all((own_wins(d).get(r_) or {}).get('set') in G56 for r_ in C.REQ), f'{p}: G56 switch of {w} only - the rule switches the whole design'
                n += 1; continue
            good = [r for r in bw.get((p, w), []) if r['set'] in C.STICK_SETS and 'note' not in r and reached(r)]
            if not good: continue
            n += 1; top = max(good, key=lambda r: C.RANK[r['set']])
            assert x['usable'] and not x.get('fallback') and x['set'] == top['set'], \
                f'{p} {w}: slot held by {x["set"]} (usable {x["usable"]}, fallback {bool(x.get("fallback"))}) although {top["set"]} reached an evaluation point'
    return n


def check_fallback_depends_only_on_the_production_law_row(verd, rows):
    """FE-361: an unusable stick-law window keeps its slot ONLY when the production-law restart of the same checkpoint reached no evaluation point either."""
    bw = by_window(rows); n = 0
    for p, d in designs(verd).items():
        for w, x in own_wins(d).items():
            fb = x.get('fallback')
            if fb:
                n += 1
                assert x['usable'] and x['set'] in C.FALLBACK_SRC.values() and C.FALLBACK_SRC.get(fb['superseded']['set']) == x['set'], f'{p} {w}: fallback from the wrong source'
                assert isinstance(fb.get('first_increment_pattern'), bool), f'{p} {w}: the first-increment pattern of the superseded window is not on record'
            elif x['set'] in C.FALLBACK_SRC and not x['usable']:
                n += 1; src = C.FALLBACK_SRC[x['set']]
                alt = [r for r in bw.get((p, w), []) if r['set'] == src and 'note' not in r and reached(r)]
                assert not alt, f'{p} {w}: the {x["set"]} window reached no evaluation point and the usable production-law row of {src} was not taken as fallback'
    return n


def check_fallback_margin(verd, rows):
    """FE-359 / FE-394: the margin added is the one of the fallback's own source, never smaller than the margin it derives from; the basis states the approximation."""
    meta = verd['_meta']; mm = meta['fallback_margin_mm']; bw = by_window(rows); n = 0
    assert set(mm) == set(C.FALLBACK_SRC.values()) and set(meta['margin_basis']) == set(mm), 'a fallback source has no margin or no basis on record'
    assert mm['physio_relG_pl'] >= mm['physio_fric3'], 'the process-G margin is smaller than the production-checkpoint margin it derives from'
    for p, d in designs(verd).items():
        for w, x in own_wins(d).items():
            fb = x.get('fallback')
            if not fb: continue
            n += 1
            assert fb['margin_mm'] == mm[x['set']], f'{p} {w}: margin {fb["margin_mm"]} is not the margin measured for its source {x["set"]} ({mm[x["set"]]})'
            assert fb.get('margin_basis'), f'{p} {w}: fallback without margin_basis'
            src = [r for r in bw.get((p, w), []) if r['set'] == x['set'] and 'note' not in r]
            if src:
                raw = src[0]['fric_posterior_mm'] if x['eval_point'] == '1.5Nm' else src[0]['post_at_rom']
                assert abs(read_out(x)[0] - (raw + mm[x['set']])) < 1e-9, f'{p} {w}: the verdict read-out is not the production-law read-out plus the margin'
            if fb['superseded']['set'] in ROUTE_E:
                assert 'approximation' in fb['margin_basis'], f'{p} {w}: margin measured on joint-driven pairs, used on a route-E window, without the word approximation'
    return n


def check_mu_bookkeeping(verd, rows):
    """FE-467 / FE-468 / FE-469 / FE-489: mu per window = the mu of its own set; a design not fully on the official mu says so, per window, with the reason."""
    meta = verd['_meta']; mu0 = meta['mu_official']; bw = by_window(rows); n = dict(windows=0, off_official=0, not_computable=0, not_run=0)
    assert mu0 == 0.3 and 'mu_shift_max_mm' in meta and 'mu_shift_uh_max_mm' in meta
    for p, d in designs(verd).items():
        wins = d.get('windows') or {}
        if not wins: continue
        for w, x in wins.items():
            n['windows'] += 1
            assert x.get('mu') == MU_ALL[x['set']], f'{p} {w}: mu {x.get("mu")} on record, its set {x["set"]} ran at {MU_ALL[x["set"]]}'
            assert not x.get('mu035') or x['mu035']['set'] not in C.MU03_SETS, f'{p} {w}: the kept mu 0.35 read-out comes from a mu 0.3 set'
        mus = sorted({wins[w]['mu'] for w in C.REQ if w in wins})
        assert d.get('mu_basis') == (mus[0] if len(mus) == 1 else mus), f'{p}: mu_basis {d.get("mu_basis")} does not name the coefficients of its required windows {mus}'
        for w in C.REQ:
            x = wins.get(w)
            if not x or not x['usable'] or x['mu'] == mu0: continue
            n['off_official'] += 1; post, uh = read_out(x)
            if any(r['set'] in C.MU03_SETS for r in bw.get((p, w), [])):
                n['not_computable'] += 1
                assert any(str(s).startswith(w + ':') for s in d.get('mu03_not_computable', [])), f'{p} {w}: judged on mu {x["mu"]} although a mu 0.3 window exists, without the flag mu03_not_computable'
            else:
                sp, su = meta['mu_shift_max_mm'], meta['mu_shift_uh_max_mm']
                near = (sp and post > 0 and any(post < L - C.BOUNDARY <= post + sp for L in (C.GREY_LO, C.GREY_HI))) or (su and uh < C.LIM_ANY - C.BOUNDARY <= uh + su)
                if near:
                    n['not_run'] += 1
                    assert any(str(s).startswith(w + '@') for s in d.get('mu03_not_run', [])), f'{p} {w}: the largest observed mu shift moves post {post:.3f} / u_h {uh:.3f} to a limit, without the flag mu03_not_run'
    return n


def check_insertion_process(verd):
    """FE-398: the design's insertion process comes from its REQUIRED windows only; every design is in exactly one process group."""
    n = 0
    for p, d in designs(verd).items():
        wins = d.get('windows') or {}
        procs = {wins[w].get('insertion_process') for w in C.REQ if w in wins and wins[w].get('insertion_process')}
        if len(procs) == 1:
            n += len({x.get('insertion_process') for x in wins.values()}) > 1
            assert d.get('insertion_process') == next(iter(procs)), f'{p}: insertion_process {str(d.get("insertion_process"))[:60]} is not the process of its required windows'
        assert isinstance(d.get('insertion_process'), str) or len(procs) != 1, f'{p}: counted in more than one process group'
    return n


def check_insertion_stopped_records(verd, rows):
    """FE-356 / FE-357: a design with window rows is never replaced by an 'insertion stopped' record; such a record is open and says where and when it stopped."""
    slot = {r['design'] for r in rows if r['set'] not in C.FALLBACK_ONLY and not (r['set'] in C.MU03_SETS and not reached(r))}
    ds = designs(verd); n = dict(with_rows=0, stopped=0)
    for p in sorted(slot):
        n['with_rows'] += 1
        assert p in ds and ds[p].get('windows') and 'stop_phase' not in ds[p], f'{p}: has window rows, but its record is an insertion-stopped record (or missing)'
    for p, d in ds.items():
        if d.get('windows'): continue
        n['stopped'] += 1
        assert d['verdict'] == 'open' and d.get('computability') is True and sorted(d.get('missing', [])) == sorted(C.REQ), f'{p}: insertion-stopped record is not open / not marked not computable'
        assert isinstance(d.get('t_end'), float) and d.get('case_dir') and d.get('open_reason') and d.get('stop_phase'), f'{p}: insertion-stopped record without stop time, run directory or phase'
        assert 'insertion stopped' in str(d.get('insertion_process')), f'{p}: insertion-stopped record without the process of its set'
        if d['stop_phase'] == 'G_insertion': assert d['insertion_process'].startswith('G (insertion stopped') and d['t_end'] < 3.499, f'{p}: process-G insertion stopped at t {d["t_end"]}, its record does not carry the process-G provenance'
        else: assert d['insertion_process'].startswith('production')
    return n


def check_stopped_insertions_have_a_record(stopped, ds):
    """FE-357: stopped = [(design, last log time)] of process-G insertions that ended with an error before the windows. Each design has a
    verdict record: its windows (from another run directory), or an insertion-stopped record of process G."""
    for p, t in stopped:
        assert p in ds and (ds[p].get('windows') or str(ds[p].get('insertion_process', '')).startswith('G (insertion stopped')), f'{p}: process-G insertion stopped at t {t}, no verdict record of process G'
    return len(stopped)


def check_rows_carry_their_run_dir(rows):
    """FE-358: every row, placeholders included, names its run directory and its provenance."""
    for r in rows:
        assert r.get('case_dir') and r.get('set') and r.get('window'), f'row without case_dir / set / window: {dict(list(r.items())[:5])}'
        assert 'insertion_process' in r and 'window_law' in r, 'row without provenance keys'
    return sum('note' in r for r in rows)


def groups_of(verd):
    g = {}
    for p, d in designs(verd).items():
        if d.get('replicates'): g.setdefault(d['replicates']['deck_sha256'], set()).update([p] + list(d['replicates']['designs']))
    return {h: sorted(ps) for h, ps in g.items()}


def check_replicate_groups(verd):
    """FE-381 / FE-386 / FE-404 / FE-405 / FE-406 / FE-409 / FE-413: an identical-deck group carries ONE friction result."""
    ds = designs(verd); n = dict(groups=0, inherited=0, unified=0, boundary=0, grey_entries=0)
    for h, ps in groups_of(verd).items():
        n['groups'] += 1; own = {p: ds[p].get('own_verdict', ds[p]['verdict']) for p in ps}
        computed = [p for p in ps if ds[p]['verdict'] in ORDER]
        assert len({ds[p]['verdict'] for p in computed}) <= 1, f'deck {h}: identical decks carry different verdicts { {p: ds[p]["verdict"] for p in ps} }'
        for p in ps:
            d = ds[p]; rep = d['replicates']
            assert not (d['verdict'] == 'open' and d.get('soft_face_locking') and computed), f'{p}: not computable, although its identical deck {computed} was computed (no inheritance)'
            # FE-409: consistent = the members' OWN computed verdicts agree
            assert rep['own_verdicts'] == own and rep['verdicts'] == {q: ds[q]['verdict'] for q in ps}, f'{p}: replicates record does not show the members\' verdicts'
            assert rep['consistent'] == (len(set(own.values())) == 1), f'{p}: replicates.consistent {rep["consistent"]} with own verdicts {own}'
            assert rep['unified'] == any('own_verdict' in ds[q] for q in ps) and not (rep['unified'] and rep['consistent']), f'{p}: unified / consistent flags contradict the own verdicts'
            if 'own' in d:                                               # FE-386: inherited result; the member's own not-computable keys only under 'own'
                n['inherited'] += 1
                assert str(d.get('verdict_source', '')).startswith('replicate p') and 'replicate-not-reproduced' in (d.get('numerical_flags') or [])
                assert not [k for k in OWN_ONLY if k in d], f'{p}: inherited verdict {d["verdict"]} with its own not-computable keys at top level: {[k for k in OWN_ONLY if k in d]}'
                assert d['own'].get('verdict') == 'open' and all(x.get('inherited_from') for x in d['windows'].values())
            else:
                assert not any(x.get('inherited_from') for x in d['windows'].values()) and not str(d.get('verdict_source', '')).startswith('replicate p')
            if 'own_verdict' in d:                                       # FE-404: imposed verdict; the member's own values only under own_* keys
                n['unified'] += 1
                assert 'own_grey' in d and 'own_reasons' in d and 'replicate-inconsistent' in (d.get('numerical_flags') or []) and str(d.get('verdict_source', '')).startswith('replicate group')
                assert d['reasons'] and all('replicate' in s for s in d['reasons']), f'{p}: imposed verdict, but the reasons do not say so: {d["reasons"]}'
                if d['verdict'] != 'grey': assert 'grey_note' not in d, f'{p}: imposed verdict {d["verdict"]} with a stale grey_note'
            for s in d.get('grey') or []:                                 # FE-413: a grey entry names a SIGNED posterior read-out of the group inside [GREY_LO, GREY_HI + REPL_NOISE]
                n['grey_entries'] += 1; w = s.replace('@', ':').split(':')[0]
                posts = [read_out(ds[q]['windows'][w])[0] for q in ps if w in ds[q]['windows'] and ds[q]['windows'][w]['usable']]
                assert any(C.GREY_LO <= x <= C.GREY_HI + C.REPL_NOISE for x in posts), f"{p}: grey entry '{s[:60]}' but no posterior read-out of {w} in the group is on the limit ({posts})"
        if len({own[p] for p in computed}) > 1:                          # FE-405 / FE-406: the group verdict of disagreeing computed replicates
            spread = 0.0; uh_fail = False
            on_record = [m.group(1) for p in computed for s in ds[p].get('reasons', []) for m in [re.search(r'<= ([0-9.]+)\)', s)] if m and 'replicate group on the limit' in s]
            band = float(on_record[0]) if on_record else C.REPL_NOISE      # the band the file was built with, when the record states it
            for w in C.REQ:
                posts = [abs(read_out(ds[p]['windows'][w])[0] or 0) for p in computed if w in ds[p]['windows'] and ds[p]['windows'][w]['usable']]
                spread = max([spread] + [abs(a - b) for a in posts for b in posts])
            for p in computed:
                if own[p] == 'fail': uh_fail |= any(x['usable'] and read_out(x)[1] > C.LIM_ANY for x in ds[p]['windows'].values())
            worst = min((own[p] for p in computed), key=ORDER.get)
            on_limit = spread <= band and not uh_fail and (worst == 'fail' or 'grey' in own.values())
            want = 'grey' if on_limit else worst; n['boundary'] += on_limit
            for p in computed:
                assert ds[p]['verdict'] == want, f'deck {h}: group verdict {ds[p]["verdict"]} for {p}; own verdicts {own}, posterior spread {spread:.4f} mm, any-direction fail {uh_fail} -> {want}'
    return n


def check_grey_designs_carry_the_note(verd):
    n = 0
    for p, d in designs(verd).items():
        if d['verdict'] == 'grey': n += 1; assert d.get('grey_note'), f'{p}: grey design without the analysis-only note (grey_note)'
    return n


def check_deck_group_classes(verd, classes):
    """FE-360: a design-level class is the same for every member of an identical-deck group; a class that differs is a numerical / platform label."""
    cls_of = {p: c for c, ps in classes.items() for p in ps}; n = 0
    assert 'DESIGN/soft-face-locking' not in classes, 'the retracted class DESIGN/soft-face-locking is in use'
    for h, ps in groups_of(verd).items():
        got = {p: cls_of[p] for p in ps if p in cls_of}; design_level = {c for c in got.values() if not c.startswith('[')}
        n += 1
        assert len(design_level) <= 1, f'deck {h}: identical decks carry different design-level classes {got}'
    return n


# ---- the result files must satisfy the checks ---------------------------------------------------------------------------------------
@pytest.mark.fe('FE-344')
@pytest.mark.fe('FE-489')
def test_verdict_follows_the_windows_on_record():
    assert check_verdict_follows_its_windows(load('fric/verdicts.json')) > 100
    old = os.path.join(RES, 'fric', 'verdicts_mu035_2026-11-20.json')
    if os.path.exists(old): assert check_verdict_follows_its_windows(json.load(open(old))) > 100


@pytest.mark.fe('FE-344')
def test_no_superseded_row_holds_a_slot_unflagged():
    assert check_no_unflagged_superseded_row(load('fric/verdicts.json'), load('fric/compare.json')) > 100


@pytest.mark.fe('FE-385')
@pytest.mark.fe('FE-472')
def test_a_row_that_reached_an_evaluation_point_holds_the_slot():
    assert check_usable_stick_row_wins(load('fric/verdicts.json'), load('fric/compare.json')) > 100


@pytest.mark.fe('FE-361')
@pytest.mark.fe('FE-472')
def test_fallback_is_decided_by_the_production_law_row_only():
    assert check_fallback_depends_only_on_the_production_law_row(load('fric/verdicts.json'), load('fric/compare.json')) >= 1


@pytest.mark.fe('FE-359')
@pytest.mark.fe('FE-394')
def test_fallback_margin_is_the_margin_of_its_source():
    verd = load('fric/verdicts.json'); n = check_fallback_margin(verd, load('fric/compare.json'))
    if n == 0:   # 2026-12-15 (QA D-20261215-12): the last two fallback slots (p095 / p104 extension) became small-step slots (pending item 39 b)
        repl = [(p, w) for p, d in designs(verd).items() for w, x in own_wins(d).items() if ((x.get('small_step') or {}).get('replaced') or {}).get('fallback')]
        assert repl, 'no fallback window and no small-step slot that replaced one: the data check would pass vacuously'
        pytest.skip(f'no fallback window holds a slot in the live data ({repl} are small-step slots now); the rule stays covered by the fixtures of test_checks_catch_the_original_errors')


@pytest.mark.fe('FE-467')
@pytest.mark.fe('FE-468')
@pytest.mark.fe('FE-469')
@pytest.mark.fe('FE-489')
def test_friction_coefficient_is_on_record_per_window_and_flagged_when_not_official():
    n = check_mu_bookkeeping(load('fric/verdicts.json'), load('fric/compare.json'))
    assert n['windows'] > 100, n            # n['not_run'] is 0 on the 2026-11-22 files: that branch is shown by the counter-example only
    if n['not_computable'] == 0:            # 2026-12-18: the last such slot (p079 extension, mu 0.35) became a G56 process-G slot (PI pending item 56)
        verd = load('fric/verdicts.json')
        g = [(p, w) for p, d in designs(verd).items() for w, x in own_wins(d).items() if not str(((x.get('g56') or {}).get('replaced') or {}).get('set') or 'pilot_mu03').startswith('pilot_mu03')]
        assert g, n
        pytest.skip(f'no not-computable mu 0.3 window in the live data (G56 replaced the mu 0.35 slots {g}); the branch stays covered by the counter-example')


@pytest.mark.fe('FE-489')
@pytest.mark.fe('FE-467')
def test_window_mu_equals_the_coefficient_of_its_run_directory():
    """Fixed sample: per window set the first two verdict windows (at most 20 run directories); the deck parameters are in case.json."""
    if not os.path.isdir(AL): pytest.skip('run tree al_v2 is absent')
    verd = load('fric/verdicts.json'); seen, n = {}, 0
    for p, d in sorted(designs(verd).items()):
        for w, x in sorted(own_wins(d).items()):
            if seen.get(x['set'], 0) >= 2 or n >= 20: continue
            f = os.path.join(AL, x['set'], x['case_dir'], 'case.json')
            if not os.path.exists(f): continue
            seen[x['set']] = seen.get(x['set'], 0) + 1; n += 1
            assert json.load(open(f))['params']['mu'] == x['mu'], f'{p} {w}: window mu {x["mu"]} differs from the deck parameter of {x["set"]}/{x["case_dir"]}'
    if not n: pytest.skip('no run directory of the sample is on disk')


@pytest.mark.fe('FE-398')
def test_insertion_process_comes_from_the_required_windows():
    assert check_insertion_process(load('fric/verdicts.json')) >= 1       # p109: old lateral-bending / rotation rows of another process


@pytest.mark.fe('FE-356')
@pytest.mark.fe('FE-357')
def test_insertion_stopped_records_never_replace_designs_with_window_rows():
    n = check_insertion_stopped_records(load('fric/verdicts.json'), load('fric/compare.json'))
    assert n['with_rows'] > 50, n                                        # n['stopped'] is 0 on the 2026-11-22 files (every insertion was rerun with process G)


@pytest.mark.fe('FE-357')
def test_stopped_process_g_insertions_have_a_verdict_record():
    """Fixed sample: the first 20 run directories of physio_relG. A run whose log ends with an error before the windows (t < 3.499)
    must have a verdict record: its windows from another run directory, or an insertion-stopped record of process G."""
    dirs = sorted(glob.glob(os.path.join(AL, 'physio_relG', 'p*_gpu*')))[:20]
    if not dirs: pytest.skip('run directories of physio_relG are absent')
    ds = designs(load('fric/verdicts.json')); stopped = []
    for rd in dirs:
        lg = os.path.join(rd, 'case.log')
        if not os.path.exists(lg): continue
        with open(lg, 'rb') as f:
            f.seek(max(0, os.path.getsize(lg) - 400000)); txt = f.read().decode('utf-8', 'ignore')
        tt = [s.split()[0] for s in txt.split('Time = ')[1:]]
        if 'E R R O R' not in txt[-4000:] or not tt or float(tt[-1]) >= 3.499: continue
        stopped.append((os.path.basename(rd)[:4], float(tt[-1])))
    check_stopped_insertions_have_a_record(stopped, ds)


@pytest.mark.fe('FE-358')
def test_every_row_names_its_run_directory():
    rows = load('fric/compare.json'); assert check_rows_carry_their_run_dir(rows) >= 1
    if not os.path.isdir(AL): return
    notes = sorted((r['set'], r['case_dir'], r['window']) for r in rows if 'note' in r)[:12]       # fixed sample of placeholder rows
    for s, cd, w in notes:
        assert os.path.isdir(os.path.join(AL, s, cd)), f'placeholder row {s}/{cd} {w}: its run directory does not exist, the log scan would read nothing'


@pytest.mark.fe('FE-381')
@pytest.mark.fe('FE-386')
@pytest.mark.fe('FE-404')
@pytest.mark.fe('FE-405')
@pytest.mark.fe('FE-406')
@pytest.mark.fe('FE-409')
@pytest.mark.fe('FE-413')
def test_identical_decks_carry_one_result():
    n = check_replicate_groups(load('fric/verdicts.json'))
    assert n['groups'] >= 1, n                                           # 2026-11-22 files: no inherited and no unified member (all groups agree)
    old = os.path.join(RES, 'fric', 'verdicts_mu035_2026-11-20.json')      # frozen mu 0.35 verdicts: 2 inherited members, 1 boundary-grey group
    if os.path.exists(old):
        m = check_replicate_groups(json.load(open(old)))
        assert m['inherited'] >= 1 and m['unified'] >= 1 and m['boundary'] >= 1, m


@pytest.mark.fe('FE-404')
def test_grey_designs_carry_the_analysis_only_note():
    assert check_grey_designs_carry_the_note(load('fric/verdicts.json')) >= 1


@pytest.mark.fe('FE-360')
def test_identical_decks_carry_one_design_level_class():
    assert check_deck_group_classes(load('fric/verdicts.json'), load('split/verdict_classes_merged.json')['classes']) >= 1


# ---- in-memory examples: the checks must catch the original errors -----------------------------------------------------------------
PROD = 'production (release at t 3.0)'; GPROC = 'G (all steps dynamic)'


def W(set_, post=0.20, uh=None, ep='ROM', usable=True, **kw):
    x = dict(set=set_, case_dir='p001', usable=usable, eval_point=ep if usable else None, u_h_at_rom=None, post_at_rom=None, u_h_at_1p5Nm=None, post_at_1p5Nm=None,
             bad=[], grey=[], fallback=None, insertion_process=PROD, window_law='stick memory', mu=C.MU[set_])
    uh = abs(post) if uh is None else uh
    if usable: x.update(dict(u_h_at_rom=uh, post_at_rom=post) if ep == 'ROM' else dict(u_h_at_1p5Nm=uh, post_at_1p5Nm=post))
    x.update(kw); return x


def D(verdict, flexion=None, extension=None, **kw):
    wins = {k: v for k, v in (('flexion', flexion), ('extension', extension)) if v is not None}
    mus = sorted({x['mu'] for x in wins.values()})
    d = dict(verdict=verdict, reasons=[], windows=wins, missing=[w for w in C.REQ if not (wins.get(w) or {}).get('usable')], grey=[], insertion_process=PROD,
             mu_basis=(mus[0] if len(mus) == 1 else mus))
    d.update(kw); return d


def RW(set_, design, window, post=0.20, usable=True, note=False):
    r = dict(set=set_, design=design, case_dir=design, window=window, insertion_process=PROD, window_law='x', window_drive='x')
    if note: return dict(r, note='missing')
    return dict(r, fric_reached=False, rom_reached=usable, fric_posterior_mm=None, fric_translation_mm=None, post_at_rom=post if usable else None, u_h_at_rom=abs(post) if usable else None)


META = dict(mu_official=0.3, mu_shift_max_mm=0.118, mu_shift_uh_max_mm=0.362, fallback_margin_mm={'physio_fric3': 0.0431, 'physio_relG_pl': 0.0581},
            margin_basis={'physio_fric3': 'abs_p90', 'physio_relG_pl': 'max(abs_p90, abs_max)'})


def FB(src, superseded, margin, basis='abs_p90', fip=False):
    return dict(source=f'{src} (production law, same checkpoint)', margin_mm=margin, margin_basis=basis, first_increment_pattern=fip, superseded=dict(set=superseded, case_dir='p001', t_last=3.51))


def rep(verd, ps, sha='abc'):
    """Fill the replicates record of a deck group the way the fixed program does."""
    for p in ps:
        verd[p]['replicates'] = dict(deck_sha256=sha, designs=[q for q in ps if q != p], verdicts={q: verd[q]['verdict'] for q in ps},
                                     own_verdicts={q: verd[q].get('own_verdict', verd[q]['verdict']) for q in ps},
                                     consistent=len({verd[q].get('own_verdict', verd[q]['verdict']) for q in ps}) == 1, unified=any('own_verdict' in verd[q] for q in ps))
    return verd


def test_checks_catch_the_original_errors():
    ok = W('pilot_mu03r')
    # the general rule: no pass by absence, a grey-zone read-out is never a pass
    check_verdict_follows_its_windows({'p001': D('pass', ok, ok), 'p002': D('grey', ok, W('pilot_mu03r', post=0.50)), 'p003': D('open', ok, W('physio_fric5r', usable=False))})
    assert_catches(check_verdict_follows_its_windows, {'p001': D('pass', ok, W('physio_fric5r', usable=False))})
    assert_catches(check_verdict_follows_its_windows, {'p001': D('pass', ok, W('pilot_mu03r', post=0.50))})
    assert_catches(check_verdict_follows_its_windows, {'p001': D('pass', ok, W('pilot_mu03r', post=0.30, usable=False, eval_point='ROM', post_at_rom=0.3, u_h_at_rom=0.3))})
    # FE-344 (p036 / p148 flexion): the physio_fric5 window has no result (placeholder), the superseded physio_fric3 row wins unflagged
    rows = [RW('physio_fric3', 'p036', 'flexion', post=0.169), RW('physio_fric5', 'p036', 'flexion', note=True), RW('physio_fric5', 'p036', 'extension')]
    fixed = {'p036': D('pass', W('physio_fric3', post=0.169 + 0.0431, fallback=FB('physio_fric3', 'physio_fric5', 0.0431)), W('physio_fric5')), '_meta': META}
    check_no_unflagged_superseded_row(fixed, rows); check_fallback_margin(fixed, rows); check_fallback_depends_only_on_the_production_law_row(fixed, rows)
    assert_catches(check_no_unflagged_superseded_row, {'p036': D('pass', W('physio_fric3', post=0.169), W('physio_fric5'))}, rows)
    # FE-385: a route-E row that reached no evaluation point displaces the usable joint-driven row
    rows = [RW('physio_fric5', 'p050', 'flexion'), RW('physio_fric5r', 'p050', 'flexion', usable=False), RW('physio_fric5r', 'p050', 'extension')]
    check_usable_stick_row_wins({'p050': D('pass', W('physio_fric5'), W('physio_fric5r'))}, rows)
    assert_catches(check_usable_stick_row_wins, {'p050': D('open', W('physio_fric5r', usable=False), W('physio_fric5r'))}, rows)
    # FE-361 (p036 flexion): the stick-law window stopped in the first increments, the production-law row reached 0.169 mm, no fallback taken
    rows = [RW('physio_fric5', 'p036', 'flexion', usable=False), RW('physio_fric3', 'p036', 'flexion', post=0.169), RW('physio_fric5', 'p036', 'extension')]
    assert_catches(check_fallback_depends_only_on_the_production_law_row, {'p036': D('open', W('physio_fric5', usable=False), W('physio_fric5'))}, rows)
    # FE-472 (p095 / p104 extension): the unusable mu 0.3 row takes the slot of the production-law fallback
    rows = [RW('physio_relGr', 'p095', 'extension', usable=False), RW('physio_relG_pl', 'p095', 'extension', post=0.27), RW('pilot_mu03Gr', 'p095', 'extension', usable=False), RW('pilot_mu03Gr', 'p095', 'flexion')]
    fixed = {'p095': D('pass', W('pilot_mu03Gr'), W('physio_relG_pl', post=0.27 + 0.0581, fallback=FB('physio_relG_pl', 'physio_relGr', 0.0581, 'max(...) approximation')),
                       mu03_not_computable=['extension: mu 0.3 window p095 did not reach an evaluation point']), '_meta': META}
    check_usable_stick_row_wins(fixed, rows); check_fallback_margin(fixed, rows); check_mu_bookkeeping(fixed, rows); check_no_unflagged_superseded_row(fixed, rows)
    assert_catches(check_usable_stick_row_wins, {'p095': D('open', W('pilot_mu03Gr'), W('pilot_mu03Gr', usable=False))}, rows)
    # FE-359: the 0.0431 mm margin of the production checkpoints on a process-G fallback;  FE-394: basis without 'approximation' on a route-E window
    bad = copy.deepcopy(fixed); bad['p095']['windows']['extension']['fallback']['margin_mm'] = 0.0431
    assert_catches(check_fallback_margin, bad, rows)
    bad = copy.deepcopy(fixed); bad['p095']['windows']['extension']['post_at_rom'] = 0.27
    assert_catches(check_fallback_margin, bad, rows)
    bad = copy.deepcopy(fixed); bad['p095']['windows']['extension']['fallback']['margin_basis'] = 'max(abs_p90, abs_max) over n 4 process-G control pairs'
    assert_catches(check_fallback_margin, bad, rows)
    bad = copy.deepcopy(fixed); bad['_meta'] = dict(META, fallback_margin_mm={'physio_fric3': 0.0431, 'physio_relG_pl': 0.03})
    assert_catches(check_fallback_margin, bad, rows)
    # FE-468 (p086 / p093 flexion): the mu 0.3 window stopped, the design is judged on mu 0.35 without a flag
    rows = [RW('physio_fric5r', 'p086', 'flexion'), RW('pilot_mu03r', 'p086', 'flexion', usable=False), RW('pilot_mu03r', 'p086', 'extension')]
    good = {'p086': D('pass', W('physio_fric5r'), W('pilot_mu03r'), mu03_not_computable=['flexion: mu 0.3 window p086 did not reach an evaluation point']), '_meta': META}
    check_mu_bookkeeping(good, rows)
    bad = copy.deepcopy(good); del bad['p086']['mu03_not_computable']
    assert_catches(check_mu_bookkeeping, bad, rows)
    # FE-469: a mu 0.35 design that the largest observed u_h shift moves to the any-direction limit (anterior read-out, so no posterior line is near),
    # not rerun at mu 0.3, without a flag. The distance to the limit is built from the band of the program, not from a fixed number.
    rows = [RW('physio_fric5r', 'p114', 'flexion'), RW('physio_fric5r', 'p114', 'extension')]
    u = C.LIM_ANY - C.BOUNDARY - 0.5 * META['mu_shift_uh_max_mm']; flex = W('physio_fric5r', post=-u, uh=u); ext = W('physio_fric5r', post=0.0)
    check_mu_bookkeeping({'p114': D('pass', flex, ext, mu03_not_run=['flexion@ROM mu 0.35 + largest observed 0.35->0.3 shift reaches a line']), '_meta': META}, rows)
    assert_catches(check_mu_bookkeeping, {'p114': D('pass', flex, ext), '_meta': META}, rows)
    # FE-489 / FE-467: a window without its own mu; a design whose mu_basis hides a mu 0.35 window
    assert_catches(check_mu_bookkeeping, {'p001': D('pass', W('physio_fric5r', post=0.1, mu=0.3), ok), '_meta': META}, [])
    assert_catches(check_mu_bookkeeping, {'p001': D('pass', W('physio_fric5r', post=0.1), ok, mu_basis=0.3), '_meta': META}, [])
    # FE-398 (p109): old production-process rows of windows that are not required make the design's process a list
    g = dict(insertion_process=GPROC); lb = W('physio_fric2')
    p109 = D('pass', W('physio_relG', **g), W('physio_relG', **g), insertion_process=GPROC); p109['windows']['LB_left'] = lb
    assert check_insertion_process({'p109': p109}) == 1
    assert_catches(check_insertion_process, {'p109': dict(p109, insertion_process=sorted([GPROC, PROD]))})
    # FE-356: a design with window rows is replaced by the insertion-stopped record of a stale failed attempt;  FE-357: stopped process-G insertion without provenance
    rows = [RW('physio_relG', 'p061', 'flexion'), RW('physio_relG', 'p061', 'extension')]
    stopped = dict(verdict='open', reasons=[], windows={}, missing=list(C.REQ), t_end=2.71, case_dir='p061_gpu5', computability=True, stop_phase='static_release',
                   insertion_process='production (insertion stopped before the windows)', open_reason='frictional insertion run stopped at t 2.710')
    assert check_insertion_stopped_records({'p061': D('pass', W('physio_relG'), W('physio_relG')), 'p070': stopped}, rows) == dict(with_rows=1, stopped=1)
    assert_catches(check_insertion_stopped_records, {'p061': stopped}, rows)
    assert_catches(check_insertion_stopped_records, {'p070': dict(stopped, stop_phase='G_insertion', t_end=3.2)}, [])
    assert_catches(check_insertion_stopped_records, {'p070': {k: v for k, v in stopped.items() if k not in ('t_end', 'insertion_process')}}, [])
    g_stopped = dict(stopped, stop_phase='G_insertion', t_end=3.2, insertion_process='G (insertion stopped at t 3.200)')
    assert check_insertion_stopped_records({'p070': g_stopped}, []) == dict(with_rows=0, stopped=1)
    assert check_stopped_insertions_have_a_record([('p070', 3.2), ('p061', 2.9)], {'p070': g_stopped, 'p061': D('pass', W('physio_relG'), W('physio_relG'))}) == 2
    assert_catches(check_stopped_insertions_have_a_record, [('p070', 3.2)], {})                                  # FE-357 as it was: no record at all
    assert_catches(check_stopped_insertions_have_a_record, [('p070', 3.2)], {'p070': stopped})                   # a record, but not of process G
    # FE-358: placeholder row without case_dir
    assert_catches(check_rows_carry_their_run_dir, [dict(set='physio_fric5', design='p050', window='flexion', note='missing')])
    # ---- replicate groups (p050 / p068 / p084 / p127 and p093 / p145) ----
    src = D('pass', W('physio_fric5r'), W('physio_fric5r'))
    inh = D('pass', W('physio_fric5r', inherited_from='p068'), W('physio_fric5r', inherited_from='p068'), verdict_source='replicate p068 (PI 2026-11-11 decision 4)',
            numerical_flags=['replicate-not-reproduced'], own=dict(verdict='open', soft_face_locking=['flexion'], open_reason='flexion stopped'))
    check_replicate_groups(rep({'p068': copy.deepcopy(src), 'p050': copy.deepcopy(inh)}, ['p050', 'p068']))
    # FE-381: identical decks, one passes, one stays 'not computable'
    assert_catches(check_replicate_groups, rep({'p068': copy.deepcopy(src), 'p050': D('open', W('physio_fric5r', usable=False), W('physio_fric5r'), soft_face_locking=['flexion'])}, ['p050', 'p068']))
    assert_catches(check_replicate_groups, rep({'p086': copy.deepcopy(src), 'p100': D('grey', W('physio_fric5r'), W('physio_fric5r', post=0.47), grey=['extension@ROM post 0.470 in grey zone'])}, ['p086', 'p100']))
    # FE-386: the inheriting member still shows its own not-computable keys at top level
    assert_catches(check_replicate_groups, rep({'p068': copy.deepcopy(src), 'p050': dict(copy.deepcopy(inh), soft_face_locking=['flexion'], soft_face_locking_note='x')}, ['p050', 'p068']))
    # FE-405 (p093 / p145, 0.552 vs 0.539 mm): two read-outs of one deck on either side of the posterior limit, closer than the noise band -> grey for
    # both. Every distance below is a fraction of the band REPL_NOISE of the program, so the examples hold for any positive band.
    eps = 0.4 * min(C.REPL_NOISE, C.GREY_HI - C.GREY_LO); hi, lo = C.GREY_HI + eps / 2, C.GREY_HI - eps / 2
    flex = W('physio_fric5r', post=-0.9 * C.LIM_ANY, uh=0.9 * C.LIM_ANY); nf = ['replicate-inconsistent']
    lim = dict(reasons=['replicate group on the limit: grey by PI 2026-11-17'], verdict_source='replicate group on the limit -> grey (PI 2026-11-17; own verdict under own_verdict)')
    mc = dict(reasons=['unified to replicate p093 (most conservative of the deck group)'], verdict_source='replicate group, most conservative member p093')
    p145 = D('grey', flex, W('physio_fric5r', post=lo), grey=[f'extension@ROM post {lo:.3f} in grey zone'], grey_note='x', numerical_flags=nf)
    p093 = D('grey', flex, W('physio_fric5r', post=hi, bad=['extension@ROM above the posterior limit']), own_verdict='fail', own_reasons=['extension@ROM above the posterior limit'], own_grey=[],
             grey=[f'extension: own posterior {hi:.3f} mm on the limit'], numerical_flags=nf, **lim)
    good = rep({'p093': copy.deepcopy(p093), 'p145': copy.deepcopy(p145)}, ['p093', 'p145'])
    assert check_replicate_groups(good)['boundary'] == 1
    most_conservative = dict(copy.deepcopy(p145), verdict='fail', own_verdict='grey', own_reasons=[], own_grey=p145['grey'], **mc)
    del most_conservative['grey_note']
    p093_fail = D('fail', flex, p093['windows']['extension'], reasons=['extension@ROM above the posterior limit'], numerical_flags=nf)
    assert_catches(check_replicate_groups, rep({'p093': copy.deepcopy(p093_fail), 'p145': copy.deepcopy(most_conservative)}, ['p093', 'p145']))
    # ... and a spread WIDER than the band keeps the most conservative verdict: softening it to grey is caught
    wide, near = C.GREY_HI + 2 * C.REPL_NOISE, max(C.GREY_LO, C.GREY_HI - 2 * C.REPL_NOISE)
    f = D('fail', flex, W('physio_fric5r', post=wide, bad=['extension@ROM above the posterior limit']), reasons=['extension@ROM above the posterior limit'], numerical_flags=nf)
    g = D('fail', flex, W('physio_fric5r', post=near), own_verdict='grey', own_reasons=[], own_grey=['extension@ROM in grey zone'], numerical_flags=nf, **mc)
    assert check_replicate_groups(rep({'p093': copy.deepcopy(f), 'p145': g}, ['p093', 'p145']))['boundary'] == 0
    f2 = dict(copy.deepcopy(f), verdict='grey', own_verdict='fail', own_reasons=f['reasons'], own_grey=[], grey=['extension: own posterior on the limit'], **lim)
    g2 = D('grey', flex, W('physio_fric5r', post=near), grey=['extension@ROM in grey zone'], grey_note='x', numerical_flags=nf)
    assert_catches(check_replicate_groups, rep({'p093': f2, 'p145': g2}, ['p093', 'p145']))
    # FE-406: one member fails the any-direction limit, every posterior read-out agrees within the band: the group stays fail, never grey
    over, under = C.LIM_ANY + eps / 2, C.LIM_ANY - eps / 2; ge = [f'extension@ROM post {lo:.3f} in grey zone']
    a = D('fail', W('physio_fric5r', post=-over, uh=over, bad=['flexion@ROM above the any-direction limit']), W('physio_fric5r', post=lo), reasons=['flexion@ROM above the any-direction limit'], grey=ge, numerical_flags=nf)
    b = D('fail', W('physio_fric5r', post=-under, uh=under), W('physio_fric5r', post=lo), own_verdict='grey', own_reasons=[], own_grey=ge, grey=ge, numerical_flags=nf, **dict(mc, reasons=['unified to replicate p001 (most conservative)']))
    assert check_replicate_groups(rep({'p001': copy.deepcopy(a), 'p002': copy.deepcopy(b)}, ['p001', 'p002']))['boundary'] == 0
    a2 = dict(copy.deepcopy(a), verdict='grey', own_verdict='fail', own_reasons=a['reasons'], own_grey=ge, grey=['extension: own posterior on the limit'], **lim)
    b2 = D('grey', b['windows']['flexion'], b['windows']['extension'], grey=ge, grey_note='x', numerical_flags=nf)
    assert_catches(check_replicate_groups, rep({'p001': a2, 'p002': b2}, ['p001', 'p002']))
    # FE-409: after unification 'consistent' compares the imposed verdicts (tautology)
    bad = copy.deepcopy(good)
    for p in bad: bad[p]['replicates']['consistent'] = True
    assert_catches(check_replicate_groups, bad)
    # FE-404 (p145 unified to p093): the member keeps its own grey list and grey_note at top level, the reasons do not say the verdict was imposed
    stale = dict(copy.deepcopy(most_conservative), reasons=['extension@ROM u_h 0.55 post 0.55'], grey_note='x')
    assert_catches(check_replicate_groups, rep({'p093': copy.deepcopy(p093_fail), 'p145': stale}, ['p093', 'p145']))
    # FE-413: the boundary list takes |posterior| and calls the anterior flexion read-out (p093: -0.906 mm) 'on the limit'
    bad = copy.deepcopy(good); bad['p093']['grey'] = ['flexion: own posterior (anterior) on the limit', f'extension: own posterior {hi:.3f} mm on the limit']
    assert_catches(check_replicate_groups, bad)
    # a boundary-grey member without the analysis-only note
    assert_catches(check_grey_designs_carry_the_note, good)
    # FE-360: 'soft-face locking' as a DESIGN class for one of four identical decks
    v = rep({p: copy.deepcopy(src) for p in ('p050', 'p068')}, ['p050', 'p068'])
    assert check_deck_group_classes(v, {'PASS': ['p068'], '[數值]/not-computable-both-laws': ['p050']}) == 1
    assert_catches(check_deck_group_classes, v, {'PASS': ['p068'], 'DESIGN/soft-face-locking': ['p050']})
    assert_catches(check_deck_group_classes, v, {'PASS': ['p068'], 'DESIGN/not-computable-both-laws': ['p050']})
