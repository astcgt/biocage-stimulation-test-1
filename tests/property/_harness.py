"""Shared helpers of the property tests (tests/property).

Why this file exists
  Every test here comes from one error that was found and fixed in this project (ledger: human_study/qa/FIXED_ERRORS.json).
  A test must (1) check the REAL production code, (2) hold for generated inputs, not only for the one case that went wrong,
  and (3) be shown to FAIL on the original bug (a test that passes with and without the bug tests nothing).

How the production code is reached without changing it
  Many pipeline scripts execute at import time (they read sys.argv, scan run directories and write result files), so they
  cannot be imported. `extract()` parses the source file and executes ONLY the requested top-level functions and constant
  assignments in a fresh namespace. The function bodies are the production bodies, byte for byte; the script body never runs.
  Modules with a `__main__` guard are imported normally with `load_module()`.
  No production file is edited or touched (the capability audit h33 tracks their modification times).

How "fails on the original bug" is shown
  Each test module defines the property once as a function that takes the implementation as an argument. It is run on the
  production implementation (must hold) and on a 'buggy twin' that reproduces the original mistake (must be caught):
  `assert_catches()` asserts that the property raises AssertionError for the buggy twin on a given witness input.
  Where the pre-fix source is still in git, `git_source()` returns it so the twin is the historical code itself.
"""
import ast, importlib.util, os, subprocess, sys, types

P = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))        # platform repository
E = os.path.join(os.path.dirname(P), 'biocage-evo')                                      # evolution repository (sibling)
HS = os.path.join(P, 'human_study')
RES = os.path.join(E, 'results', 'method')


def load_module(path, name=None, extra_sys_path=()):
    """Import a production module that is safe to import (it has a __main__ guard and no work at import time)."""
    path = os.path.abspath(path)
    for d in (os.path.dirname(path),) + tuple(extra_sys_path):
        if d not in sys.path: sys.path.insert(0, d)
    name = name or '_prod_' + os.path.splitext(os.path.basename(path))[0]
    if name in sys.modules: return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec); sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _is_const(node):
    """True when an expression contains no call, attribute access or name other than a few safe builtins: safe to execute."""
    for n in ast.walk(node):
        if isinstance(n, (ast.Call, ast.Attribute, ast.Subscript, ast.Lambda, ast.Await, ast.Yield, ast.YieldFrom,
                          ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            return False
        if isinstance(n, ast.Name) and n.id not in ('True', 'False', 'None', 'dict', 'float', 'int'):
            return False
    return True


def extract_source(src, names, inject=None, filename='<production source>', allow_calls=()):
    """Execute only the top-level definitions `names` of a source text; return the namespace as a module-like object.

    names        functions / classes / constant assignments to take. A constant assignment is executed only when its value is
                 a pure literal expression (numbers, strings, tuples, lists, dicts); list a name in `allow_calls` to execute
                 an assignment whose value calls something (for example a lambda or dict(...)) - the caller vouches it is pure.
    inject       names the functions need from the script's module scope (for example paths or already-loaded modules).
    Imports of the standard library and numpy at top level are executed; project-local imports that fail are skipped.
    """
    tree = ast.parse(src, filename); names = set(names); body = []; found = set()
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            body.append(('import', node))
        elif isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in names:
            body.append(('def', node)); found.add(node.name)
        elif isinstance(node, ast.Assign):
            tg = [t.id for t in node.targets if isinstance(t, ast.Name)]
            tg += [e.id for t in node.targets if isinstance(t, ast.Tuple) for e in t.elts if isinstance(e, ast.Name)]
            hit = names & set(tg)
            if hit and (_is_const(node.value) or hit & set(allow_calls)):
                body.append(('assign', node)); found |= hit
            elif hit:
                raise ValueError(f'{filename}: assignment of {sorted(hit)} is not a pure literal; pass allow_calls or inject it')
    missing = names - found
    if missing: raise KeyError(f'{filename}: top-level names not found: {sorted(missing)}')
    ns = {'__name__': '_extracted_', '__builtins__': __builtins__}
    ns.update(inject or {})
    for kind, node in body:
        code = compile(ast.Module(body=[node], type_ignores=[]), filename, 'exec')
        if kind == 'import':
            try: exec(code, ns)
            except Exception: pass                      # project-local import that needs the script's sys.path: not needed here
        else:
            exec(code, ns)
    mod = types.SimpleNamespace(**{k: v for k, v in ns.items() if not k.startswith('__')}); mod._ns = ns
    return mod


def extract(path, names, inject=None, allow_calls=()):
    """`extract_source` on a production file (the file is only read)."""
    with open(path, encoding='utf-8') as f: src = f.read()
    return extract_source(src, names, inject=inject, filename=path, allow_calls=allow_calls)


def git_source(repo, rev, relpath):
    """Source text of a file at a git revision (the pre-fix code of an error), or None when git cannot give it."""
    r = subprocess.run(['git', '-C', repo, 'show', f'{rev}:{relpath}'], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 and r.stdout else None


def assert_catches(prop, buggy_impl, *witness, **kw):
    """The property must FAIL (AssertionError) for the buggy twin on the witness input; otherwise the test is void."""
    try:
        prop(buggy_impl, *witness, **kw)
    except AssertionError:
        return
    raise AssertionError('the property did not catch the original bug on its witness input: this test would not have '
                         'found the error it was written for')
