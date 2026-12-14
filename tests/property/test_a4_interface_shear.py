"""Interface shear (biocage-evo/methods/e07_interface_shear.py, ops/e07_batch.py) and the unbalanced-state rule of the read-out.

Fixed errors behind these properties (DECISIONS 2026-11-02 18:00, 2026-11-04 11:30 and 14:20):
  FE-215  the hard / soft interface was taken from the mesh flag 'hard' (the interleave pattern), not from the FEBio element block
          that carries the material: in mixing-nozzle designs every value was on faces that are no material interface;
  FE-225  the shear at the intact-ROM state was interpolated over ALL states, also the ones the evaluation-state filter rejects;
  FE-201  states whose driven rigid body is not in balance (moment residual above 2 % of the target) were used as evaluation states
          (the joint moment of such a state is off by the residual: p062 extension read 1360 N mm where the neighbours give 1535).

How the production code is reached
  e07_interface_shear.py and e03_mu_req.py are imported (they have a __main__ guard); `interfaces` is run on generated voxel
  cages and compared with a brute-force count over the voxel neighbours. e07_batch.py works at import and its per-window logic
  is in the script body: the production statements are executed in a sandbox (paths redirected to a generated tree, worker pool
  replaced by a serial call of the production function `one`, the e07 subprocess replaced by a stand-in that writes the state
  series, `open` guarded), as in test_a4_fric_verdict_chain.py. Nothing of the script body is copied.
"""
import ast, json, os, shutil, tempfile, types
import xml.etree.ElementTree as ET
import numpy as np
import pytest
from hypothesis import given, settings, strategies as st
from _harness import E, P, load_module, assert_catches

COMMON = (os.path.join(E, 'common'),)
e03 = load_module(os.path.join(E, 'methods', 'e03_mu_req.py'), extra_sys_path=COMMON)
e07 = load_module(os.path.join(E, 'methods', 'e07_interface_shear.py'), extra_sys_path=COMMON)
h37 = load_module(os.path.join(P, 'scripts', '8_audit', 'h37_qa_check.py'))
EB = os.path.join(E, 'ops', 'e07_batch.py')
SRC = open(EB, encoding='utf-8').read()
N, T0, TP, MT = 10, 3.5, 4.0, 1500.0
TIMES = [round(T0 + (TP - T0) * i / N, 6) for i in range(1, N + 1)]


class Box:
    def __init__(self, base): self.base = str(base)
    def __enter__(self): self.d = tempfile.mkdtemp(dir=self.base); return self.d
    def __exit__(self, *a): shutil.rmtree(self.d, ignore_errors=True)


# ====================================================================================================================================
# FE-215  interface faces = faces between two elements of different FEBio material block
# ====================================================================================================================================
def write_cage(root, nx, ny, nz, block, in_cage, order, flag, jitter):
    """A voxel cage as h12 / h14 leave it: mesh npz (hexes, node coordinates Q, pattern flag 'hard'), cage_elems.npz (mesh index and
    FEBio block of every cage element), case.feb (block order), case.json. block / in_cage / flag: one entry per voxel."""
    node = lambda i, j, k: i + (nx + 1) * (j + (ny + 1) * k)
    Q = np.array([[i, j, k] for k in range(nz + 1) for j in range(ny + 1) for i in range(nx + 1)], float) * 0.2 + np.asarray(jitter)[:(nx + 1) * (ny + 1) * (nz + 1)]
    hexes = np.array([[node(i, j, k), node(i + 1, j, k), node(i + 1, j + 1, k), node(i, j + 1, k), node(i, j, k + 1), node(i + 1, j, k + 1), node(i + 1, j + 1, k + 1), node(i, j + 1, k + 1)]
                      for k in range(nz) for j in range(ny) for i in range(nx)])
    cd = os.path.join(root, 'case'); os.makedirs(cd); os.makedirs(os.path.join(root, 'meshes'))
    np.savez(os.path.join(root, 'meshes', 'cage.npz'), hexes=hexes, Q=Q, hard=np.array(flag, bool))
    idx = np.array([h for h in order if in_cage[h]], int)
    np.savez(os.path.join(cd, 'cage_elems.npz'), npz_index=idx, block=np.array([block[h] for h in idx]))
    root_x = ET.Element('febio_spec'); geo = ET.SubElement(root_x, 'Geometry')
    for name in ['C3_cortical', 'C4_cortical'] + sorted({block[h] for h in idx}, reverse=True): ET.SubElement(geo, 'Elements', type='hex8', name=name)
    ET.ElementTree(root_x).write(os.path.join(cd, 'case.feb'))
    json.dump(dict(params=dict(cage_npz='meshes/cage.npz')), open(os.path.join(cd, 'case.json'), 'w'))
    return cd


