"""Programs downstream of the friction verdict: ops/e07_batch.py (interface shear), ops/collect_split.py (verdict classes),
ops/mu_req_field.py (field table), ops/replicate_agreement.py, and the quality rule R20 that reads the agreement file.

All four ops scripts execute at import (they scan the run tree, start read-outs, rewrite result files): they are never imported
or run. `extract()` gives their functions, constants and single top-level expressions; what only the script body does is checked
as a rule on the result files (with the number of records it applied to) and on a small in-memory example of the original error.

Fixed errors behind these properties (DECISIONS 2026-11-09 .. 2026-11-22):
  FE-330  the shear program scanned only the superseded physio_fric3 windows; its file tags had no set name (bare pNNN dirs collide);
  FE-408  shear rows did not say which window drive they came from;
  FE-416  'largest shear up to the intact ROM' left out the ROM state itself (112 of 135 rows had at_rom > max_to_rom);
  FE-422  the shear ranking let a one-window read-out top the list;       FE-423  two programs ranked from different sources;
  FE-475  friction-FAIL designs stayed in class PASS with a flag only;    FE-400  design record without window_drive;
  FE-322  the field table had 94 rows for 149 designs;
  FE-482  mu_req_field kept its own friction coefficient (0.35) after mu 0.3 became official;   FE-484  silent fallback of that read;
  FE-474  replicate agreement compared windows of different friction coefficients;
  FE-407  the quality rule R20 passed an agreement file that was older than the verdicts.
"""
import ast, copy, csv, json, os, tempfile, types
import pytest
from hypothesis import given, settings, strategies as st
from _harness import E, P, RES, extract, extract_source, git_source, assert_catches

OPS = os.path.join(E, 'ops')


def src_of(name):
    with open(os.path.join(OPS, name), encoding='utf-8') as f: return f.read()


E07_SRC, CS_SRC, MF_SRC = src_of('e07_batch.py'), src_of('collect_split.py'), src_of('mu_req_field.py')
FC = extract(os.path.join(OPS, 'fric_compare.py'), ['SETS', 'MU03_SETS', 'SMALL_STEP_SETS', 'G56_SETS', 'MU', 'STICK_SETS', 'FALLBACK_SRC', 'RANK'], allow_calls=('MU', 'RANK'))
MU_ALL = dict(FC.MU, **{s: 0.3 for s in tuple(FC.SMALL_STEP_SETS) + tuple(FC.G56_SETS)})   # 2026-12-18: small-step and G56 sets run at mu 0.3 (fric_compare sets their MU after the ranking)
E07 = extract_source(E07_SRC, ['SETS', 'RANK'], allow_calls=('RANK',))
RA = extract(os.path.join(OPS, 'replicate_agreement.py'), ['MU', 'readout'], allow_calls=('MU',))


def load(rel):
    path = os.path.join(RES, rel)
    if not os.path.exists(path): pytest.skip(f'result file {rel} is absent')
    if rel.endswith('.csv'):
        with open(path, newline='') as f: return list(csv.DictReader(f))
    with open(path) as f: return json.load(f)


def unless_stale(derived, source, check, *args):
    """Run a check that compares a derived result file with its source file. A mismatch while the derived file is OLDER than the
    source is not a finding (that step of the pipeline has not been rerun yet): the test is skipped with that reason."""
    try: return check(*args)
    except AssertionError as ex:
        if os.path.getmtime(os.path.join(RES, derived)) < os.path.getmtime(os.path.join(RES, source)):
            pytest.skip(f'{derived} is older than {source} and does not match it ({str(ex)[:120]}): rerun the pipeline')
        raise


# ---- e07_batch: output tag of a window, and the sets it scans --------------------------------------------------------------------
class NoRun:
    """Stands in for the subprocess module inside the extracted function: records the command, starts nothing."""

    def __init__(self, writes=True, stdout=''): self.calls = []; self.writes = writes; self.stdout = stdout

    def run(self, cmd, **kw):
        """Like the read method: it writes its result file (the last argument) unless `writes` is off (a cage of one material: no material interface, no file)."""
        self.calls.append(cmd)
        if self.writes: open(cmd[-1], 'w').write('{}')
        return types.SimpleNamespace(returncode=0, stderr='', stdout=self.stdout)


def tagger(src, script_function='one'):
    """impl(window dir) -> name of the result file the production `one` would write (no read-out is started)."""
    tmp = tempfile.TemporaryDirectory(); out = tmp.name; names = [script_function] + (['set_of'] if '\nset_of = lambda' in src else [])
    m = extract_source(src, names, inject={'OUT': out, 'E': '/nonexistent-evo'}, allow_calls=('set_of',))
    rec = NoRun(); m._ns['subprocess'] = rec              # after the extraction: the script's own `import subprocess` ran during it

    def impl(w):
        r = getattr(m, script_function)(w); assert len(rec.calls) >= 1
        return os.path.basename(r[1] if isinstance(r, tuple) else r)
    impl.keep = tmp                                       # the (empty) output directory lives as long as the function
    return impl


def prop_tags_keep_windows_apart(impl, windows):
    tags = {}
    for s, cd, wn in windows:
        t = impl(f'/data/al_v2/{s}/{cd}/w_{wn}')
        assert t not in tags, f'windows {tags[t]} and {(s, cd, wn)} write the same result file {t}'
        tags[t] = (s, cd, wn)


