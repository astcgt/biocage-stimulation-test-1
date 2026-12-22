"""Launch gate for a compiled (Design-Grammar) cage mesh (2026-12-23; PI pending item 43 (b): every compiled mesh failed h24).

Standing rule behind these properties (not a fixed verdict error):
  A case may only run when its model is built by the CURRENT code. For a family mesh h24 rebuilds the mesh with h12 and compares. A
  compiled mesh (../biocage-evo/ops/geom_compile.py relabels the lattice of an h12 family mesh) gets the same rule in two steps: the
  family mesh it names is current, and the specification stored in the mesh file, compiled now, gives the same arrays. The gate must
  not exempt compiled meshes: a mesh whose arrays, specification or height do not match is refused.
  The launch fingerprint of a family-mesh case keeps its five keys (stored preflights stay valid); a compiled case adds the compiler
  and the mesh file.

How the production code is reached: h24_preflight.py and geom_compile.py have __main__ guards and are imported. Meshes are compiled
into a temporary directory; the shared mesh cache is only read.
"""
import json, os, shutil, tempfile
import numpy as np
import pytest
from _harness import P, E, load_module, assert_catches

h24 = load_module(os.path.join(P, 'scripts', '5_compute', 'h24_preflight.py'))
G = load_module(os.path.join(E, 'ops', 'geom_compile.py'))

BASE = 'human_study/al/meshes/cage_A_axial_mix_d0.800.npz'
SPEC = dict(name='gate_test', base_mesh=BASE, fabrication='interleave', solid=dict(op='ring', outer=0.0, inner=0.8),
            phi=[dict(where=dict(op='face', side='bottom', lo=0.0, hi=0.6), value=0.0, mode='set')], source='property test', mechanism=None)
S = json.load(open(h24.SETTINGS))
PRM = dict(fsu=S['classes']['human_study/al_v2/pilot_mu03G/']['fsu'], frame=S['common']['frame'], d=0.8)

pytestmark = pytest.mark.skipif(not os.path.exists(os.path.join(P, BASE)), reason='family mesh at 0.8 mm is not in the cache')


def resave(src, dst, **change):
    z = np.load(src); d = {k: z[k] for k in z.files}; d.update(change); np.savez_compressed(dst, **d)


@pytest.fixture(scope='module')
def meshes():
    td = tempfile.mkdtemp(prefix='x10_'); good = os.path.join(td, 'good.npz')
    rep, _ = G.compile_spec(SPEC, good); assert rep['built'], rep['checks']
    z = np.load(good); info = json.loads(str(z['info'])); cage = np.where(z['region'] == 0)[0]
    bad = {}
    phi = z['phi'].copy(); phi[cage[0]] = 0.5 if phi[cage[0]] != 0.5 else 0.25; bad['phi of one element changed'] = dict(phi=phi)
    reg = z['region'].copy(); reg[cage[0]] = 1; bad['one solid element made void'] = dict(region=reg)
    i2 = dict(info); i2.pop('grammar_spec'); bad['no stored specification'] = dict(info=json.dumps(i2))
    i3 = dict(info); i3['grammar_spec'] = dict(SPEC, solid=dict(op='ring', outer=0.0, inner=1.2)); bad['stored specification is another design'] = dict(info=json.dumps(i3))
    files = {}
    for k, ch in bad.items():
        files[k] = os.path.join(td, k.replace(' ', '_') + '.npz'); resave(good, files[k], **ch)
    yield good, files, td
    shutil.rmtree(td, ignore_errors=True)


def prop_compiled_gate(mesh_ok, good, bad):
    assert mesh_ok(good, PRM) is True, 'a freshly compiled mesh is refused'
    for k, f in bad.items():
        assert not mesh_ok(f, PRM), f'accepted a compiled mesh with: {k}'
    assert not mesh_ok(good, dict(PRM, d=0.5)), 'accepted a mesh compiled on the 0.8 mm lattice for a 0.5 mm case'


def test_compiled_mesh_gate(meshes):
    good, bad, _ = meshes
    prop_compiled_gate(h24.mesh_current, good, bad)


def test_gate_property_catches_an_exemption(meshes):
    good, bad, _ = meshes
    assert_catches(prop_compiled_gate, lambda npz, prm: True, good, bad)                      # 'compiled meshes are exempt'


def test_gate_property_catches_the_old_gate(meshes):
    good, bad, _ = meshes

    def old(npz, prm):                                                                       # before 2026-12-23: h12 was asked for gradient 'grammar' and failed
        return False
    assert_catches(prop_compiled_gate, old, good, bad)


def test_family_mesh_still_passes_by_the_h12_rebuild():
    assert h24.mesh_current(os.path.join(P, BASE), PRM) is True


def prop_fingerprint(fingerprint, td, good):
    def case(name, npz):
        cd = os.path.join(td, name); os.makedirs(cd, exist_ok=True); open(os.path.join(cd, 'case.feb'), 'w').write('<febio_spec/>')
        json.dump(dict(cage_npz=npz), open(cd + '_params.json', 'w')); return cd
    fam = fingerprint(case('fam', BASE)); comp = fingerprint(case('comp', good))
    assert sorted(fam) == ['feb', 'h12', 'h14', 'lib', 'settings'], f'family-mesh fingerprint changed: {sorted(fam)} (stored preflights would all become invalid)'
    assert set(comp) == set(fam) | {'geom_compile', 'cage_npz'}, f'compiled-mesh fingerprint lacks the compiler or the mesh file: {sorted(comp)}'
    other = os.path.join(td, 'other.npz'); z = np.load(good); phi = z['phi'].copy(); phi[np.where(z['region'] == 0)[0][0]] = 0.5; resave(good, other, phi=phi)
    assert fingerprint(case('comp2', other))['cage_npz'] != comp['cage_npz'], 'a changed mesh file does not change the fingerprint'
    nop = os.path.join(td, 'noparams'); os.makedirs(nop, exist_ok=True); open(os.path.join(nop, 'case.feb'), 'w').write('<febio_spec/>')
    assert sorted(fingerprint(nop)) == sorted(fam), 'a case without a params file must give the five-key fingerprint, not an exception'


def test_fingerprint_rule(meshes):
    good, _, td = meshes
    prop_fingerprint(h24.fingerprint, td, good)


def test_fingerprint_property_catches_a_fingerprint_blind_to_the_mesh(meshes):
    good, _, td = meshes
    old = lambda cd: dict(feb=h24.sha(os.path.join(cd, 'case.feb')), h14=h24.sha(h24.H14), h12=h24.sha(h24.H12), settings=h24.sha(h24.SETTINGS), lib=h24.sha(h24.LIB))
    assert_catches(prop_fingerprint, old, td, good)
