"""Launch gate: a case may run only when it was built by the current code with the current settings (scripts/5_compute/
h24_preflight.py: check, valid, mesh_current; the scheduler asks h24_preflight.valid in h19_scheduler.py: first_fit).

Fixed errors behind these properties:
  FE-122  no gate existed: a case could start or resume although its model did not match the current build code and settings;
  FE-136  seven cases built before a settings change still had checkpoints; resuming them would have continued the old model;
  FE-127  the cage mesh was accepted when its file was newer than the mesh script (modification time instead of content);
  FE-143  a case.feb truncated by a killed build made the preflight raise instead of reporting a failed case.
The production check runs here on a temporary project tree. The two build scripts and the quality gate that the check calls are
small stand-in scripts inside that tree (a deterministic 'build' from the parameters), so no model is built and no solver runs;
the comparison logic, the fingerprint and the scheduler's question `valid()` are the production code.
"""
import inspect, json, os, sys, tempfile, time, types
import numpy as np
import pytest
from hypothesis import given, settings, strategies as st
from _harness import P, extract, extract_source, assert_catches

H24 = os.path.join(P, 'scripts', '5_compute', 'h24_preflight.py'); H24_SRC = open(H24, encoding='utf-8').read()
H19 = os.path.join(P, 'scripts', '5_compute', 'h19_scheduler.py')
NAMES = ['_SHA', 'sha', '_sha', 'fingerprint', 'log', 'mesh_current', 'check', 'valid',
         '_GRAMMAR', 'grammar_mesh', 'grammar_mesh_current', 'MESH_KEYS']      # 2026-12-23: compiled-mesh branch (its own tests: test_x10_compiled_mesh_gate.py)
MESH_INFO = dict(design='A', d_mm=0.5, gradient='linear', fabrication='fdm', H_mm=0.2)
MESH_KEY = 'fsu frame A 0.500 linear fdm 0.2 0.2'              # the arguments the check passes to the mesh script for MESH_INFO


# ---- stand-in build scripts (written into the temporary tree) -------------------------------------------------------------------
def feb_text(prm):
    """A small valid model file whose bytes depend on every parameter: three cage pins, one cage block, one bone block."""
    import json
    return ('<?xml version="1.0"?>\n<febio_spec version="4.0">\n<!-- built from ' + json.dumps(prm, sort_keys=True) + ' -->\n'
            '<Material><material id="1" name="cage_hard" type="neo-Hookean"/></Material>\n<Geometry>\n'
            '<Elements type="hex8" name="cage_hard"><elem id="1">1,2,3,4,5,6,7,8</elem></Elements>\n'
            '<Elements type="hex8" name="C3_bone"><elem id="2">9,10,11,12,13,14,15,16</elem></Elements>\n'
            + ''.join(f'<NodeSet name="pin{k}"><node id="{k}"/></NodeSet>\n' for k in (1, 2, 3)) + '</Geometry>\n</febio_spec>\n')


def mesh_arrays(key):
    """Mesh arrays that depend only on the generator arguments (one NaN in the float array, as in the real mesh file)."""
    import zlib, numpy as np
    r = np.random.default_rng(zlib.crc32(key.encode())); Q = r.random((12, 3)); Q[0, 0] = float('nan')
    return dict(Q=Q, hexes=r.integers(0, 12, (3, 8)), region=r.integers(0, 3, 3), phi=r.random(3), hard=r.random(3) > 0.5,
                top=r.integers(0, 12, 4), bot=r.integers(0, 12, 4))


STUB_H14 = 'import json, os, sys\n' + inspect.getsource(feb_text) + ("os.makedirs(sys.argv[2], exist_ok=True)\n"
            "open(os.path.join(sys.argv[2], 'case.feb'), 'w').write(feb_text(json.load(open(sys.argv[1]))))\n")
STUB_H12 = 'import json, sys\nimport numpy as np\n' + inspect.getsource(mesh_arrays) + ("a = sys.argv[1:]\n"
            "np.savez(a[6], info=json.dumps({}), **mesh_arrays(' '.join(a[:6] + a[7:])))\n")
STUB_H37 = "import sys\nif __name__ != '__main__': raise ImportError('stand-in quality gate: nothing to import')\nsys.exit(0)\n"

