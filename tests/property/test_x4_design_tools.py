"""Design tools next to the verdict chain: the geometry compiler's void rule, the estimator targets, the official friction coefficient.

Fixed errors behind these properties (QA audits 2026-11-18 and 2026-11-21; RETRACTED RT-06; biocage-evo DECISIONS 2026-11-18):
  FE-701  biocage-evo/ops/geom_compile.py S4 tested 'total void >= 50 %' plus 'some void touches both endplates' on DIFFERENT void
          regions: a large pocket with a 0.6 mm floor plus a separate small through hole was accepted (total 0.554, through-void 0.038).
          Fixed: the one connected void region that touches both endplates must hold >= 50 % of the disc-space volume and meet each
          endplate over >= MIN_VOID_FACE of the footprint;
  FE-727  the first estimator run (ops/surrogate_fit.py) fitted |posterior| in both windows and compared the flexion target with the
          posterior limits; fric_compare judges the SIGNED posterior (extension, intact ROM) and the any-direction translation u_h
          (flexion, 1.5 N m). The target must use the sign, window and evaluation point fric_compare uses for that limit;
  FE-708  after PI decision 9 (mu 0.3 official) dependent constants still said 0.35 (mu_req_field MU_REAL - tested by FE-482 -, the
          round-2 scoring constant MU_REAL of ops/propose_round.py and the registry text of configuration FRIC).

How the production code is reached
  geom_compile.compile_spec needs the real base mesh and footprint, so the S4 statements themselves are located in its syntax tree
  and executed on generated voxel designs (with the production `grid`). The estimator's target selection is a loop inside
  surrogate_fit.main (which fits Gaussian processes and writes results): that loop statement is located and executed on generated
  verdict records with a stand-in `run` that records what would be fitted. Constants are read with extract(). Nothing is written.
"""
import ast, collections, csv, glob, json, os, re
import numpy as np
import pytest
from hypothesis import given, settings, strategies as st
from _harness import E, HS, RES, extract, extract_source, assert_catches

GC = os.path.join(E, 'ops', 'geom_compile.py'); GC_SRC = open(GC, encoding='utf-8').read()
SF = os.path.join(E, 'ops', 'surrogate_fit.py'); SF_SRC = open(SF, encoding='utf-8').read()
PR = os.path.join(E, 'ops', 'propose_round.py')


# ====================================================================================================================================
# FE-701  geom_compile S4: the void fraction is that of the ONE connected void region that touches both endplates
# ====================================================================================================================================
_S4 = {}


def s4_block(src):
    if src not in _S4: _S4[src] = _s4_block(src)
    return _S4[src]


def _s4_block(src):
    """Compiled statements of compile_spec from 'g = grid(F, solid)' to "chk['S4_void'] = ..." (the S4 rule, production text)."""
    fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == 'compile_spec')
    seg = lambda n: ast.get_source_segment(src, n) or ''
    i0 = next(i for i, n in enumerate(fn.body) if seg(n).startswith('g = grid(F, solid)'))
    i1 = next(i for i, n in enumerate(fn.body) if seg(n).startswith("chk['S4_void'] ="))
    body = [n for n in fn.body[i0:i1 + 1] if not seg(n).startswith("chk['S3_one_part']")]
    return compile(ast.Module(body=body, type_ignores=[]), GC, 'exec')


GCX = extract(GC, ['grid', 'MIN_VOID_FACE'], allow_calls=())


def s4(src, solid3, hcol):
    """Run the S4 statements on a voxel design solid3[i, j, k] (all columns active) with column heights hcol[i, j]."""
    from scipy import ndimage
    nx, ny, K = solid3.shape; gi, gj, lay = (a.ravel() for a in np.meshgrid(np.arange(nx), np.arange(ny), np.arange(K), indexing='ij'))
    F = dict(gi=gi, gj=gj, layer=lay, n=len(gi), K=K, hcol=hcol[gi, gj])
    ns = dict(F=F, solid=solid3[gi, gj, lay], K=K, np=np, ndimage=ndimage, grid=GCX.grid, MIN_VOID_FACE=GCX.MIN_VOID_FACE)
    exec(s4_block(src), ns); return ns['chk']['S4_void']


