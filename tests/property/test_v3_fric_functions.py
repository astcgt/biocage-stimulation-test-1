"""Friction-verdict program biocage-evo/ops/fric_compare.py: the parts that can be executed without running the script.

fric_compare.py executes at import (it scans the run tree, starts read-outs and writes verdicts.json), so it is never imported or
run here. `extract()` takes its functions, its constants and single top-level expressions out of the source text; a static check
of the source covers what only the script body does. The verdict rules that live in the script body are checked on the result
files in test_v3_fric_verdict_data.py.

Fixed errors behind these properties (DECISIONS 2026-11-09 .. 2026-11-22):
  FE-332  a log scan read a kept failed-attempt log (case_dyn_fail.log) and not case.log;
  FE-358  a missing window log was read as 'no pattern' (placeholder rows had no case_dir, the scan looked at path 'None');
  FE-359  one fallback margin for every source: the margin measured on production-inserted checkpoints (0.0431 mm) was applied
          to process-G fallbacks, whose measured law shift is larger (0.0581 mm);
  FE-345  the summary counted the same window once per set (89 'windows' = 14 + 36 + 39 rows);
  FE-355  NameError: `re` was imported below its first use, inside a branch that had never run;
  FE-497  an edit put the statement `RANK = {...}` behind a '#': the pipeline stopped with a NameError;
  FE-489 / FE-467  the friction coefficient was not known per window set (mu 0.3 official, mu 0.35 superseded).
"""
import ast, builtins, glob, io, os, tempfile, tokenize
import pytest
from hypothesis import given, settings, strategies as st
from _harness import E, extract, extract_source, git_source, assert_catches

FC = os.path.join(E, 'ops', 'fric_compare.py')
OPS = ('fric_compare.py', 'e07_batch.py', 'collect_split.py', 'mu_req_field.py', 'replicate_agreement.py', 'law_shift.py',
       'push2_summary.py', 'obs01_batch.py', 'num16_multi.py')
with open(FC, encoding='utf-8') as _f: FC_SRC = _f.read()
C = extract(FC, ['SETS', 'MU03_SETS', 'NEWTON_SETS', 'MU', 'BOUNDARY', 'STICK_SETS', 'FALLBACK_SRC', 'FALLBACK_ONLY', 'LOCK_T', 'LOCK_NJ',
                 'REPL_NOISE', 'GREY_LO', 'GREY_HI', 'RANK', 'LIM_ANY', 'LIM_POST', 'REQ'], allow_calls=('MU', 'RANK', 'BOUNDARY', 'REPL_NOISE'))
LOGS = extract(FC, ['log_tail', 'folded_early', 'LOCK_T', 'LOCK_NJ'], inject={'R': '/nonexistent-root/'})


# ---- window log reader (log_tail) ------------------------------------------------------------------------------------------------
def log_text(err, times, nj):
    """A FEBio-style log: `times` converged states, `nj` negative-Jacobian warnings, error or normal termination."""
    body = ''.join(f' Nonlinear solution status: time= {t}\n' for t in times) + ' *** Negative jacobian was detected at element\n' * nj
    return body + ('\n E R R O R   T E R M I N A T I O N\n' if err else '\n N O R M A L   T E R M I N A T I O N\n')


def write_window(root, set_, case_dir, wn, main, others):
    wd = os.path.join(root, set_, case_dir, 'w_' + wn); os.makedirs(wd, exist_ok=True)
    if main is not None: open(os.path.join(wd, 'case.log'), 'w').write(log_text(*main))
    for name, spec in others.items(): open(os.path.join(wd, name), 'w').write(log_text(*spec))


def prop_log_read_from_case_log_only(impl, root, set_, case_dir, wn, main, others):
    """impl(root, set, case_dir, window) -> (ended with an error, last converged time, negative-Jacobian warnings)."""
    write_window(root, set_, case_dir, wn, main, others)
    got = impl(root, set_, case_dir, wn)
    if main is None:
        assert got[0] is None and got[1] is None, f'no case.log, but a status was reported from another log: {got}'
    else:
        err, times, nj = main
        assert got == (err, (times[-1] if times else None), nj), f'status {got} is not the status of case.log {(err, times[-1:], nj)}'