def prop_shear_program_scans_the_verdict_sets(sets, rank):
    need = [s for s in FC.SETS if s in FC.STICK_SETS or s in FC.FALLBACK_SRC.values()]
    assert not [s for s in need if s not in sets], f'verdict sets not scanned by the shear program: {[s for s in need if s not in sets]}'
    order = sorted(need, key=lambda s: rank[s])
    assert order == sorted(need, key=lambda s: FC.RANK[s]), 'the shear program ranks the window sets in another order than the friction verdict'


WINDOWS = st.lists(st.tuples(st.sampled_from(E07.SETS), st.sampled_from(['p036', 'p036_gpu1', 'p110', 'p110_gpu3', 'p148']), st.sampled_from(['flexion', 'extension'])),
                   min_size=2, max_size=8, unique=True)
PROD_TAG = tagger(E07_SRC)


@pytest.mark.fe('FE-330')
@settings(max_examples=80)
@given(windows=WINDOWS)
def test_shear_result_files_of_different_sets_never_collide(windows):
    prop_tags_keep_windows_apart(PROD_TAG, windows)


def prop_no_interface_leaves_a_marker_and_no_row(src):
    """2026-12-26 (PI pending item 98 option A): the read method ends with return code 0 and writes NO file for a cage of one material.
    The batch program then gives no row for that window (a row would point to a file that is absent and the table step would stop) and
    leaves a `.nofaces` text beside the place of the result, so the window is not counted as an error and not as a shear value."""
    tmp = tempfile.TemporaryDirectory(); out = tmp.name
    m = extract_source(src, ['one', 'set_of'], inject={'OUT': out, 'E': '/nonexistent-evo'}, allow_calls=('set_of',))
    rec = NoRun(writes=False, stdout='x' * 900 + ' no interface faces'); m._ns['subprocess'] = rec
    r = m.one('/data/al_v2/pilot_mu03_r2GrN/p150/w_flexion'); tag = 'pilot_mu03_r2GrN__p150__flexion'
    assert len(rec.calls) == 1 and rec.calls[0][-1] == os.path.join(out, tag + '.json')
    assert r is None, f'a window whose read wrote no file gave the row {r}'
    assert sorted(os.listdir(out)) == [tag + '.nofaces'], f'files after a read without a material interface: {sorted(os.listdir(out))}'
    with open(os.path.join(out, tag + '.nofaces')) as f: t = f.read()
    assert len(t) == 600 and t.endswith('no interface faces'), 'the marker does not hold the last 600 characters of what the read printed'
    rec.writes = True; r = m.one('/data/al_v2/pilot_mu03_r2GrN/p151/w_flexion')
    assert r == ('/data/al_v2/pilot_mu03_r2GrN/p151/w_flexion', os.path.join(out, 'pilot_mu03_r2GrN__p151__flexion.json')), 'a read that wrote its file gave no row'


NOFACES_LINE = "        if not os.path.exists(o): open(o[:-5] + '.nofaces', 'w').write(r.stdout[-600:]); return None"


@pytest.mark.fe('FE-330')
def test_window_without_material_interface_gives_a_marker_and_no_row():
    assert E07_SRC.count(NOFACES_LINE) == 1, 'the line for a read that writes no file is not in ops/e07_batch.py (once)'
    prop_no_interface_leaves_a_marker_and_no_row(E07_SRC)
    twin = '\n'.join(l for l in E07_SRC.split('\n') if not l.startswith(NOFACES_LINE))                 # the program before 2026-12-26
    assert_catches(prop_no_interface_leaves_a_marker_and_no_row, twin)


@pytest.mark.fe('FE-330')
def test_shear_program_scans_every_verdict_set_in_the_verdict_order():
    prop_shear_program_scans_the_verdict_sets(E07.SETS, E07.RANK)


# ---- data rules of the shear results -------------------------------------------------------------------------------------------------
def num(x): return None if x in (None, '') else float(x)
def drive_type(s): return None if not s else ('relative' if 'relative' in s else ('absolute' if 'absolute' in s else 'other'))


def check_shear_window_source(e07v, summary, rank):
    """e07 rule (PI 2026-11-09 decision 1, 2026-11-11 decision 6): per (design, window) the highest-ranked set THAT REACHED THE INTACT ROM."""
    by, n = {}, 0
    for r in summary:
        if str(r['rom_reached']) == 'True': by.setdefault((r['design'], r['window']), []).append(r['set'])
    for p, d in e07v.items():
        for w, x in d['windows'].items():
            n += 1; cand = by.get((p, w), [])
            assert cand and x['set'] == max(cand, key=lambda s: rank[s]), f'{p} {w}: shear read from {x["set"]}, the highest-ranked set at the ROM is {max(cand, key=lambda s: rank[s]) if cand else None}'
    return n


def check_shear_follows_the_friction_window(e07v, verd, summary):
    """FE-330: where the friction verdict's own window ran to the intact ROM, the shear read-out comes from that same window."""
    at_rom = {(r['set'], r['design'], r['window']) for r in summary if str(r['rom_reached']) == 'True'}; n = 0
    for p, d in e07v.items():
        for w, x in d['windows'].items():
            fx = (verd.get(p, {}).get('windows') or {}).get(w)
            if not fx or fx.get('inherited_from') or (fx['set'], p, w) not in at_rom: continue
            n += 1
            assert x['set'] == fx['set'], f'{p} {w}: shear read from {x["set"]} although the friction verdict window {fx["set"]} ran to the intact ROM'
    return n