def neighbours(nx, ny, nz):
    """[(voxel a, voxel b, axis)] of every pair of voxels that share a face."""
    vox = lambda i, j, k: i + nx * (j + ny * k); out = []
    for k in range(nz):
        for j in range(ny):
            for i in range(nx):
                if i + 1 < nx: out.append((vox(i, j, k), vox(i + 1, j, k), 0))
                if j + 1 < ny: out.append((vox(i, j, k), vox(i, j + 1, k), 1))
                if k + 1 < nz: out.append((vox(i, j, k), vox(i, j, k + 1), 2))
    return out


def prop_interface_faces(impl, root, nx, ny, nz, block, in_cage, order, flag, jitter, monkeypatch):
    cd = write_cage(root, nx, ny, nz, block, in_cage, order, flag, jitter)
    monkeypatch.setattr(e07, 'P', root + os.sep); monkeypatch.setattr(h37, 'P', root)
    want = {frozenset((a, b)): ax for a, b, ax in neighbours(nx, ny, nz) if in_cage[a] and in_cage[b] and block[a] != block[b]}   # brute force
    faces, loc = impl(cd)
    got = [frozenset((a, b)) for a, b, *_ in faces]
    assert len(got) == len(set(got)), 'a face is returned twice'
    assert all(block[a] != block[b] for a, b, *_ in faces), 'a returned face lies inside one material block'
    assert set(got) == set(want), f'{len(got)} interface faces returned, {len(want)} faces between different blocks exist'
    phi = lambda h: float(block[h].rsplit('_', 1)[1])
    for a, b, n, horizontal, a_stiffer in faces:
        ax = want[frozenset((a, b))]
        assert abs(np.linalg.norm(n) - 1) < 1e-9 and abs(n[ax]) > 0.9, 'the face normal is not along the direction that joins the two elements'
        assert bool(horizontal) == (ax == 2) and bool(a_stiffer) == (phi(a) > phi(b))
    if len(set(block[h] for h in range(len(block)) if in_cage[h])) == 1: assert not faces, 'a cage with one material block has interface faces'
    names = [eb.get('name') for eb in ET.parse(os.path.join(cd, 'case.feb')).getroot().find('Geometry')]
    cage = [h for h in order if in_cage[h]]
    for h in cage:                                             # plot-file address of every cage element: (block number, position inside the block)
        assert loc[h] == (names.index(block[h]) + 1, [x for x in cage if block[x] == block[h]].index(h))
    assert h37.recount_faces(cd) == (len(want), len({block[h] for h in cage})), 'the QA recount (h37 R3) disagrees with the brute-force count'


def twin_mesh_flag(cd):
    """First e07 version: 'material' = the mesh flag 'hard' (the interleave pattern)."""
    cj = json.load(open(os.path.join(cd, 'case.json'))); m = np.load(e07.P + cj['params']['cage_npz'])
    ce = np.load(os.path.join(cd, 'cage_elems.npz'), allow_pickle=True); hexes, X, hard = m['hexes'], m['Q'], m['hard']
    fmap, out = {}, []
    for h in ce['npz_index']:
        for f in e07.FACES: nodes = hexes[h][list(f)]; fmap.setdefault(tuple(sorted(nodes)), []).append((int(h), nodes))
    for v in fmap.values():
        if len(v) != 2 or hard[v[0][0]] == hard[v[1][0]]: continue
        (a, na), (b, nb) = v; p = X[na]; n = np.cross(p[2] - p[0], p[3] - p[1]); n /= np.linalg.norm(n)
        out.append((a, b, n, abs(n[2]) > 0.7, bool(hard[a])))
    return out, {}


PALETTES = (['cage_mix_0.5'], ['cage_soft_0.0', 'cage_hard_1.0'], ['cage_mix_0.25', 'cage_mix_0.5', 'cage_mix_0.75'], ['cage_mix_0.0', 'cage_mix_0.3333', 'cage_mix_1.0'])