def prop_missing_log_is_reported(impl, root, set_, case_dir, wn):
    """A window without a log (or a row without case_dir) must come back as 'no log' (None), never as 'log read, no pattern' (False)."""
    got = impl(root, set_, case_dir, wn)
    assert got[0] is None and got[1] is None, f'a missing log was read as a log without the pattern: {got}'


def prod_log_tail(root, set_, case_dir, wn):
    LOGS._ns['R'] = root + '/'
    return LOGS.log_tail(set_, case_dir, wn)


def twin_every_log(root, set_, case_dir, wn):
    """FE-332: the scan matched every *.log of the window directory."""
    fs = sorted(glob.glob(os.path.join(root, set_, str(case_dir), 'w_' + wn, '*.log')))
    if not fs: return None, None, 0
    txt = ''.join(open(f).read() for f in fs); tt = [float(x.split('time=')[1]) for x in txt.splitlines() if 'Nonlinear solution status' in x]
    return 'E R R O R' in txt[-4000:], (tt[-1] if tt else None), txt.count('Negative jacobian')


def twin_missing_reads_as_clean(root, set_, case_dir, wn):
    """FE-358: a path that does not exist (case_dir None -> '.../None/w_x/case.log') gave the same answer as a clean log."""
    got = prod_log_tail(root, set_, case_dir, wn)
    return (False, None, 0) if got[0] is None else got


log_spec = st.tuples(st.booleans(), st.lists(st.floats(3.5, 4.5).map(lambda x: round(x, 4)), max_size=6), st.integers(0, 300))
KEPT = ('case_dyn_fail.log', 'case_hang1.log', 'case_stopped1.log', 'case_qn.log')
SETNAME = st.sampled_from(C.SETS); WNAME = st.sampled_from(C.REQ); CDIR = st.sampled_from(['p036', 'p050_gpu2', 'p132_gpu2'])


@pytest.mark.fe('FE-332')
@settings(max_examples=60)
@given(set_=SETNAME, cd=CDIR, wn=WNAME, main=st.one_of(st.none(), log_spec), others=st.dictionaries(st.sampled_from(KEPT), log_spec, max_size=3))
def test_window_status_is_read_from_case_log_only(set_, cd, wn, main, others):
    with tempfile.TemporaryDirectory() as root:
        prop_log_read_from_case_log_only(prod_log_tail, root, set_, cd, wn, main, others)


@pytest.mark.fe('FE-358')
@settings(max_examples=40)
@given(set_=SETNAME, cd=st.one_of(st.none(), CDIR), wn=WNAME, others=st.dictionaries(st.sampled_from(KEPT), log_spec, max_size=2))
def test_missing_window_log_is_reported_not_read_as_clean(set_, cd, wn, others):
    with tempfile.TemporaryDirectory() as root:
        if cd is not None: write_window(root, set_, cd, wn, None, others)
        prop_missing_log_is_reported(prod_log_tail, root, set_, cd, wn)
        LOGS._ns['R'] = root + '/'
        assert LOGS.folded_early(dict(set=set_, case_dir=cd, window=wn)) is False


@pytest.mark.fe('FE-358')
@settings(max_examples=40)
@given(set_=SETNAME, cd=CDIR, wn=WNAME, t_last=st.floats(3.5, 3.6).map(lambda x: round(x, 4)), nj=st.integers(0, 400), err=st.booleans())
def test_first_increment_pattern_is_found_in_the_rows_own_log(set_, cd, wn, t_last, nj, err):
    """The scan of a placeholder row (a window that died before any valid state) reads THAT window's log through the row's case_dir."""
    with tempfile.TemporaryDirectory() as root:
        write_window(root, set_, cd, wn, (err, [t_last], nj), {})
        LOGS._ns['R'] = root + '/'
        want = err and t_last < LOGS.LOCK_T and nj > LOGS.LOCK_NJ
        assert LOGS.folded_early(dict(set=set_, case_dir=cd, window=wn, note='missing')) is want
        assert LOGS.folded_early(dict(set=set_, case_dir=None, window=wn, note='missing')) is False     # the pre-fix placeholder: nothing to read