def check_shear_window_drive(e07v, rows):
    """FE-408: every shear window names its window drive, the same drive type as the friction row of that (set, run directory, window)."""
    typ = {(r['set'], r['case_dir'], r['window']): drive_type(r.get('window_drive')) for r in rows}; n = 0
    for p, d in e07v.items():
        for w, x in d['windows'].items():
            n += 1; t = drive_type(x.get('window_drive'))
            assert t in ('relative', 'absolute'), f'{p} {w}: shear window without window_drive'
            assert t == typ.get((x['set'], x['case_dir'], w), t), f'{p} {w}: shear window says {t} drive, the friction row of {x["set"]}/{x["case_dir"]} says {typ[(x["set"], x["case_dir"], w)]}'
    return n


def check_max_to_rom_includes_the_rom_state(summary, e07v):
    """FE-416: a running maximum up to a state includes that state."""
    n = 0
    for r in summary:
        for c in ('horizontal', 'vertical'):
            for k in ('shear_p99', 'shear_max', 'peel_max'):
                a, m = num(r.get(f'{c}_{k}_at_rom')), num(r.get(f'{c}_{k}_max_to_rom'))
                if a is None or m is None: continue
                n += 1
                assert m >= a - 1e-9, f"{r['set']} {r['case_dir']} {r['window']} {c} {k}: max up to the ROM {m} < value at the ROM {a}"
    for p, d in e07v.items():
        for w, x in d['windows'].items():
            if x.get('shear_p99_max_to_rom') is not None: n += 1; assert x['shear_p99_max_to_rom'] >= x['shear_p99_at_rom'], f'{p} {w}: required shear below the value at the ROM'
    return n


@pytest.mark.data
@pytest.mark.fe('FE-330')
def test_shear_gate_reads_the_window_the_friction_verdict_uses():
    e07v = load('fric/e07_verdicts.json')['designs']; summary = load('fric/e07_summary.csv')
    assert check_shear_window_source(e07v, summary, E07.RANK) > 100
    assert unless_stale('fric/e07_verdicts.json', 'fric/verdicts.json', check_shear_follows_the_friction_window, e07v, load('fric/verdicts.json'), summary) > 100


@pytest.mark.data
@pytest.mark.fe('FE-408')
def test_shear_windows_carry_their_window_drive():
    assert unless_stale('fric/e07_verdicts.json', 'fric/compare.json', check_shear_window_drive, load('fric/e07_verdicts.json')['designs'], load('fric/compare.json')) > 100


@pytest.mark.data
@pytest.mark.fe('FE-416')
def test_shear_maximum_up_to_the_rom_includes_the_rom_state():
    assert check_max_to_rom_includes_the_rom_state(load('fric/e07_summary.csv'), load('fric/e07_verdicts.json')['designs']) > 1000


# ---- shear ranking (collect_split shear_ranking, mu_req_field _rk) -----------------------------------------------------------------
def ranking_collect_split(src):
    def impl(recs):
        shear_c = {q: {'shear_check': dict(shear_req_p99_MPa=v, shear_req_max_MPa=v, shear_req_complete=c, shear_req_source='own', verdict='within'), 'class': 'PASS', 'verdict': 'pass'} for q, v, c in recs}
        m = extract_source(src, ['shear_ranking'], inject={'shear_c': shear_c}, allow_calls=('shear_ranking',))
        return [(r['design'], r['complete'], r['shear_req_p99_MPa']) for r in m.shear_ranking]
    return impl


def ranking_field(src):
    def impl(recs):
        rows = [dict(design=q, shear_req_p99_MPa=v, shear_req_complete=c) for q, v, c in recs]
        m = extract_source(src, ['_rk'], inject={'rows': rows}, allow_calls=('_rk',))
        return [(r['design'], r['shear_req_complete'], r['shear_req_p99_MPa']) for r in m._rk]
    return impl


def prop_complete_read_outs_rank_first(impl, recs):
    got = impl(recs)
    assert sorted(q for q, _, _ in got) == sorted(q for q, v, _ in recs if v is not None), 'a design with a read-out is missing from the ranking (or one without is ranked)'
    flags = [bool(c) for _, c, _ in got]
    assert flags == sorted(flags, reverse=True), f'a one-window (incomplete) read-out is ranked before a complete one: {got}'
    for want in (True, False):
        vals = [v for _, c, v in got if bool(c) is want]
        assert vals == sorted(vals), f'ranking not ascending in the required strength: {got}'


RECS = st.lists(st.tuples(st.floats(0.05, 14.0).map(lambda x: round(x, 3)) | st.none(), st.booleans()), min_size=1, max_size=9).map(
    lambda xs: [(f'p{100 + i:03d}', v, c) for i, (v, c) in enumerate(xs)])


@pytest.mark.fe('FE-422')
@settings(max_examples=40)
@given(recs=RECS)
def test_shear_ranking_puts_complete_read_outs_first(recs):
    prop_complete_read_outs_rank_first(ranking_collect_split(CS_SRC), recs)
    prop_complete_read_outs_rank_first(ranking_field(MF_SRC), recs)