def reference_s4(solid3, hcol):
    """Brute force: 6-connected void regions, the largest (by volume) that touches layer 0 and layer K-1."""
    nx, ny, K = solid3.shape; lab = -np.ones(solid3.shape, int); regions = []
    for start in zip(*np.where(~solid3)):
        if lab[start] >= 0: continue
        q = [start]; lab[start] = len(regions); cells = []
        while q:
            c = q.pop(); cells.append(c)
            for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                m = (c[0] + d[0], c[1] + d[1], c[2] + d[2])
                if all(0 <= m[a] < solid3.shape[a] for a in range(3)) and not solid3[m] and lab[m] < 0: lab[m] = len(regions); q.append(m)
        regions.append(cells)
    total = hcol.sum()                                                    # sum over elements of hcol / K
    vol = lambda cells: sum(hcol[i, j] for i, j, _ in cells) / K / total           # element volume = column height / K
    through = [c for c in regions if any(k == 0 for _, _, k in c) and any(k == K - 1 for _, _, k in c)]
    if not through: return False, 0.0
    main = max(through, key=vol); top = sum(1 for _, _, k in main if k == K - 1) / (nx * ny); bot = sum(1 for _, _, k in main if k == 0) / (nx * ny)
    return bool(vol(main) >= 0.5 and min(top, bot) >= GCX.MIN_VOID_FACE), vol(main)


def prop_s4_is_the_through_region(src, solid3, hcol):
    got = s4(src, solid3, hcol); ok, vt = reference_s4(solid3, hcol)
    assert abs(got['void_fraction_through_both_endplates'] - round(vt, 4)) <= 1e-4, f'S4 through-void {got["void_fraction_through_both_endplates"]}, connected region gives {vt:.4f}'
    assert got['ok'] == ok, f'S4 ok {got["ok"]} (total void {got["void_fraction_volume"]}), rule on the through-region says {ok}'


def probe(n=10, K=8):
    """Large pocket over 80 % of the footprint with a one-layer floor at the lower endplate + a separate one-column through hole."""
    s = np.ones((n, n, K), bool); s[1:n - 1, 1:n - 1, 1:] = False; s[n - 1, n - 1, :] = False; s[n - 2, n - 1, :] = True
    return s


BUG_TOTAL_VOID = lambda: GC_SRC.replace("ok=bool(vthrough >= 0.5 and min(face_top, face_bot) >= MIN_VOID_FACE)", "ok=bool(vf >= 0.5 and len(through) > 0)")


@st.composite
def designs(draw):
    nx, ny, K = draw(st.integers(3, 7)), draw(st.integers(3, 7)), draw(st.integers(2, 5))
    p = draw(st.floats(0.15, 0.75)); rng = np.random.default_rng(draw(st.integers(0, 2 ** 31)))
    s = rng.random((nx, ny, K)) < p
    if draw(st.booleans()):                                              # a carved pocket that may or may not reach both endplates
        i, j = draw(st.integers(0, nx - 1)), draw(st.integers(0, ny - 1)); k0, k1 = sorted((draw(st.integers(0, K - 1)), draw(st.integers(0, K - 1))))
        s[max(0, i - 1):i + 2, max(0, j - 1):j + 2, k0:k1 + 1] = False
    return s, rng.uniform(0.5, 1.5, (nx, ny))


@pytest.mark.fe('FE-701')
@settings(max_examples=80)
@given(d=designs())
def test_void_rule_is_evaluated_on_the_connected_through_region(d):
    prop_s4_is_the_through_region(GC_SRC, *d)