# ---- fallback margin per source (FALLBACK_MARGIN / MARGIN_BASIS) -------------------------------------------------------------------
def prod_margin(m35, rs):
    m = extract_source(FC_SRC, ['FALLBACK_MARGIN', 'MARGIN_BASIS'], inject={'_m35': m35, '_rs': rs}, allow_calls=('FALLBACK_MARGIN', 'MARGIN_BASIS'))
    return m.FALLBACK_MARGIN, m.MARGIN_BASIS


def twin_one_global_margin(m35, rs):
    """FE-359: the production-checkpoint margin for every fallback source."""
    return {s: m35 for s in set(C.FALLBACK_SRC.values())}, {s: 'abs_p90 of fric3_to_fric5_shift.json' for s in set(C.FALLBACK_SRC.values())}


def prop_margin_covers_its_source(impl, m35, rs):
    margin, basis = impl(m35, rs)
    for src in set(C.FALLBACK_SRC.values()):
        assert src in margin and src in basis and basis[src], f'fallback source {src} has no margin or no stated basis'
    assert margin['physio_fric3'] == m35
    g = margin['physio_relG_pl']
    assert g >= margin['physio_fric3'], 'the process-G margin is smaller than the margin it was derived from'
    assert g >= round(rs.get('abs_max') or 0.0, 4) - 1e-12, f"process-G margin {g} is smaller than the largest law shift measured on process-G checkpoints {rs.get('abs_max')}"


@pytest.mark.fe('FE-359')
@settings(max_examples=60)
@given(m35=st.floats(0.005, 0.2).map(lambda x: round(x, 4)), amax=st.one_of(st.none(), st.floats(0.0, 0.4)), n=st.integers(0, 80), empty=st.booleans())
def test_fallback_margin_is_at_least_the_shift_measured_on_its_source(m35, amax, n, empty):
    prop_margin_covers_its_source(prod_margin, m35, {} if empty else dict(abs_max=amax, n=n))


# ---- summary counts run over the per-window winners (ok / rom) -------------------------------------------------------------------
def gen_rows(draw):
    rows = []
    for p in draw(st.lists(st.sampled_from(['p036', 'p050', 'p062', 'p114']), min_size=1, max_size=3, unique=True)):
        for wn in C.REQ:
            for s in draw(st.lists(st.sampled_from(('physio_fric2', 'physio_fric3', 'physio_fric5', 'physio_fric5r')), min_size=1, max_size=4, unique=True)):
                rows.append(dict(set=s, design=p, window=wn, case_dir=p, fric_reached=draw(st.booleans()), rom_reached=draw(st.booleans()),
                                 window_check=dict(monotonic=draw(st.booleans())), fric_translation_mm=draw(st.floats(0, 1.5)), u_h_at_rom=draw(st.floats(0, 1.5))))
    return rows


def winners(rows):
    """One row per (design, window): the highest-ranked set (the precedence detail is not the subject of this property)."""
    best = {}
    for r in rows:
        k = (r['design'], r['window'])
        if k not in best or C.RANK[r['set']] > C.RANK[best[k]['set']]: best[k] = r
    return best


def prod_counts(rows, best):
    m = extract_source(FC_SRC, ['ok', 'rom'], inject={'rows': rows, 'best': best}, allow_calls=('ok', 'rom'))
    return m.ok, m.rom


def prop_counts_run_over_winners(impl, rows):
    best = winners(rows); ok, rom = impl(rows, best); n = len({(r['design'], r['window']) for r in rows})
    for name, got in (('reached 1.5 N m', ok), ('reached the intact ROM', rom)):
        assert len(got) <= n, f"{len(got)} windows '{name}' counted, but there are only {n} distinct (design, window) pairs"
        assert all(any(r is b for b in best.values()) for r in got), f"a row that is not the winner of its window is counted in '{name}'"


@pytest.mark.fe('FE-345')
@settings(max_examples=40)
@given(data=st.data())
def test_summary_counts_never_exceed_the_number_of_windows(data):
    prop_counts_run_over_winners(prod_counts, gen_rows(data.draw))


# ---- static rules of the pipeline scripts (the script bodies are never executed) -------------------------------------------------
_KNOWN = set(dir(builtins)) | {'__file__', '__name__', '__doc__'}