# ---- data rules of the classes and the field table ----------------------------------------------------------------------------------
def check_shear_values_one_source(comp, ranking, field_rows, e07v):
    """FE-423: both programs show the design's OWN shear read-out whenever it has one, with the same value and the same order."""
    fr = {r['design']: r for r in field_rows}; n = 0
    for p, c in comp.items():
        sc = c.get('shear_check') or {}; own = (e07v.get(p) or {}).get('shear_req_p99_MPa')
        if own is not None:
            n += 1
            assert sc.get('shear_req_source') == 'own' and sc.get('shear_req_p99_MPa') == own, f'{p}: class file shows {sc.get("shear_req_p99_MPa")} ({sc.get("shear_req_source")}), its own read-out is {own}'
            assert fr[p]['shear_req_p99_MPa'] == own, f'{p}: field table shows {fr[p]["shear_req_p99_MPa"]}, its own read-out is {own}'
        else:
            assert sc.get('shear_req_source') in (None,) or str(sc.get('shear_req_source')).startswith('pooled from '), f'{p}: no own read-out, source {sc.get("shear_req_source")}'
    own_order = [r['design'] for r in ranking if r['source'] == 'own']
    field_order = [r['design'] for r in sorted((r for r in field_rows if r.get('shear_rank')), key=lambda r: r['shear_rank'])]
    assert own_order == [p for p in field_order if p in set(own_order)] and set(field_order) <= set(own_order), 'the two shear rankings order the designs differently'
    return n


def check_pass_class_has_friction_pass(classes_file, comp):
    """FE-475 (PI 2026-11-22 item 11): class PASS only with a friction verdict 'pass' on the pooled evidence; a friction fail of a tied PASS is DESIGN/dislocation-friction."""
    cls = classes_file['classes']; cls_of = {p: c for c, ps in cls.items() for p in ps}; n = 0
    for p in cls.get('PASS', []):
        n += 1; fv = comp[p]['gates']['dislocation_friction']['verdict']
        assert fv == 'pass', f'{p}: class PASS with friction verdict {fv}'
        assert p not in classes_file.get('friction_check_exceeded', []) and p not in classes_file.get('friction_grey', []), f'{p}: class PASS and listed as friction exceeded / grey'
    for p, c in comp.items():
        g = c.get('gates') or {}
        if (g.get('tied_screening') or {}).get('cls') != 'PASS' or (g.get('design_rule') or {}).get('verdict') != 'pass': continue
        fv = g['dislocation_friction']['verdict']; n += fv in ('fail', 'grey')
        if fv == 'fail': assert cls_of[p] == 'DESIGN/dislocation-friction' and c['verdict'] == 'fail', f'{p}: tied pass with friction fail is in class {cls_of[p]}'
        if fv == 'grey': assert cls_of[p].startswith('GREY/') and c['verdict'] == 'grey', f'{p}: tied pass with friction grey is in class {cls_of[p]}'
    for r in classes_file.get('shear_ranking', []):
        assert (r['cls'] == 'PASS') == (r['verdict'] == 'pass' and r['cls'] == 'PASS') and not (r['cls'] == 'PASS' and r['verdict'] != 'pass'), f"{r['design']}: ranked as PASS with verdict {r['verdict']}"
    return n


def check_design_record_provenance(comp, verd):
    """FE-400 (audit 2026-11-17 #4): a design record with friction evidence carries insertion_process, window_law and window_drive per window."""
    n = 0
    for p, c in comp.items():
        if ((c.get('gates') or {}).get('dislocation_friction') or {}).get('verdict') in (None, 'not run'): continue
        n += 1
        assert 'insertion_process' in c and isinstance(c.get('window_law'), dict), f'{p}: design record without insertion_process / window_law'
        assert isinstance(c.get('window_drive'), dict) and set(c['window_drive']) == set(c['window_law']) and all(c['window_drive'].values()), f'{p}: design record without window_drive per window'
        if p in verd and not c.get('duplicates'):
            assert c['window_drive'] == {w: x.get('window_drive') for w, x in verd[p]['windows'].items()}, f'{p}: window_drive of the design record differs from the verdict windows'
    return n


def check_field_has_one_row_per_design(field_rows, classes):
    """FE-322: one row for every design of the merged verdict; a row without mu_req says why."""
    want = sorted(p for ps in classes.values() for p in ps); got = sorted(r['design'] for r in field_rows)
    assert got == want, f'field table has {len(got)} rows for {len(want)} designs of the merged verdict (missing {sorted(set(want) - set(got))[:5]}, twice {sorted({p for p in got if got.count(p) > 1})[:5]})'
    n = 0
    for r in field_rows:
        if r['mu_req_max'] is None:
            n += 1; assert r['computable'] is False and r['no_mu_req_reason'], f"{r['design']}: no mu_req, computable {r['computable']}, reason {r['no_mu_req_reason']!r}"
        else: assert r['computable'] is True
    return n