@pytest.mark.fe('FE-701')
def test_void_property_catches_the_total_void_rule():
    bug = BUG_TOTAL_VOID(); assert bug != GC_SRC, 'geom_compile.py changed its S4 rule text: rewrite this buggy twin'
    s = probe(); h = np.ones(s.shape[:2])
    prop_s4_is_the_through_region(GC_SRC, s, h)
    assert not s4(GC_SRC, s, h)['ok'] and s4(GC_SRC, s, h)['void_fraction_volume'] >= 0.5      # the probe: refused today
    assert_catches(prop_s4_is_the_through_region, bug, s, h)


# ====================================================================================================================================
# FE-727  estimator targets: the quantity, sign, window and evaluation point that fric_compare compares with the limit
# ====================================================================================================================================
TARGET = {'post_ext': ('extension', 'ROM', 'posterior'), 'uh_flex': ('flexion', '1.5Nm', 'any')}      # surrogate_fit docstring + fric_compare limits


def fc_value(x, kind):
    """What fric_compare compares with the limit at the window's evaluation point: signed posterior vs 0.45 / 0.55, u_h vs 1 mm."""
    if x['eval_point'] == '1.5Nm': return x['post_at_1p5Nm'] if kind == 'posterior' else x['u_h_at_1p5Nm']
    return x['post_at_rom'] if kind == 'posterior' else x['u_h_at_rom']


_LOOP = {}


def target_loop(src):
    if src not in _LOOP: _LOOP[src] = _target_loop(src)
    return _LOOP[src]


def _target_loop(src):
    fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == 'main')
    loop = [n for n in fn.body if isinstance(n, ast.For) and (ast.get_source_segment(src, n) or '').startswith("for wn, ev, name in (('extension'")]
    assert len(loop) == 1, 'surrogate_fit.main changed its target loop: adapt this test'
    return compile(ast.Module(body=loop, type_ignores=[]), SF, 'exec')


def run_targets(src, verd, byd):
    fitted = {}
    def run(name, sel, yv, log, extra=None, sets=('G', 'D'), unit=''):
        fitted[name] = list(zip([r['design'] for r in sel], yv)); ns['out']['targets'][name] = {}
    ns = dict(verd=verd, byd=byd, PROC_G=('physio_relG', 'physio_relGr', 'physio_relG_pl'), run=run, out=dict(targets={}), np=np)
    exec(target_loop(src), ns); return fitted


def prop_targets_match_the_verdict_quantity(src, verd):
    byd = {p: dict(design=p, mu_req_extension='0.2', mu_req_flexion='0.25') for p in verd}
    fitted = run_targets(src, verd, byd)
    assert set(fitted) == set(TARGET), f'targets fitted {sorted(fitted)}'
    for name, (wn, ev, kind) in TARGET.items():
        want = {p: fc_value(d['windows'][wn], kind) for p, d in sorted(verd.items()) if (d['windows'].get(wn) or {}).get('usable')
                and d['windows'][wn]['eval_point'] == ev and fc_value(d['windows'][wn], kind) is not None}
        got = dict(fitted[name])
        assert got == want, f'{name}: fitted {got}, fric_compare compares {want} ({kind} translation, {wn} at {ev})'


@st.composite
def verdict_records(draw):
    out = {}
    for i in range(draw(st.integers(2, 8))):
        wins = {}
        for wn in ('flexion', 'extension'):
            ev = draw(st.sampled_from(['1.5Nm', 'ROM', None]))
            sgn = -1.0 if wn == 'flexion' and draw(st.booleans()) else 1.0     # flexion read-outs are anterior (negative posterior)
            wins[wn] = dict(set=draw(st.sampled_from(['pilot_mu03r', 'pilot_mu03Gr'])), case_dir=f'p{i:03d}_gpu1', usable=ev is not None, eval_point=ev,
                            post_at_rom=sgn * draw(st.floats(0.0, 0.9)), u_h_at_rom=draw(st.floats(0.0, 1.2)),
                            post_at_1p5Nm=sgn * draw(st.floats(0.0, 0.9)), u_h_at_1p5Nm=draw(st.floats(0.0, 1.2)), fallback=None)
        out[f'p{i:03d}'] = dict(windows=wins)
    return out