def _bound(node):
    """Names bound anywhere inside a statement (assignment targets, imports, definitions, arguments, loop and handler names)."""
    out = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)): out.add(n.id)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)): out.add(n.name)
        elif isinstance(n, ast.alias): out.add((n.asname or n.name).split('.')[0])
        elif isinstance(n, ast.arg): out.add(n.arg)
        elif isinstance(n, ast.ExceptHandler) and n.name: out.add(n.name)
    return out


def _loads(nodes):
    out = set()
    for node in nodes:
        out |= {n.id for n in ast.walk(node) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
    return out


def names_used_before_bound(src):
    """[(line, name)]: a module-level statement uses a global name that no earlier (or the same) statement binds.

    The body of a top-level `def` / `NAME = lambda` runs later: its global names are needed at the first statement that mentions
    the function (followed through functions that call each other). Everything else in a statement runs when the statement runs."""
    tree = ast.parse(src); later = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)): later[node.name] = _loads(node.body) - _bound(node)
        elif isinstance(node, ast.Assign) and isinstance(node.value, ast.Lambda):
            for t in node.targets:
                if isinstance(t, ast.Name): later[t.id] = _loads([node.value.body]) - _bound(node.value)

    def needs(names, seen):
        out = set(names)
        for n in names:
            if n in later and n not in seen: seen.add(n); out |= needs(later[n], seen)
        return out
    have, bad = set(_KNOWN), []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)): used = _loads(node.decorator_list + node.args.defaults + [d for d in node.args.kw_defaults if d])
        elif isinstance(node, ast.Assign) and isinstance(node.value, ast.Lambda): used = _loads(node.value.args.defaults)
        else: used = _loads([node])
        here = _bound(node)
        bad += [(node.lineno, n) for n in sorted(needs(used, set()) - have - here)]
        have |= here
    return bad


def statements_hidden_in_comments(src):
    """[(line, text)]: a comment whose text after a ';' (or the whole comment) is an assignment statement - the trace of an edit
    that placed a statement of a long line behind a '#'."""
    out = []
    for tok in tokenize.generate_tokens(io.StringIO(src).readline):
        if tok.type != tokenize.COMMENT: continue
        text = tok.string[1:]
        for cand in [text] + [text[i + 1:] for i, ch in enumerate(text) if ch == ';']:
            try: body = ast.parse(cand.strip()).body
            except (SyntaxError, ValueError): continue
            if body and isinstance(body[0], (ast.Assign, ast.AugAssign)): out.append((tok.start[0], cand.strip()[:70])); break
    return out


def comment_out(src, name):
    """The source with the top-level statement that assigns `name` placed behind a '#' (the FE-497 edit)."""
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            lines = src.split('\n'); ln = lines[node.lineno - 1]
            col = len(ln.encode('utf-8')[:node.col_offset].decode('utf-8'))
            lines[node.lineno - 1] = ln[:col] + '# ' + ln[col:]; return '\n'.join(lines)
    raise KeyError(name)


def prop_every_module_level_name_is_bound(src):
    bad = names_used_before_bound(src)
    assert not bad, f'module-level names used before they are bound (NameError when that statement runs): {bad[:5]}'


def prop_no_statement_behind_a_comment(src):
    bad = statements_hidden_in_comments(src)
    assert not bad, f'statement text found inside a comment (line, text): {bad[:3]}'


def read_ops(name):
    with open(os.path.join(E, 'ops', name), encoding='utf-8') as f: return f.read()


@pytest.mark.fe('FE-355')
@pytest.mark.fe('FE-497')
@pytest.mark.parametrize('script', OPS)
def test_pipeline_scripts_bind_every_module_level_name_before_use(script):
    prop_every_module_level_name_is_bound(read_ops(script))


_HIDDEN = {}   # script -> reason, for a statement found behind a comment and not yet restored (strict expected failure). 2026-12-07: the one found in fric_compare.py
#               (grey_note of a boundary-grey replicate member, hidden since 2026-11-18) was restored the same day.


@pytest.mark.fe('FE-497')
@pytest.mark.parametrize('script', [pytest.param(s, marks=pytest.mark.xfail(strict=True, reason=_HIDDEN[s])) if s in _HIDDEN else s for s in OPS])
def test_no_statement_is_hidden_behind_a_comment(script):
    prop_no_statement_behind_a_comment(read_ops(script))