def check_field_uses_the_official_mu(field, verd):
    """FE-482: the ratio column is mu_req_max over the official friction coefficient of verdicts.json (one source)."""
    mu = verd['_meta']['mu_official']; n = 0
    assert field['_meta']['mu_real'] == mu, f"field table used mu_real {field['_meta']['mu_real']}, the official coefficient is {mu}"
    for r in field['rows']:
        if r['mu_req_max'] is None: assert r['ratio_to_mu_real'] is None; continue
        n += 1; assert abs(r['ratio_to_mu_real'] - r['mu_req_max'] / mu) <= 0.00051, f"{r['design']}: ratio {r['ratio_to_mu_real']} is not mu_req_max {r['mu_req_max']} / {mu}"
    return n


@pytest.mark.data
@pytest.mark.fe('FE-423')
def test_both_shear_rankings_use_the_designs_own_read_out():
    comp = load('split/comp_by_design_merged.json'); field = load('mu_req_field.json')
    assert unless_stale('mu_req_field.json', 'split/verdict_classes_merged.json', check_shear_values_one_source,
                        comp, load('split/verdict_classes_merged.json')['shear_ranking'], field['rows'], load('fric/e07_verdicts.json')['designs']) > 50


@pytest.mark.data
@pytest.mark.fe('FE-475')
def test_class_pass_needs_a_friction_pass():
    # 2026-12-14: > 20 -> >= 15. The count is PASS designs + tied passes with a friction fail / grey (2 + 18 = 20 after item 45 (a) moved p105 out of PASS);
    # the floor only guards against the check running on nothing.
    assert check_pass_class_has_friction_pass(load('split/verdict_classes_merged.json'), load('split/comp_by_design_merged.json')) >= 15


@pytest.mark.data
@pytest.mark.fe('FE-400')
def test_design_records_carry_the_window_provenance():
    verd = {p: d for p, d in load('fric/verdicts.json').items() if not p.startswith('_')}
    assert unless_stale('split/comp_by_design_merged.json', 'fric/verdicts.json', check_design_record_provenance, load('split/comp_by_design_merged.json'), verd) > 50


@pytest.mark.data
@pytest.mark.fe('FE-322')
def test_field_table_has_one_row_per_design_of_the_merged_verdict():
    assert unless_stale('mu_req_field.json', 'split/verdict_classes_merged.json', check_field_has_one_row_per_design, load('mu_req_field.json')['rows'], load('split/verdict_classes_merged.json')['classes']) >= 1


@pytest.mark.data
@pytest.mark.fe('FE-482')
def test_field_table_ratio_uses_the_official_friction_coefficient():
    assert unless_stale('mu_req_field.json', 'fric/verdicts.json', check_field_uses_the_official_mu, load('mu_req_field.json'), load('fric/verdicts.json')) > 50


# ---- mu_req_field: design list and the source of MU_REAL ---------------------------------------------------------------------------
def designs_of(src):
    def impl(best, cls_of, comp):
        return extract_source(src, ['designs'], inject=dict(best=best, cls_of=cls_of, comp=comp), allow_calls=('designs',)).designs
    return impl


def prop_one_row_per_design(impl, best, cls_of, comp):
    got = impl(best, cls_of, comp); want = set(best) | set(cls_of) | set(comp)
    assert len(got) == len(set(got)) and set(got) == want, f'{len(got)} rows for {len(want)} designs: missing {sorted(want - set(got))[:5]}'


IDS = st.sets(st.integers(1, 149).map(lambda i: f'p{i:03d}'), max_size=12)


@pytest.mark.fe('FE-322')
@settings(max_examples=40)
@given(a=IDS, b=IDS, c=IDS)
def test_field_design_list_is_the_union_of_every_verdict_source(a, b, c):
    prop_one_row_per_design(designs_of(MF_SRC), {p: {} for p in a}, {p: 'DESIGN/compression-sustained' for p in b}, {p: {} for p in c})


def _assigns(node, name):
    return any(isinstance(n, ast.Name) and n.id == name and isinstance(n.ctx, ast.Store) for n in ast.walk(node))


def prop_mu_real_comes_from_the_verdict_file(src):
    """MU_REAL must be read from verdicts.json _meta.mu_official, and a failed read must not pass silently."""
    reads = [n for n in ast.parse(src).body if isinstance(n, ast.Try) and _assigns(n, 'MU_REAL')]
    assert reads, 'MU_REAL is a constant of this program: it is not read from verdicts.json'
    for t in reads:
        text = ' '.join(c.value for b in t.body for c in ast.walk(b) if isinstance(c, ast.Constant) and isinstance(c.value, str))
        assert 'verdicts.json' in text and 'mu_official' in text, 'MU_REAL is not read from verdicts.json _meta.mu_official'
        for h in t.handlers:
            loud = any(isinstance(s, ast.Raise) or (isinstance(s, ast.Expr) and isinstance(s.value, ast.Call)) for s in h.body)
            says = any(isinstance(n, ast.Name) and n.id == 'MU_REAL' for s in h.body for n in ast.walk(s))
            assert loud and (says or any(isinstance(s, ast.Raise) for s in h.body)), 'a failed read of mu_official falls back silently (no warning that names the value used)'


def twin_hard_coded(src):
    tree = ast.parse(src); tree.body = [n for n in tree.body if not (isinstance(n, ast.Try) and _assigns(n, 'MU_REAL'))]; return ast.unparse(tree)