@st.composite
def voxel_cage(draw):
    nx, ny, nz = (draw(st.integers(1, 3)) for _ in range(3)); n = nx * ny * nz; pal = draw(st.sampled_from(PALETTES))
    block = [pal[i] for i in draw(st.lists(st.integers(0, len(pal) - 1), min_size=n, max_size=n))]
    in_cage = draw(st.lists(st.sampled_from([True, True, True, False]), min_size=n, max_size=n)); in_cage[draw(st.integers(0, n - 1))] = True
    jitter = draw(st.lists(st.tuples(*[st.floats(-0.01, 0.01)] * 3), min_size=64, max_size=64))
    return nx, ny, nz, block, in_cage, draw(st.permutations(range(n))), draw(st.lists(st.booleans(), min_size=n, max_size=n)), jitter


@pytest.mark.fe('FE-215')
@settings(max_examples=80)
@given(c=voxel_cage())
def test_interface_faces_lie_between_different_material_blocks(tmp_path, monkeypatch, c):
    with Box(tmp_path) as root: prop_interface_faces(e07.interfaces, root, *c, monkeypatch)


@pytest.mark.fe('FE-215')
def test_interface_property_catches_the_mesh_flag(tmp_path, monkeypatch):
    """A mixing-nozzle cage: one material block, the pattern flag alternates inside it (axial and radial mix designs before 2026-11-04)."""
    one_block = (2, 2, 2, ['cage_mix_0.5'] * 8, [True] * 8, list(range(8)), [True, False] * 4, [(0.0, 0.0, 0.0)] * 64)
    with Box(tmp_path) as root: assert_catches(prop_interface_faces, twin_mesh_flag, root, *one_block, monkeypatch)
    two = (2, 1, 1, ['cage_mix_0.25', 'cage_mix_0.75'], [True] * 2, [0, 1], [True, True], [(0.0, 0.0, 0.0)] * 64)      # a real interface that the flag does not see
    with Box(tmp_path) as root: assert_catches(prop_interface_faces, twin_mesh_flag, root, *two, monkeypatch)


# ====================================================================================================================================
# window logs shared by the two tests below
# ====================================================================================================================================
def write_window_logs(wd, name, moment, residual):
    """drive.txt (joint moment) and C3pot.txt (rigid body, moment residual in Mx) of one window; None in moment = state not logged."""
    os.makedirs(wd, exist_ok=True)
    json.dump(dict(control='rotation', target_moment_Nmm=MT, windows=[dict(name=name, dof='Ry', sign=1, t0=T0, t_peak=TP, t1=TP)]), open(os.path.join(wd, 'physio_schedule.json'), 'w'))
    keep = [i for i in range(N) if moment[i] is not None]
    open(os.path.join(wd, 'drive.txt'), 'w').write(''.join(f'*Step  = 1\n*Time  = {TIMES[i]!r}\n*Data  = x\n1,0,0,0,0,{moment[i]!r},0\n' for i in keep))
    open(os.path.join(wd, 'C3pot.txt'), 'w').write(''.join(f'*Step  = 1\n*Time  = {TIMES[i]!r}\n*Data  = x\n2,0,0,0,0,0.01,0,0,0,-100,{residual[i]!r},0,0\n' for i in keep))
    return json.load(open(os.path.join(wd, 'physio_schedule.json')))


# ====================================================================================================================================
# FE-201  a state with a rigid-body moment residual above 2 % of the target is never an evaluation state
# ====================================================================================================================================
def prop_unbalanced_states_never_bracket(bracket, root, m_max, residual, offset):
    """Linear moment ramp to m_max; the unbalanced states read the ramp value + offset (below the spike rule, so only the residual
    rule can reject them). The read-out must equal the read-out of the same window without those states."""
    limit = e03.DYN_M * MT; off = [r > limit for r in residual]
    ramp = [m_max * (i + 1) / N + (offset[i] if off[i] else 0.0) for i in range(N)]
    sch = write_window_logs(os.path.join(root, 'full'), 'extension', ramp, residual)
    write_window_logs(os.path.join(root, 'clean'), 'extension', [None if off[i] else ramp[i] for i in range(N)], residual)
    r = bracket(os.path.join(root, 'full'), sch)['extension']; ref = bracket(os.path.join(root, 'clean'), sch)['extension']
    bad = {TIMES[i] for i in range(N) if off[i]}
    assert not bad & set(r['valid_times']), 'an unbalanced state (moment residual above 2 % of the target) is an evaluation state'
    assert set(r['valid_times']) == set(TIMES) - bad, 'a balanced state of a clean ramp was dropped'
    assert r['t_a'] not in bad and r['t_b'] not in bad, 'the target bracket uses an unbalanced state'
    assert r['reached'] == ref['reached'] and abs(r['t'] - ref['t']) < 1e-12 and r['M'] == ref['M'], \
        f'the read-out changes with the unbalanced states: reached {r["reached"]} t {r["t"]} vs {ref["reached"]} t {ref["t"]} without them'
    assert r['check']['n_dyn'] == len(bad)


