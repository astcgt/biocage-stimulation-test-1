"""Launch records name the linear-solver plugin (PI 2026-12-09), and QA rule R25 checks it.

Standing rule behind these properties (not a fixed error; guard id GUARD-R25):
  Every FEBio launch loads the cuDSS linear-solver plugin through '-cnf febio_cudss/febio_cudss.xml'. Until 2026-12-09 the launch
  records (launch*.json, written by h18 and h47) held the hash of the FEBio program and of libfebiomech.so, but not of the plugin, so a
  swapped plugin could not be seen. h24_preflight.solver_plugin() now fingerprints the config and every plugin it imports;
  h37 R25 (plugin_record_problems) checks the live plugin and every record written from CUDSS['since'] on.

How the production code is reached: h24_preflight and h37_qa_check have __main__ guards and are imported. All files are written under
pytest's temporary directory.
"""
import hashlib, json, os, time
import pytest
from hypothesis import given, settings, strategies as st
from _harness import P, load_module, assert_catches
import test_a4_launch_guards as LG

h24 = load_module(os.path.join(P, 'scripts', '5_compute', 'h24_preflight.py'))
h37 = load_module(os.path.join(P, 'scripts', '8_audit', 'h37_qa_check.py'))
HEX = st.text('0123456789abcdef', min_size=64, max_size=64)


def write_cnf(d, plugins, solver='cudss', broken=False):
    f = os.path.join(d, 'cnf.xml')
    body = ''.join(f'<import>{p}</import>' for p in plugins) + (f'<default_linear_solver type="{solver}"></default_linear_solver>' if solver else '')
    open(f, 'w').write('<febio_config version="3.0">' + body + ('' if broken else '</febio_config>'))
    return f


# ---------------------------------------------------------------- the fingerprint written into launch records
def prop_fingerprint_is_the_file_hash(fp_fn, d, payloads):
    files = []
    for i, b in enumerate(payloads):
        f = os.path.join(d, f'plugin{i}.so'); open(f, 'wb').write(b); files.append(f)
    missing = os.path.join(d, 'gone.so')
    r = fp_fn(write_cnf(d, files + [missing]))
    assert r['default_linear_solver'] == 'cudss'
    assert [x['path'] for x in r['plugins']] == files + [missing]
    assert [x['sha256'] for x in r['plugins'][:-1]] == [hashlib.sha256(b).hexdigest() for b in payloads], 'plugin hash is not the file hash'
    assert r['plugins'][-1]['sha256'] is None, 'a missing plugin file must have no hash'
    bad = fp_fn(write_cnf(d, files, broken=True))
    assert 'error' in bad and bad['plugins'] == [], 'an unreadable config must be reported, not raised or half-read'


def _fp_name_only(cnf):            # buggy twin: records the plugin path but hashes the config, not the plugin
    r = h24.solver_plugin(cnf)
    for x in r['plugins']: x['sha256'] = r['cnf_sha256'] if x['sha256'] else None
    return r


@pytest.mark.fe('GUARD-R25')
@settings(max_examples=25, deadline=None)
@given(payloads=st.lists(st.binary(min_size=1, max_size=64), min_size=1, max_size=3))
def test_launch_record_fingerprints_each_plugin_file(tmp_path_factory, payloads):
    d = str(tmp_path_factory.mktemp('cnf'))
    prop_fingerprint_is_the_file_hash(h24.solver_plugin, d, payloads)


@pytest.mark.fe('GUARD-R25')
def test_fingerprint_property_catches_a_hash_of_the_wrong_file(tmp_path):
    assert_catches(prop_fingerprint_is_the_file_hash, _fp_name_only, str(tmp_path), [b'abc'])


