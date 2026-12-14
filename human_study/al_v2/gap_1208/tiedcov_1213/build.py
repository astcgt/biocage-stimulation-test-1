"""Tied split cases for the coverage run TIEDCOV (pre-registration ../biocage-evo/results/method/slipout/TIEDCOV_PREREGISTRATION.md): first-round designs that have
no tied slip read-out (55 designs, 52 of them behind the compression gate) plus p039, p121, p131 (pending item 34 (b)).
Each case is composed exactly as the first-round split set physio_rot_split2: settings 'common' + the split class + the template keys of physio_rot_split2 + the
design's own mesh, height and material genes (from its physio_v3 prerun params) + the amplitudes of the first-round rule (h28 rot_targets from the physio_v3 prerun;
a window the prerun did not reach takes the first-round fallback amplitude). The functions are those of scripts/5_compute/h63_new_design_runner.py (self-test 42/42).
usage: python build.py list            designs and amplitude source (no file written)
       python build.py build [pNNN ..] writes human_study/al_v2/tied_cov_split/<pid>_params.json, builds the case (h14) and runs h24; needs the settings class
"""
import os, sys, json, csv, re, subprocess, importlib.util
P = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..')); SET = 'tied_cov_split'
spec = importlib.util.spec_from_file_location('h63', os.path.join(P, 'scripts/5_compute/h63_new_design_runner.py')); h63 = importlib.util.module_from_spec(spec); spec.loader.exec_module(h63)
EXTRA = ('p039', 'p121', 'p131')


def designs():
    R = {r['design']: r for r in csv.DictReader(open(os.path.join(P, '..', 'biocage-evo', 'results/method/mu_req_field.csv')))}
    return sorted([p for p, r in R.items() if not r['mu_req_max']] + list(EXTRA)), R


def compose(pid, S, tmpl, h28):
    f = os.path.join(P, h63.AL, 'physio_v3', pid + '_params.json')
    if not os.path.exists(f): return None, dict(refused='no physio_v3 params')
    old = json.load(open(f)); rot, info = h63.tied_amplitudes(h28, pid, 'physio_v3')
    if rot is None: return None, info
    return h63.compose_tied(S, 'tied_split', tmpl, old['cage_npz'], old['d'], old, rot), info


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'list'; S = h63.settings(); h28 = h63.load_h28()
    tmpl, ref = h63.template_ref(S, h63.TIED_STAGES['tied_split']['ref'], h63.TIED_STAGES['tied_split']['extra'])
    st = h63.tied_selftest(S, 'tied_split', tmpl, ref); assert st['n_identical'] == st['n_files'], st   # the composition must reproduce every physio_rot_split2 params file
    ps, R = designs(); only = sys.argv[2:] or ps; out = []
    for p in ps:
        if p not in only: continue
        prm, info = compose(p, S, tmpl, h28)
        row = dict(design=p, tied_class=R[p]['verdict_class'], refused=info.get('refused'), windows_on_fallback=info.get('windows_on_fallback'))
        if prm is not None and cmd == 'build':
            sd = os.path.join(P, h63.AL, SET); os.makedirs(sd, exist_ok=True); cd = os.path.join(sd, p)
            if os.path.exists(cd + '_params.json') and json.load(open(cd + '_params.json')) != prm: sys.exit(f'{p}: a different params file exists; refused')
            json.dump(prm, open(cd + '_params.json', 'w'), indent=1)
            if not os.path.exists(os.path.join(cd, 'case.feb')):
                r = subprocess.run([sys.executable, os.path.join(P, 'scripts/3_cage_case/h14_build_case.py'), cd + '_params.json', cd], cwd=P, capture_output=True, text=True)
                if r.returncode: row['build_error'] = r.stderr[-300:]
            if 'build_error' not in row:
                sys.path[:0] = [os.path.join(P, 'scripts/5_compute')]; import h24_preflight
                c = h24_preflight.check(cd); row.update(h24=bool(c['ok']), h24_errors=c['errors'])
        out.append(row); print(json.dumps(row, ensure_ascii=False), flush=True)
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), cmd + '_report.json'), 'w'), indent=1, ensure_ascii=False)
    print(len(out), 'designs;', sum(1 for r in out if r['refused']), 'refused;', sum(1 for r in out if r.get('h24')), 'ready')