def twin_no_residual_check(cd, sch):
    """Before 2026-11-02 evening: the read-out did not look at the rigid-body residual (same as a window without C3pot.txt)."""
    blind = cd + '_blind'; shutil.copytree(cd, blind); os.remove(os.path.join(blind, 'C3pot.txt'))
    return e03.target_bracket(blind, sch)


@pytest.mark.fe('FE-201')
@settings(max_examples=80)
@given(m_max=st.sampled_from([600.0, 1450.0, 1500.0, 1535.0, 2400.0]),
       residual=st.lists(st.sampled_from([0.0, 0.0, 0.0, 5.0, 29.0, 30.0, 30.001, 184.0, 1795.0]), min_size=N, max_size=N),
       offset=st.lists(st.sampled_from([-200.0, -175.0, 60.0, 100.0, 200.0]), min_size=N, max_size=N))
def test_unbalanced_states_never_enter_the_bracket(tmp_path, m_max, residual, offset):
    """Residual values include exactly 2 % of the target (30 N mm: kept) and just above it (dropped)."""
    with Box(tmp_path) as root: prop_unbalanced_states_never_bracket(e03.target_bracket, root, m_max, residual, offset)


@pytest.mark.fe('FE-201')
def test_bracket_property_catches_the_missing_residual_check(tmp_path):
    res = [0.0] * N; res[7] = 184.0                            # the ramp ends at 1450 N mm (target not reached); one unbalanced state reads 1260 + 200
    with Box(tmp_path) as root: assert_catches(prop_unbalanced_states_never_bracket, twin_no_residual_check, root, 1450.0, res, [200.0] * N)
    res = [0.0] * N; res[8] = 184.0                            # p062 extension: the state before the target reads 175 N mm low
    with Box(tmp_path) as root: assert_catches(prop_unbalanced_states_never_bracket, twin_no_residual_check, root, 1535.0, res, [-175.0] * N)


# ====================================================================================================================================
# FE-225  e07_batch: the shear at the intact-ROM state is interpolated over the valid states only
# ====================================================================================================================================
_PLANS = {}


def _plan(src):
    if src not in _PLANS:
        plan, closed = [], False
        for node in ast.parse(src).body:
            tg = {t.id for t in getattr(node, 'targets', []) if isinstance(t, ast.Name)}; seg = ast.get_source_segment(src, node) or ''
            if tg & {'E', 'R', 'OUT'} or seg.startswith(('sys.path.insert', 'print(', 'for r in sorted(out, key')): continue   # paths from the sandbox; table prints not run
            if isinstance(node, ast.With) and 'ThreadPoolExecutor' in seg: plan.append(('pool', None)); continue
            plan.append(('exec', compile(ast.Module(body=[node], type_ignores=[]), EB, 'exec')))
            if seg.startswith('json.dump(dict(meta=meta'): closed = True; break
        assert closed and [k for k, _ in plan].count('pool') == 1, 'e07_batch.py changed its layout: adapt the sandbox'
        _PLANS[src] = plan
    return _PLANS[src]


def run_e07_batch(root, e07_of, src=SRC):
    """Run the production statements on root/al_v2 and root/evo/results/method/fric/compare.json; -> rows of e07_summary.csv (dicts)."""
    ev = os.path.join(root, 'evo')

    def guarded_open(path, mode='r', *a, **k):
        if any(c in mode for c in 'wax+') and not os.path.abspath(path).startswith(os.path.abspath(root) + os.sep):
            raise RuntimeError(f'sandbox: a statement tried to write outside the sandbox: {path}')
        return open(path, mode, *a, **k)

    def fake_run(cmd, **kw):                                   # stand-in of methods/e07_interface_shear.py <window dir> <out.json>
        json.dump(e07_of(cmd[-2]), open(cmd[-1], 'w')); return types.SimpleNamespace(returncode=0, stderr='')

    ns = dict(__name__='_sandbox_', E=ev, R=os.path.join(root, 'al_v2') + os.sep, OUT=os.path.join(ev, 'results', 'method', 'fric', 'e07'), open=guarded_open)
    for kind, code in _plan(src):
        if kind == 'pool': ns['subprocess'] = types.SimpleNamespace(run=fake_run); ns['done'] = [x for x in map(ns['one'], ns['wds']) if x]
        else: exec(code, ns)
    return ns['out']