# ---------------------------------------------------------------- R25: which records are accepted
def prop_r25_accepts_only_the_validated_plugin(problems_fn, good, other):
    v = dict(plugin_sha256=good, default_linear_solver='cudss', since=1000.0)
    rec = lambda shas, solver='cudss': dict(solver_plugin=dict(plugins=[dict(path='/x/p.so', sha256=s) for s in shas], default_linear_solver=solver))
    assert problems_fn(rec([good]), 2000.0, v) == [], 'the validated plugin was rejected'
    assert problems_fn({}, 500.0, v) == [], 'a record written before the field existed was rejected'
    assert problems_fn({}, 2000.0, v), 'a new record without the plugin field was accepted'
    assert problems_fn(rec([other]), 2000.0, v), 'a different plugin was accepted'
    assert problems_fn(rec([None]), 2000.0, v), 'a missing plugin file was accepted'
    assert problems_fn(rec([good, other]), 2000.0, v), 'a second, unvalidated plugin was accepted'
    assert problems_fn(rec([]), 2000.0, v), 'a config that imports no plugin was accepted'
    assert problems_fn(rec([good], 'pardiso'), 2000.0, v), 'a different default solver was accepted'
    assert problems_fn(dict(solver_plugin=dict(error='ParseError', plugins=[])), 2000.0, v), 'an unreadable config was accepted'


def _problems_any_hash(rec, mtime, validated=None):     # buggy twin: checks that a hash exists, not that it is the validated one
    sp = rec.get('solver_plugin')
    if sp is None: return ['no field'] if mtime >= (validated or h37.CUDSS)['since'] else []
    return [] if sp.get('plugins') and all(x.get('sha256') for x in sp['plugins']) and not sp.get('error') else ['bad']


@pytest.mark.fe('GUARD-R25')
@settings(max_examples=50, deadline=None)
@given(good=HEX, other=HEX)
def test_r25_accepts_only_the_validated_plugin(good, other):
    if good == other: return
    prop_r25_accepts_only_the_validated_plugin(h37.plugin_record_problems, good, other)


@pytest.mark.fe('GUARD-R25')
def test_r25_property_catches_a_check_that_accepts_any_hash():
    assert_catches(prop_r25_accepts_only_the_validated_plugin, _problems_any_hash, 'a' * 64, 'b' * 64)


@pytest.mark.data
@pytest.mark.fe('GUARD-R25')
def test_the_plugin_on_disk_is_the_validated_build():
    r = h24.solver_plugin(os.path.join(P, 'febio_cudss', 'febio_cudss.xml'))
    assert h37.plugin_record_problems(dict(solver_plugin=r), time.time()) == [], r


# ---------------------------------------------------------------- the h47 launcher writes the plugin fingerprint into its launch record
def prop_h47_record_names_the_plugin(src_code, root, plug_a, plug_b):
    p, build, run = LG.h47_functions(src_code, root); src = LG.source_run(p, dict(E_soft=5.0, physio_rot_rad={'extension': 0.161}))
    plug = os.path.join(p, 'febio_cudss', 'libfebio_cudss.so'); os.makedirs(os.path.dirname(plug))
    cnf = write_cnf(os.path.dirname(plug), [plug]); run.__globals__['CNF'] = cnf
    cd = os.path.join(p, 'human_study/al_v2/pilot_holdH/p062_sm'); build(cd, src, [])
    open(os.path.join(cd, 'w_extension', 'case.log'), 'w').write(' N O R M A L   T E R M I N A T I O N\n')
    rec = []
    for content in (plug_a, plug_b):
        open(plug, 'wb').write(content); run(cd, 3, 2, 'extension')
        r = json.load(open(os.path.join(cd, 'launch.json'))).get('solver_plugin') or {}
        assert [x.get('sha256') for x in r.get('plugins', [])] == [hashlib.sha256(content).hexdigest()], 'the launch record does not carry the hash of the plugin that was loaded'
        rec.append(r)
    assert (rec[0] == rec[1]) == (plug_a == plug_b)


H47_NO_PLUGIN = lambda: LG.mutant(LG.H47_SRC, "\n                   solver_plugin=h24_preflight.solver_plugin(CNF)),", "),")


@pytest.mark.fe('GUARD-R25')
@settings(max_examples=4, deadline=None)
@given(plug_a=st.binary(min_size=1, max_size=16), plug_b=st.binary(min_size=1, max_size=16))
def test_h47_launch_record_names_the_loaded_plugin(tmp_path_factory, plug_a, plug_b):
    with LG.Box(tmp_path_factory.mktemp('h47')) as root: prop_h47_record_names_the_plugin(LG.H47_SRC, root, plug_a, plug_b)


@pytest.mark.fe('GUARD-R25')
def test_h47_plugin_property_catches_a_record_without_the_plugin(tmp_path):
    with LG.Box(tmp_path) as root: assert_catches(prop_h47_record_names_the_plugin, H47_NO_PLUGIN(), root, b'a', b'b')