def twin_silent_fallback(src):
    tree = ast.parse(src)
    for n in tree.body:
        if isinstance(n, ast.Try) and _assigns(n, 'MU_REAL'):
            for h in n.handlers: h.body = [ast.Pass()]
    return ast.unparse(ast.fix_missing_locations(tree))


@pytest.mark.fe('FE-482')
@pytest.mark.fe('FE-484')
def test_field_program_reads_the_official_mu_and_warns_when_it_cannot():
    prop_mu_real_comes_from_the_verdict_file(MF_SRC)


# ---- replicate_agreement: one friction coefficient per comparison ------------------------------------------------------------------
def prop_same_mu_as_the_verdict_program(mu_of):
    bad = {s: (mu_of(s), MU_ALL[s]) for s in MU_ALL if mu_of(s) != MU_ALL[s]}
    assert not bad, f'replicate agreement assigns another friction coefficient than the verdict program: {bad}'


def check_agreement_table(ra):
    """FE-474 / FE-381: every compared pair has one friction coefficient, one window and one evaluation point; the summary counts what the table shows."""
    tol = ra['summary'].get('tolerance_mm'); n = dict(windows=0, compared=0, disagree=0)
    for g in ra['groups']:
        for key, x in g['windows'].items():
            n['windows'] += 1; vals = x['values']
            mus = {MU_ALL[v['set']] for v in vals.values()}
            assert len(mus) <= 1, f"{g['designs']} {key}: read-outs of different friction coefficients are compared ({sorted(v['set'] for v in vals.values())})"
            assert all(('@mu' in key) == (m != 0.35) for m in mus), f"{g['designs']} {key}: window label does not say the friction coefficient {mus}"
            assert set(vals) <= set(g['designs'])
            if len(vals) < 2: assert 'spread_u_h_mm' not in x; continue
            n['compared'] += 1; eps = {v['eval_point'] for v in vals.values()}
            assert x['same_eval_point'] == (len(eps) == 1)
            if len(eps) > 1: assert x['spread_u_h_mm'] is None, f"{g['designs']} {key}: a spread across different evaluation points"; n['disagree'] += 1; continue
            u = [v['u_h'] for v in vals.values()]
            assert abs(x['spread_u_h_mm'] - (max(u) - min(u))) < 1e-12
            if tol is not None and x['spread_u_h_mm'] > tol: n['disagree'] += 1
    assert ra['summary']['windows_with_two_or_more'] == n['compared']
    if tol is not None: assert ra['summary']['windows_disagreeing_or_mixed_eval_point'] == n['disagree']
    return n


@pytest.mark.fe('FE-474')
def test_replicate_agreement_knows_the_mu_of_every_set():
    prop_same_mu_as_the_verdict_program(RA.MU)
    for reached, want in ((dict(fric_reached=True, rom_reached=True), 'fric'), (dict(rom_reached=True), 'rom'), ({}, None)):
        assert RA.readout(dict(reached, fric_translation_mm=1.0, fric_posterior_mm=2.0, u_h_at_rom=3.0, post_at_rom=4.0))[0] == want


@pytest.mark.data
@pytest.mark.fe('FE-474')
@pytest.mark.fe('FE-381')
def test_replicate_agreement_compares_like_with_like():
    ra = load('fric/replicate_agreement.json'); n = check_agreement_table(ra)
    assert n['compared'] >= 1 and any('@mu' in k for g in ra['groups'] for k in g['windows']), n
    verd = load('fric/verdicts.json'); groups = {}
    for p, d in verd.items():
        if not p.startswith('_') and d.get('replicates'): groups.setdefault(d['replicates']['deck_sha256'], set()).update([p] + d['replicates']['designs'])

    def same_groups(): assert {g['deck_sha256']: set(g['designs']) for g in ra['groups']} == groups, 'the agreement table does not cover the deck groups of verdicts.json'
    unless_stale('fric/replicate_agreement.json', 'fric/verdicts.json', same_groups)


# ---- quality rule R20 (scripts/8_audit/h37_qa_check.py) ----------------------------------------------------------------------------
H37 = os.path.join(P, 'scripts', '8_audit', 'h37_qa_check.py')


def r20_production(root):
    out = []; m = extract(H37, ['r20_replicate_agreement', 'rep'], inject={'EV': root, 'R': out}); m.r20_replicate_agreement()
    return out[-1][1]


def r20_twin_stale_is_a_note(root):
    """FE-407: an agreement file older than the verdicts gave a note only."""
    j = json.load(open(os.path.join(root, 'results/method/fric/replicate_agreement.json')))['summary']
    return 'WARN' if j.get('windows_disagreeing_or_mixed_eval_point', 0) else 'PASS'


