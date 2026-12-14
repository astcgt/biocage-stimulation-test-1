"""Tied split cases of the retarget round TIEDCOV2 (pre-registration ../biocage-evo/results/method/slipout/TIEDCOV2_PREREGISTRATION.md).
Same composition as the TIEDCOV set tied_cov_split (../tiedcov_1213/build.py), with the amplitudes retargeted from the TIEDCOV runs
(h63.tied_amplitudes(..., prev_set='tied_cov_split') = h28 rot_retarget, the rule of the first-round passes physio_rot_split3 / split4).
Designs: the TIEDCOV designs whose retargeted amplitudes differ from the TIEDCOV amplitudes in at least one window (32 on 2026-12-14).
Gate: each new params file equals the TIEDCOV params file of the design apart from physio_rot_rad.
usage: python build.py list | build [pNNN ..]      set human_study/al_v2/tied_cov_split_b (needs its settings class)"""
import os, sys, json, subprocess, importlib.util
P = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..')); SET = 'tied_cov_split_b'; PREV = 'tied_cov_split'
spec = importlib.util.spec_from_file_location('h63', os.path.join(P, 'scripts/5_compute/h63_new_design_runner.py')); h63 = importlib.util.module_from_spec(spec); spec.loader.exec_module(h63)

if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'list'; h28 = h63.load_h28(); out = []
    S = json.load(open(os.path.join(P, '..', 'biocage-evo', 'results/method/slipout/tiedcov_summary.json')))['designs']
    only = sys.argv[2:]
    for p in sorted(S):
        if only and p not in only: continue
        f1 = os.path.join(P, h63.AL, PREV, p + '_params.json'); old = json.load(open(f1))
        rot, info = h63.tied_amplitudes(h28, p, 'physio_v3', PREV)
        if rot is None: out.append(dict(design=p, refused=info)); continue
        changed = {w: [old['physio_rot_rad'][w], rot[w]] for w in old['physio_rot_rad'] if abs(old['physio_rot_rad'][w] - rot[w]) > 1e-12}
        row = dict(design=p, changed=changed, retarget_from=info.get('retarget_from'))
        if changed and cmd == 'build':
            prm = dict(old, physio_rot_rad=rot)
            assert {k: v for k, v in prm.items() if k != 'physio_rot_rad'} == {k: v for k, v in old.items() if k != 'physio_rot_rad'}   # gate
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
    print(len(out), 'designs;', sum(1 for r in out if r.get('changed')), 'with changed amplitudes;', sum(1 for r in out if r.get('h24')), 'ready')