BUG_ABS_POSTERIOR = lambda: SF_SRC.replace("val = w['u_h_at_1p5Nm'] if wn == 'flexion' else w['post_at_rom']", "val = abs(w['post_at_1p5Nm'] if wn == 'flexion' else w['post_at_rom'])")


@pytest.mark.fe('FE-727')
@settings(max_examples=60)
@given(verd=verdict_records())
def test_estimator_targets_are_the_quantities_the_verdict_compares(verd):
    prop_targets_match_the_verdict_quantity(SF_SRC, verd)


@pytest.mark.fe('FE-727')
def test_target_property_catches_the_absolute_posterior():
    bug = BUG_ABS_POSTERIOR(); assert bug != SF_SRC, 'surrogate_fit.py changed its target line: rewrite this buggy twin'
    w = lambda ev, post, uh: dict(set='pilot_mu03r', case_dir='p086_gpu1', usable=True, eval_point=ev, post_at_rom=post, u_h_at_rom=uh, post_at_1p5Nm=post, u_h_at_1p5Nm=uh, fallback=None)
    verd = {'p086': dict(windows=dict(flexion=w('1.5Nm', -0.31, 0.62), extension=w('ROM', 0.44, 0.47)))}
    assert_catches(prop_targets_match_the_verdict_quantity, bug, verd)


@pytest.mark.data
@pytest.mark.fe('FE-727')
def test_latest_estimator_targets_equal_the_signed_verdict_read_outs():
    vf = os.path.join(RES, 'fric', 'verdicts.json')
    files = sorted(f for f in glob.glob(os.path.join(E, 'results', 'surrogate', 'loo_predictions_*.csv')) if re.search(r'_\d{4}-\d{2}-\d{2}\.csv$', f))
    if not files or not os.path.exists(vf): pytest.skip('no estimator prediction file or no verdicts.json')
    if os.path.getmtime(vf) > os.path.getmtime(files[-1]): pytest.skip('verdicts.json is newer than the latest estimator run: targets are rerun data')
    verd = json.load(open(vf)); n = 0; bad = []
    for r in csv.DictReader(open(files[-1])):
        if r['target'] not in TARGET: continue
        wn, ev, kind = TARGET[r['target']]; x = verd[r['design']]['windows'][wn]; n += 1
        if x['eval_point'] != ev or abs(float(r['y']) - fc_value(x, kind)) > 1e-9: bad.append((r['target'], r['design'], r['y'], fc_value(x, kind)))
    assert not bad, bad[:5]
    assert n > 100, f'{n} target rows checked'


# ====================================================================================================================================
# FE-708  every constant that stands for the official friction coefficient equals verdicts.json _meta.mu_official
# ====================================================================================================================================
def check_mu(values, official):
    return [f'{k}: {v} != official {official}' for k, v in values.items() if v is None or abs(v - official) > 1e-12]


@pytest.mark.data
@pytest.mark.fe('FE-708')
def test_official_friction_coefficient_is_used_everywhere_it_is_restated():
    vf = os.path.join(RES, 'fric', 'verdicts.json'); reg = os.path.join(HS, 'platform_capabilities.json')
    if not (os.path.exists(vf) and os.path.exists(reg)): pytest.skip('verdicts.json or platform_capabilities.json absent')
    official = json.load(open(vf))['_meta']['mu_official']
    desc = json.load(open(reg))['configs']['FRIC']['desc']; m = re.search(r'mu ([0-9.]+)', desc)
    values = {'ops/propose_round.py MU_REAL': extract(PR, ['MU_REAL']).MU_REAL, 'configs.FRIC.desc (first coefficient)': float(m.group(1)) if m else None}
    assert not check_mu(values, official), check_mu(values, official)
    assert check_mu({'ops/propose_round.py MU_REAL': 0.35}, 0.3) and check_mu({'configs.FRIC.desc': None}, 0.3)          # the 2026-11-21 state