def prop_rom_shear_uses_valid_states(src, root, a, b, rejected, t_rom, outlier):
    """Shear on the valid states = a + b (t - 3.5); the rejected states (unbalanced rigid body) carry an outlier. The value at the
    intact-ROM time and the maximum up to it must come from the valid states; the insertion value is the t 3.5 state (not t 0)."""
    wd = os.path.join(root, 'al_v2', 'physio_fric3', 'p139_gpu2', 'w_extension')
    write_window_logs(wd, 'extension', [800.0 * (i + 1) / N for i in range(N)], [184.0 if i in rejected else 0.0 for i in range(N)])
    open(os.path.join(wd, 'case.log'), 'w').write(' N O R M A L   T E R M I N A T I O N\n'); open(os.path.join(wd, 'case.xplt'), 'w').close()
    f = lambda t: a + b * (t - T0); cls = lambda v: dict(shear_p99=v, shear_max=1.5 * v, peel_max=0.1 * v)
    states = [dict(time=0.0, horizontal=cls(0.01)), dict(time=3.0, horizontal=cls(0.02)), dict(time=T0, horizontal=cls(f(T0)))]
    states += [dict(time=TIMES[i], horizontal=cls(outlier if i in rejected else f(TIMES[i]))) for i in range(N)]
    os.makedirs(os.path.join(root, 'evo', 'results', 'method', 'fric'))
    json.dump([dict(set='physio_fric3', design='p139', case_dir='p139_gpu2', window='extension', rom_reached=True, t_rom=t_rom, u_h_at_rom=0.3)],
              open(os.path.join(root, 'evo', 'results', 'method', 'fric', 'compare.json'), 'w'))
    out = run_e07_batch(root, lambda w: dict(n_faces=12, states=states, horizontal_max_over_states=cls(1.0)), src)
    assert len(out) == 1; r = out[0]
    assert abs(r['horizontal_shear_p99_at_rom'] - f(t_rom)) < 1e-9, f'shear at the ROM state {r["horizontal_shear_p99_at_rom"]}, the valid states give {f(t_rom)}'
    assert abs(r['horizontal_shear_p99_max_to_rom'] - max(f(T0), f(t_rom))) < 1e-9, 'the maximum up to the ROM state contains a rejected state'
    assert r['horizontal_shear_p99_insertion'] == f(T0), 'the insertion value is not the state at t 3.5'


BUG_ALL_STATES = lambda: (SRC.replace('keep = np.isin(np.round(t_all, 6), np.round(vt, 6)) | (t_all <= 3.5 + 1e-9)', 'keep = np.ones(len(t_all), bool)'),
                          SRC.count('keep = np.isin(np.round(t_all, 6), np.round(vt, 6)) | (t_all <= 3.5 + 1e-9)'))


@st.composite
def shear_case(draw):
    rejected = draw(st.sets(st.integers(0, N - 1), max_size=4)); valid = [i for i in range(N) if i not in rejected]
    if not valid: valid = [N - 1]; rejected.discard(N - 1)
    t_rom = draw(st.one_of(st.sampled_from([TIMES[i] for i in valid]), st.floats(T0 + 0.001, TIMES[valid[-1]])))      # the ROM time lies inside the valid states
    return draw(st.floats(0.5, 5.0)), draw(st.floats(-0.9, 6.0)), rejected, t_rom, draw(st.sampled_from([50.0, 99.0]))


@pytest.mark.fe('FE-225')
@settings(max_examples=40)
@given(c=shear_case())
def test_rom_shear_is_interpolated_over_valid_states(tmp_path, c):
    with Box(tmp_path) as root: prop_rom_shear_uses_valid_states(SRC, root, *c)


@pytest.mark.fe('FE-225')
def test_shear_property_catches_interpolation_over_all_states(tmp_path):
    bug, n = BUG_ALL_STATES(); assert n == 1, 'e07_batch.py no longer contains the valid-state mask: rewrite this buggy twin'
    with Box(tmp_path) as root: assert_catches(prop_rom_shear_uses_valid_states, bug, root, 3.0, 1.0, {5}, (TIMES[5] + TIMES[6]) / 2, 99.0)   # ROM time next to a rejected state
    with Box(tmp_path) as root: assert_catches(prop_rom_shear_uses_valid_states, bug, root, 3.0, 1.0, {2}, TIMES[8], 99.0)                      # rejected state before the ROM: the maximum