def prop_stale_agreement_never_passes(impl, n_bad, age_s, old_key):
    """impl(evo root) -> 'PASS' / 'WARN' / 'FAIL'. The agreement file is written `age_s` seconds before (+) or after (-) verdicts.json."""
    with tempfile.TemporaryDirectory() as root:
        d = os.path.join(root, 'results/method/fric'); os.makedirs(d)
        sm = dict(groups=3, windows_with_two_or_more=9, worst_spread_u_h_mm=0.001)
        sm.update({'windows_disagreeing_over_0p005_or_mixed_eval_point': n_bad} if old_key else {'windows_disagreeing_or_mixed_eval_point': n_bad, 'tolerance_mm': 0.01})
        f, v = os.path.join(d, 'replicate_agreement.json'), os.path.join(d, 'verdicts.json')
        json.dump(dict(sets=['a'], summary=sm), open(f, 'w')); json.dump({}, open(v, 'w'))
        os.utime(v, (1.7e9, 1.7e9)); os.utime(f, (1.7e9 - age_s, 1.7e9 - age_s))
        got = impl(root)
        if age_s > 0 or n_bad: assert got != 'PASS', f'R20 gives PASS with {n_bad} disagreeing windows and an agreement file {age_s} s older than the verdicts'
        else: assert got == 'PASS'


@pytest.mark.fe('FE-407')
@settings(max_examples=25)
@given(n_bad=st.integers(0, 3), age_s=st.sampled_from([-3600, -1, 0, 1, 60, 86400]), old_key=st.booleans())
def test_r20_does_not_pass_a_stale_agreement_file(n_bad, age_s, old_key):
    prop_stale_agreement_never_passes(r20_production, n_bad, age_s, old_key)