# ---- friction coefficient per window set (constants) -------------------------------------------------------------------------------
@pytest.mark.fe('FE-489')
@pytest.mark.fe('FE-467')
def test_every_window_set_has_one_friction_coefficient_and_one_rank():
    assert set(C.MU) == set(C.SETS) == set(C.RANK), 'a window set has no friction coefficient or no rank'
    assert set(C.MU03_SETS) <= set(C.SETS) and all(C.MU[s] == 0.3 for s in C.MU03_SETS)
    assert all(C.MU[s] == 0.35 for s in C.SETS if s not in C.MU03_SETS)
    assert set(C.MU03_SETS) <= set(C.STICK_SETS), 'a mu 0.3 set is not a stick-memory-law set'
    assert min(C.RANK[s] for s in C.MU03_SETS) > max(C.RANK[s] for s in C.SETS if s not in C.MU03_SETS), 'a mu 0.35 set outranks a mu 0.3 set (mu 0.3 is official)'
    assert set(C.FALLBACK_SRC) <= set(C.STICK_SETS) and not set(C.FALLBACK_SRC.values()) & set(C.STICK_SETS), 'a fallback source must be a production-law set'
    assert set(C.FALLBACK_ONLY) <= set(C.FALLBACK_SRC.values())
    assert 0 < C.GREY_LO < C.LIM_POST < C.GREY_HI < C.LIM_ANY and C.BOUNDARY > 0 and C.REPL_NOISE > 0      # the two bands are read from the code, never fixed here


# ---- the properties must catch the original bugs -----------------------------------------------------------------------------------
def test_properties_catch_the_original_bugs():
    with tempfile.TemporaryDirectory() as root:                       # FE-332: p132_gpu2/w_flexion held case.log and a kept failed attempt
        assert_catches(prop_log_read_from_case_log_only, twin_every_log, root, 'physio_fric3', 'p132_gpu2', 'flexion',
                       (False, [3.6, 4.0], 3), {'case_dyn_fail.log': (True, [3.51], 500)})
    with tempfile.TemporaryDirectory() as root:                       # FE-358: placeholder row without case_dir
        assert_catches(prop_missing_log_is_reported, twin_missing_reads_as_clean, root, 'physio_fric5', None, 'flexion')
    assert_catches(prop_margin_covers_its_source, twin_one_global_margin, 0.0431, dict(abs_max=0.0581, n=4))            # FE-359
    # FE-345: the pre-fix source itself (commit 4d8d300: counts over all rows)
    old = git_source(E, '4d8d300', 'ops/fric_compare.py')
    two_sets = [dict(set=s, design='p114', window='flexion', case_dir='p114', fric_reached=True, rom_reached=True, window_check={}, fric_translation_mm=0.9, u_h_at_rom=0.5)
                for s in ('physio_fric3', 'physio_fric5')]
    if old is not None:
        def twin_counts(rows, best):
            m = extract_source(old, ['ok', 'rom'], inject={'rows': rows, 'best': best}, allow_calls=('ok', 'rom')); return m.ok, m.rom
        assert_catches(prop_counts_run_over_winners, twin_counts, two_sets)
    assert_catches(prop_counts_run_over_winners, lambda rows, best: ([r for r in rows if r['fric_reached']], [r for r in rows if r['rom_reached']]), two_sets)
    # FE-355: the pre-fix source itself (commit f8e769f: `import re` below its first use)
    old = git_source(E, 'f8e769f', 'ops/fric_compare.py')
    if old is not None:
        assert_catches(prop_every_module_level_name_is_bound, old)
        assert 're' in {n for _, n in names_used_before_bound(old)}
    assert_catches(prop_every_module_level_name_is_bound, 'import os\nx = re.findall("a", "a")\nimport re\n')
    assert_catches(prop_every_module_level_name_is_bound, 'def f(): return helper()\ny = f()\ndef helper(): return 1\n')
    # FE-497: the production e07_batch.py with its RANK statement behind a '#'
    broken = comment_out(read_ops('e07_batch.py'), 'RANK')
    assert_catches(prop_every_module_level_name_is_bound, broken)
    assert 'RANK' in {n for _, n in names_used_before_bound(broken)}
    assert_catches(prop_no_statement_behind_a_comment, broken)