OK_CASES = ('none', 'ckpt_same', 'ckpt_unknown')         # the only generated cases that may launch
BAD_CASES = ('param_old', 'stale_feb', 'cut_feb', 'mesh_old', 'mesh_missing', 'ckpt_other', 'ckpt_other_gpu', 'no_params')
LATER = (None, None, 'settings', 'feb', 'h14', 'h12', 'lib')                  # a gate file that changes AFTER a passing check


def current(scn):
    """Current settings of the case's class: 'common' plus every class whose path prefix matches."""
    want = dict(scn['common'])
    for prefix, v in scn['classes'].items():
        if scn['cls'].startswith(prefix): want.update(v)
    return want


class Pre:
    """The production preflight functions bound to a temporary project tree with one case described by `scn`."""
    def __init__(self, root, scn, src=H24_SRC):
        self.scn = scn; p = self.p = os.path.realpath(tempfile.mkdtemp(dir=root)); j = lambda *a: os.path.join(p, *a)
        for d in ('human_study/queue', 'scripts/3_cage_case', 'scripts/8_audit', 'meshes', 'lib', scn['cls']): os.makedirs(j(d), exist_ok=True)
        self.files = dict(settings=j('human_study/current_settings.json'), h14=j('scripts/3_cage_case/h14_build_case.py'),
                          h12=j('scripts/3_cage_case/h12_cage_mesh.py'), lib=j('lib/libfebiomech.so'))
        json.dump(dict(common=scn['common'], classes=scn['classes']), open(self.files['settings'], 'w'))
        open(self.files['h14'], 'w').write(STUB_H14); open(self.files['h12'], 'w').write(STUB_H12); open(self.files['lib'], 'w').write('library build 1')
        open(j('scripts/8_audit/h37_qa_check.py'), 'w').write(STUB_H37)
        cd = self.cd = j(scn['cls'], 'p001_iso'); os.makedirs(cd); m = scn['case']; self.files['feb'] = os.path.join(cd, 'case.feb')
        prm = dict(current(scn), cage_npz='meshes/cage.npz', fsu='fsu', frame='frame')
        if m == 'param_old': prm[scn['key']] = 'value before the settings change'
        if m != 'no_params': json.dump(prm, open(cd + '_params.json', 'w'))
        if m != 'mesh_missing': open(j('meshes/cage.npz'), 'w').write('mesh')
        text = feb_text(prm)
        open(self.files['feb'], 'w').write(text + '<!-- edited after the build -->\n' if m == 'stale_feb' else text[:len(text) // 2] if m == 'cut_feb' else text)
        import hashlib; built = hashlib.sha256(text.encode()).hexdigest()
        if m.startswith('ckpt'):
            d = cd + '_gpu2' if m == 'ckpt_other_gpu' else cd; os.makedirs(d, exist_ok=True); open(os.path.join(d, 'case.dmp'), 'w').write('checkpoint')
            if m != 'ckpt_unknown': open(os.path.join(d, 'launched_feb.sha256'), 'w').write(built if m == 'ckpt_same' else 'f' * 64)
        inj = dict(P=p, SETTINGS=self.files['settings'], H14=self.files['h14'], H12=self.files['h12'], FEBIO=j('no_solver_here'), LIB=self.files['lib'],
                   Q=j('human_study/queue'), FAILED=j('human_study/queue/failed'), LOG=j('human_study/preflight.log'), CUBE_CACHE=j('human_study/cube.json'), GEOM_COMPILE=j('no_compiler_here'),
                   cube_ok=lambda: (True, 'stand-in'))
        self.ns = ns = extract_source(src, NAMES, inject=inj, filename=H24)._ns; ns.update(inj)
        self.real_mesh_current = ns['mesh_current']; ns['mesh_current'] = lambda npz, prm: m != 'mesh_old'
        assert ns['P'] == p and all(ns[k].startswith(p) for k in ('SETTINGS', 'H14', 'H12', 'LIB', 'LOG'))

    def check(self):
        """Production check(); the import path entry it adds for the quality gate is removed again."""
        try: return self.ns['check'](self.cd)
        finally: sys.path[:] = [x for x in sys.path if not x.startswith(self.p)]

    def may_launch(self):
        """The scheduler's question: production first_fit with production valid() on a queue that holds only this case."""
        job = os.path.join(self.p, 'human_study/queue/al_v2_p001_iso.job'); json.dump(dict(case_dir=self.cd, cores=4), open(job, 'w'))
        inj = dict(P=self.p, h24_preflight=types.SimpleNamespace(valid=self.ns['valid']))
        ns = extract(H19, ['first_fit', 'RESERVE_H'], inject=inj)._ns; ns.update(inj)
        return ns['first_fit']([job], lambda sp: True) == job


def gate(root, scn, src=H24_SRC):
    """check -> (optional later change of a gate file) -> may the scheduler launch?  -> (launch, check result or None, exception or None)"""
    pre = Pre(root, scn, src); res = err = None
    try: res = pre.check()
    except Exception as ex: err = ex
    if scn.get('later'):
        f = pre.files[scn['later']]
        if scn['later'] == 'settings': json.dump(dict(common=dict(scn['common'], mu=0.123), classes=scn['classes']), open(f, 'w'))
        else: open(f, 'a').write('\n<!-- changed -->' if scn['later'] == 'feb' else '\n# changed')
    return pre.may_launch(), res, err


# ---- the properties, written once -------------------------------------------------------------------------------------------------
def prop_only_current_cases_launch(gate_impl, root, scn):
    """A case launches if and only if its parameters equal the current settings of its class, a rebuild is byte-identical, its mesh
    is current, no checkpoint comes from another build, and no gate file changed after the check."""
    launch, res, err = gate_impl(root, scn); want = scn['case'] in OK_CASES and not scn.get('later')
    assert launch == want, f'case {scn["case"]}, later change {scn.get("later")}: launch {launch}; check said {res and (res["ok"], res["errors"])} {err!r}'
    if scn['case'] == 'param_old' and res is not None:
        assert not res['ok'] and any(scn['key'] in e for e in res['errors']), f'the old setting {scn["key"]} is not reported: {res["errors"]}'
    if res is not None and scn['case'] in OK_CASES: assert res['ok'], f'a current case fails the check: {res["errors"]}'


def prop_broken_case_file_is_reported(gate_impl, root, scn):
    launch, res, err = gate_impl(root, scn)
    assert not launch, 'a case with a truncated case.feb may launch'
    assert err is None and res is not None and res['ok'] is False, f'the check raised {err!r} instead of reporting the case as failed'


def prop_mesh_check_by_content(current_impl, root, change, npz_newer):
    """The stored mesh passes if and only if its arrays equal the arrays the current mesh script generates, whatever the file dates."""
    pre = Pre(root, dict(SCN0, case='none')); npz = os.path.join(pre.p, 'meshes/cage.npz'); a = mesh_arrays(MESH_KEY)
    if change == 'float': a['phi'] = a['phi'] + np.array([0.0, 1e-9, 0.0])
    elif change == 'index': a['hexes'] = a['hexes'].copy(); a['hexes'][1, 3] += 1
    elif change == 'shape': a['top'] = a['top'][:-1]
    np.savez(npz, info=json.dumps(MESH_INFO), **a)
    t = os.path.getmtime(pre.files['h12']) + (100 if npz_newer else -100); os.utime(npz, (t, t))
    got = current_impl(pre, npz, dict(fsu='fsu', frame='frame'))
    assert got == (change == 'same'), f'mesh with change {change!r}, file {"newer" if npz_newer else "older"} than the mesh script: judged current = {got}'


# ---- buggy twins: the original mistakes --------------------------------------------------------------------------------------------
def reverted(old, new):
    assert H24_SRC.count(old) == 1, f'the production text this twin reverts has changed: {old!r}'
    return H24_SRC.replace(old, new)


def twin_no_gate(root, scn): return True, None, None                                                    # before 2026-10-22 04:50
def twin_settings_not_compared(root, scn): return gate(root, scn, reverted("if got != v: err.append(f'setting {k} = {got!r}, current setting {v!r}')", 'pass'))
def twin_any_checkpoint_resumes(root, scn): return gate(root, scn, reverted('elif open(lf).read().strip() != feb_sha:', 'elif False:'))
def twin_check_never_expires(root, scn): return gate(root, scn, reverted("return r['ok'] and r['fp'] == fingerprint(cd)", "return r['ok']"))
def twin_parse_error_raised(root, scn): return gate(root, scn, reverted('except (ET.ParseError, OSError) as _ex: bad = str(_ex)[:200]', 'except ZeroDivisionError as _ex: bad = str(_ex)[:200]'))
def twin_mesh_by_file_date(pre, npz, prm): return os.path.getmtime(npz) > os.path.getmtime(pre.files['h12'])    # before 2026-10-22 17:10
def production_mesh_check(pre, npz, prm): return pre.real_mesh_current(npz, prm)


# ---- strategies ---------------------------------------------------------------------------------------------------------------------
SCN0 = dict(cls='human_study/al_v2/cases', common=dict(mu=0.2, penalty=10, insert_dt=0.05), classes={'human_study/al_v2/cases': dict(insert_dt=0.02)}, key='insert_dt')
scenario = st.fixed_dictionaries(dict(
    cls=st.sampled_from(['human_study/al_v2/cases', 'human_study/al_v2/physio_rot_split2', 'human_study/mesh_conv']),
    common=st.fixed_dictionaries(dict(mu=st.sampled_from([0.2, 0.3]), penalty=st.sampled_from([5, 10]), insert_dt=st.sampled_from([0.05, 0.02]),
                                      annulus_remnant=st.booleans(), contact=st.sampled_from(['tied', 'sliding']))),
    classes=st.fixed_dictionaries({'human_study/al_v2/cases': st.sampled_from([{}, dict(insert_dt=0.01), dict(penalty=20, physio=None)]),
                                   'human_study/al_v2/physio_rot': st.sampled_from([{}, dict(physio='rot', mu=0.0)])}),
    key=st.sampled_from(['mu', 'penalty', 'insert_dt', 'contact']), case=st.sampled_from(OK_CASES + BAD_CASES), later=st.sampled_from(LATER)))


# ---- production code must satisfy the properties -----------------------------------------------------------------------------------
@pytest.mark.fe('FE-122')
@pytest.mark.fe('FE-136')
@pytest.mark.fe('FE-143')
@settings(max_examples=45)
@given(scn=scenario)
def test_only_cases_of_the_current_code_and_settings_launch(tmp_path, scn):
    """Settings per class (common + path prefix), a parameter left from before a settings change, a case file edited or truncated
    after the build, an old or missing mesh, checkpoints of the same / another / an unknown build in the case dir or its GPU copy,
    and a settings, build-script, library or case-file change after a passing check."""
    prop_only_current_cases_launch(gate, tmp_path, scn)


@pytest.mark.fe('FE-143')
def test_truncated_case_file_is_reported_as_failed(tmp_path):
    prop_broken_case_file_is_reported(gate, tmp_path, dict(SCN0, case='cut_feb'))


@pytest.mark.fe('FE-127')
@settings(max_examples=6)
@given(change=st.sampled_from(['same', 'same', 'float', 'index', 'shape']), npz_newer=st.booleans())
def test_mesh_is_judged_by_content_not_by_file_date(tmp_path, change, npz_newer):
    prop_mesh_check_by_content(production_mesh_check, tmp_path, change, npz_newer)


# ---- the properties must catch the original bugs -----------------------------------------------------------------------------------
@pytest.mark.fe('FE-122')
@pytest.mark.fe('FE-127')
@pytest.mark.fe('FE-136')
@pytest.mark.fe('FE-143')
def test_properties_catch_the_original_bugs(tmp_path):
    assert_catches(prop_only_current_cases_launch, twin_no_gate, tmp_path, dict(SCN0, case='stale_feb'))
    assert_catches(prop_only_current_cases_launch, twin_no_gate, tmp_path, dict(SCN0, case='cut_feb'))               # points 64 / 65, 2026-10-25
    assert_catches(prop_broken_case_file_is_reported, twin_parse_error_raised, tmp_path, dict(SCN0, case='cut_feb'))  # before 2026-12-08
    assert_catches(prop_only_current_cases_launch, twin_settings_not_compared, tmp_path, dict(SCN0, case='param_old'))    # built before insert_dt
    assert_catches(prop_only_current_cases_launch, twin_any_checkpoint_resumes, tmp_path, dict(SCN0, case='ckpt_other'))
    assert_catches(prop_only_current_cases_launch, twin_check_never_expires, tmp_path, dict(SCN0, case='none', later='settings'))
    assert_catches(prop_mesh_check_by_content, twin_mesh_by_file_date, tmp_path, 'float', True)          # changed mesh, file newer than the script
    assert_catches(prop_mesh_check_by_content, twin_mesh_by_file_date, tmp_path, 'same', False)          # same mesh, file older than the script