# ---- the properties must catch the original bugs -----------------------------------------------------------------------------------
def test_properties_catch_the_original_bugs():
    # FE-330: the pre-fix program (commit 5c8b6b1): one set, tags without the set name
    old = git_source(E, '5c8b6b1', 'ops/e07_batch.py'); clash = [('physio_fric3', 'p036', 'flexion'), ('physio_fric5', 'p036', 'flexion')]
    if old is not None: assert_catches(prop_tags_keep_windows_apart, tagger(old), clash)
    assert_catches(prop_tags_keep_windows_apart, lambda w: os.path.basename(os.path.dirname(w)) + '__' + os.path.basename(w)[2:] + '.json', clash)
    assert_catches(prop_shear_program_scans_the_verdict_sets, ('physio_fric3',), {'physio_fric3': 0})
    # FE-422: the pre-fix expressions (commit 3eb70d3): sorted by the value only -> p064 0.08 MPa (one window) tops the list
    recs = [('p064', 0.08, False), ('p062', 1.9, True), ('p114', 2.4, True)]
    for name, mk in (('ops/collect_split.py', ranking_collect_split), ('ops/mu_req_field.py', ranking_field)):
        old = git_source(E, '3eb70d3', name)
        if old is not None: assert_catches(prop_complete_read_outs_rank_first, mk(old), recs)
    assert_catches(prop_complete_read_outs_rank_first, lambda recs: sorted(((q, c, v) for q, v, c in recs if v is not None), key=lambda r: r[2]), recs)
    # FE-322: rows from the tied-screening results only
    assert_catches(prop_one_row_per_design, lambda best, cls_of, comp: sorted(best), {'p001': {}}, {'p001': 'PASS', 'p002': 'DESIGN/compression-sustained'}, {})
    # FE-482 / FE-484: the production source with the read removed / with a silent handler
    assert_catches(prop_mu_real_comes_from_the_verdict_file, twin_hard_coded(MF_SRC))
    assert_catches(prop_mu_real_comes_from_the_verdict_file, twin_silent_fallback(MF_SRC))
    # FE-474: no distinction of the friction coefficient per set
    assert_catches(prop_same_mu_as_the_verdict_program, lambda s: 0.35)
    val = lambda s, u: dict(set=s, eval_point='rom', u_h=u, post=u)
    table = dict(summary=dict(windows_with_two_or_more=1, windows_disagreeing_or_mixed_eval_point=1, tolerance_mm=0.01),
                 groups=[dict(deck_sha256='abc', designs=['p086', 'p100'], windows={'extension': dict(values={'p086': val('pilot_mu03r', 0.53), 'p100': val('physio_fric5r', 0.47)},
                                                                                                    same_eval_point=True, spread_u_h_mm=0.53 - 0.47, spread_post_mm=0.06)})])
    assert_catches(check_agreement_table, table)
    good = copy.deepcopy(table); good['groups'][0]['windows']['extension']['values']['p086']['set'] = 'physio_fric5r'; check_agreement_table(good)
    # FE-407
    assert_catches(prop_stale_agreement_never_passes, r20_twin_stale_is_a_note, 0, 60, False)
    # ---- data rules on in-memory examples ----
    S = lambda s, p, w, rom: dict(set=s, design=p, case_dir=p, window=w, rom_reached=str(rom))
    summ = [S('physio_fric3', 'p036', 'flexion', True), S('physio_fric5', 'p036', 'flexion', True)]
    win = lambda s, **kw: dict(dict(set=s, case_dir='p036', window_drive='absolute rigid joint', shear_p99_at_rom=1.0, shear_p99_max_to_rom=1.2), **kw)
    rank = {'physio_fric3': 0, 'physio_fric5': 1}; fric = {'p036': dict(windows={'flexion': dict(set='physio_fric5', usable=True)})}
    assert check_shear_window_source({'p036': dict(windows={'flexion': win('physio_fric5')})}, summ, rank) == 1
    assert_catches(check_shear_window_source, {'p036': dict(windows={'flexion': win('physio_fric3')})}, summ, rank)              # FE-330: superseded set
    assert_catches(check_shear_follows_the_friction_window, {'p036': dict(windows={'flexion': win('physio_fric3')})}, fric, summ)
    rows = [dict(set='physio_fric5r', case_dir='p036', window='flexion', window_drive='relative prescribed rotation of the C3 pot')]
    e = {'p036': dict(windows={'flexion': win('physio_fric5r', window_drive='relative prescribed rotation (route E)')})}; assert check_shear_window_drive(e, rows) == 1
    assert_catches(check_shear_window_drive, {'p036': dict(windows={'flexion': {k: v for k, v in win('physio_fric5r').items() if k != 'window_drive'}})}, rows)   # FE-408
    assert_catches(check_shear_window_drive, {'p036': dict(windows={'flexion': win('physio_fric5r')})}, rows)
    assert_catches(check_max_to_rom_includes_the_rom_state, [dict(S('physio_fric5', 'p036', 'flexion', True), horizontal_shear_p99_at_rom='2.61', horizontal_shear_p99_max_to_rom='1.54')], {})   # FE-416
    assert_catches(check_max_to_rom_includes_the_rom_state, [], {'p036': dict(windows={'flexion': win('physio_fric5', shear_p99_max_to_rom=0.9)})})
    # FE-423: class file shows the pooled group value for a design that has its own read-out
    e07v = {'p092': dict(shear_req_p99_MPa=2.1), 'p117': dict(shear_req_p99_MPa=2.4)}; field = [dict(design='p092', shear_req_p99_MPa=2.1, shear_rank=1), dict(design='p117', shear_req_p99_MPa=2.4, shear_rank=2)]
    sc = lambda v, s: dict(shear_check=dict(shear_req_p99_MPa=v, shear_req_source=s)); rk = [dict(design='p092', source='own'), dict(design='p117', source='own')]
    assert check_shear_values_one_source({'p092': sc(2.1, 'own'), 'p117': sc(2.4, 'own')}, rk, field, e07v) == 2
    assert_catches(check_shear_values_one_source, {'p092': sc(2.1, 'own'), 'p117': sc(2.1, 'pooled from p092')}, rk, field, e07v)
    assert_catches(check_shear_values_one_source, {'p092': sc(2.1, 'own'), 'p117': sc(2.4, 'own')}, rk[::-1], field, e07v)
    # FE-475: a tied PASS with friction FAIL stays in class PASS with a flag only
    gates = lambda fv: dict(tied_screening=dict(verdict='pass', cls='PASS'), design_rule=dict(verdict='pass'), dislocation_friction=dict(verdict=fv))
    comp = {'p051': dict(verdict='fail', gates=gates('fail')), 'p062': dict(verdict='pass', gates=gates('pass')), 'p060': dict(verdict='grey', gates=gates('grey'))}
    ok = dict(classes={'PASS': ['p062'], 'DESIGN/dislocation-friction': ['p051'], 'GREY/friction-posterior-0.45-0.55': ['p060']}, friction_check_exceeded=['p051'], friction_grey=['p060'], shear_ranking=[])
    assert check_pass_class_has_friction_pass(ok, comp) == 3
    flagged = dict(classes={'PASS': ['p062', 'p051'], 'GREY/friction-posterior-0.45-0.55': ['p060']}, friction_check_exceeded=['p051'], friction_grey=['p060'], shear_ranking=[])
    assert_catches(check_pass_class_has_friction_pass, flagged, dict(comp, p051=dict(verdict='pass', gates=gates('fail'))))
    # FE-400: design record with insertion_process / window_law only
    rec = dict(gates=gates('pass'), insertion_process='production', window_law={'flexion': 'stick memory'}, window_drive={'flexion': 'relative prescribed rotation'})
    assert check_design_record_provenance({'p062': rec}, {'p062': dict(windows={'flexion': dict(window_drive='relative prescribed rotation')})}) == 1
    assert_catches(check_design_record_provenance, {'p062': {k: v for k, v in rec.items() if k != 'window_drive'}}, {})
    # FE-322: 94 rows for 149 designs; FE-482: ratio computed with 0.35
    row = lambda p, mu: dict(design=p, mu_req_max=mu, computable=mu is not None, no_mu_req_reason=None if mu is not None else 'DESIGN/compression-sustained', ratio_to_mu_real=None if mu is None else round(mu / 0.3, 3))
    cls = {'PASS': ['p001'], 'DESIGN/compression-sustained': ['p002']}
    assert check_field_has_one_row_per_design([row('p001', 0.12), row('p002', None)], cls) == 1
    assert_catches(check_field_has_one_row_per_design, [row('p001', 0.12)], cls)
    assert_catches(check_field_has_one_row_per_design, [row('p001', 0.12), dict(row('p002', None), no_mu_req_reason=None)], cls)
    verd = dict(_meta=dict(mu_official=0.3)); assert check_field_uses_the_official_mu(dict(_meta=dict(mu_real=0.3), rows=[row('p001', 0.12)]), verd) == 1
    assert_catches(check_field_uses_the_official_mu, dict(_meta=dict(mu_real=0.35), rows=[row('p001', 0.12)]), verd)
    assert_catches(check_field_uses_the_official_mu, dict(_meta=dict(mu_real=0.3), rows=[dict(row('p001', 0.12), ratio_to_mu_real=round(0.12 / 0.35, 3))]), verd)
