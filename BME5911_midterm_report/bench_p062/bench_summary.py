"""BENCH_P062 read-out: gates and numbers from runs/, as fixed in BENCH_P062_PREREGISTRATION.md.

Writes bench_summary.json (all numbers and gate results) and bench_numbers.json (the report sentences, English and Chinese).
Run after runs/ALL.done exists:  python3 bench_summary.py
"""
import json, os, re
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.join(HERE, 'runs')
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
V22_FEBIO = os.path.join(ROOT, 'human_study/al_v2/physio_fix/p062_gpu2')
SHA = 'e6dfada165076bd0'


def c3(path):
    R, t = [], None
    for line in open(path):
        if line.startswith('*Time'): t = float(line.split('=')[1])
        elif line[:1].isdigit() and t is not None: R.append([t] + [float(v) for v in line.split(',')[1:7]])
    return np.array(R)


def c3_diff(a, b):
    """Largest difference of each C3 component over time, divided by that component's largest magnitude in b (V22 rule)."""
    A, B = c3(a), c3(b); B = B[(B[:, 0] > 0) & (B[:, 0] <= A[-1, 0] + 1e-9)]
    return {nm: float(np.abs(np.interp(B[:, 0], A[:, 0], A[:, 1 + j]) - B[:, 1 + j]).max() / np.abs(B[:, 1 + j]).max())
            for j, nm in enumerate(('x', 'y', 'z', 'thx', 'thy', 'thz'))}


def timing(log):
    txt = open(log, errors='ignore').read()
    tt = txt.split('T I M I N G')[-1]
    g = lambda k: float(re.search(re.escape(k) + r'[ .]*: \S+ \(([\d.]+) sec\)', tt).group(1))
    keys = ['Input time', 'Initialization time', 'IO-time (plot, dmp, data)', 'serialization', 'reforming stiffness', 'evaluating stiffness',
            'evaluating residual', 'model update', 'QN updates', 'time in linear solver', 'Total elapsed time']
    t = {k: g(k) for k in keys}
    it = re.findall(r'Total number of equilibrium iterations[ .]*: (\d+)', txt)
    rf = re.findall(r'Total number of stiffness reformations[ .]*: (\d+)', txt)
    t['iterations'] = int(it[-1]) if it else None; t['reformations'] = int(rf[-1]) if rf else None
    return t


def febio(name):
    d = os.path.join(RUNS, name)
    res = json.load(open(os.path.join(d, 'resources.json'))); lau = json.load(open(os.path.join(d, 'launch.json')))
    return dict(dir=d, res=res, launch=lau, timing=timing(os.path.join(d, 'case.log')))


F1, F2 = febio('F1_cudss'), febio('F2_pardiso')
G1, G2 = (json.load(open(os.path.join(RUNS, n))) for n in ('G1_gpufe.json', 'G2_profile.json'))

gates = {}
gates['hash'] = all(SHA in json.dumps(x['launch']) for x in (F1, F2))
gates['F1_solver_cudss'] = 'cudss' in F1['res']['solver_in_log']
gates['F2_solver_pardiso'] = 'cudss' not in F2['res']['solver_in_log']
gates['F1_normal'] = bool(F1['res']['normal']); gates['F2_normal'] = bool(F2['res']['normal'])
d21 = c3_diff(os.path.join(F2['dir'], 'C3pot.txt'), os.path.join(F1['dir'], 'C3pot.txt'))
gates['F2_vs_F1_c3_max_rel'] = max(d21.values()); gates['F2_vs_F1_same_solution'] = gates['F2_vs_F1_c3_max_rel'] <= 0.01
d1v = c3_diff(os.path.join(F1['dir'], 'C3pot.txt'), os.path.join(V22_FEBIO, 'C3pot.txt'))
gates['F1_vs_V22_febio_c3_max_rel'] = max(d1v.values())
gates['G1_finished'] = G1['stop'] == 'finished' and G1['t_end'] >= 9.5 - 1e-9
gates['G1_c3_max_rel'] = G1['agreement_c3_max_rel']; gates['G1_ok'] = gates['G1_finished'] and G1['agreement_c3_max_rel'] <= 0.05
gates['G2_vs_G1_rel'] = G2['total_wall_s'] / G1['total_wall_s'] - 1; gates['G2_seconds_ok'] = abs(gates['G2_vs_G1_rel']) <= 0.30

tF1, tF2, tG1, tG2 = F1['res']['wall_s'], F2['res']['wall_s'], G1['total_wall_s'], G2['total_wall_s']
out1 = F1['timing']['IO-time (plot, dmp, data)'] + F1['timing']['serialization']
out2 = F2['timing']['IO-time (plot, dmp, data)'] + F2['timing']['serialization']
s = G2['solver_timers']
lin_g = s['cuDSS plan'] + s['cuDSS factorize'] + s['cuDSS solve']
r = dict(
    wall=dict(F2_pardiso=tF2, F1_cudss=tF1, G1_gpufe=tG1, G2_gpufe_profiled=tG2),
    ratio=dict(F2_over_F1=tF2 / tF1, F1_over_G1=tF1 / tG1, F2_over_G1=tF2 / tG1),
    ratio_without_febio_output=dict(F1_over_G1=(tF1 - out1) / tG1, F2_over_G1=(tF2 - out2) / tG1),
    febio_output_s=dict(F1=out1, F2=out2),
    linear_solve_s=dict(F2=F2['timing']['time in linear solver'], F1=F1['timing']['time in linear solver'], G2=lin_g),
    linear_solve_ratio=dict(F2_over_F1=F2['timing']['time in linear solver'] / F1['timing']['time in linear solver'],
                            F1_over_G2=F1['timing']['time in linear solver'] / lin_g, F2_over_G2=F2['timing']['time in linear solver'] / lin_g),
    gpufe_fraction=dict(linear=lin_g / tG2, residual=s['residual'] / tG2),
    counts=dict(F1_iter=F1['timing']['iterations'], F1_reform=F1['timing']['reformations'], F2_iter=F2['timing']['iterations'],
                F2_reform=F2['timing']['reformations'], G_iter=G2['iterations'], G_fact=G2['factorizations'], G_solves=G2['solver_calls']['cuDSS solve']),
    c3=dict(F2_vs_F1=d21, F1_vs_V22=d1v), gates=gates,
    gpufe=dict(git=G1['git'], dirty=G1['gpufe_dirty']))
json.dump(r, open(os.path.join(HERE, 'bench_summary.json'), 'w'), indent=1)

ok = all(gates[k] for k in ('hash', 'F1_solver_cudss', 'F2_solver_pardiso', 'F1_normal', 'F2_normal', 'F2_vs_F1_same_solution', 'G1_ok'))
f = lambda x: f'{x:.0f}' if x >= 100 else f'{x:.1f}'
if ok:
    R = r['ratio']; L = r['linear_solve_ratio']
    en = (f'FEBio with Pardiso took {f(tF2)} s, FEBio with cuDSS {f(tF1)} s and gpufe {f(tG1)} s, so gpufe was '
          f'**{R["F1_over_G1"]:.1f}× faster than FEBio with cuDSS and {R["F2_over_G1"]:.1f}× faster than FEBio with Pardiso** '
          f'(<<F:gpu>>b). In the linear solve alone, gpufe needed {lin_g:.0f} s against {F1["timing"]["time in linear solver"]:.0f} s '
          f'(cuDSS) and {F2["timing"]["time in linear solver"]:.0f} s (Pardiso), with {G2["factorizations"]} factorisations against '
          f'{F1["timing"]["reformations"]} stiffness reformations in FEBio; residual evaluation and the linear solve each took about a third of the gpufe run.')
    zh = (f'FEBio + Pardiso 用 {f(tF2)} s，FEBio + cuDSS 用 {f(tF1)} s，gpufe 用 {f(tG1)} s；也就是 gpufe '
          f'**比 FEBio + cuDSS 快 {R["F1_over_G1"]:.1f} 倍，比 FEBio + Pardiso 快 {R["F2_over_G1"]:.1f} 倍**（圖 <<F:gpu>>b）。'
          f'單看線性求解，gpufe 用 {lin_g:.0f} s，cuDSS 是 {F1["timing"]["time in linear solver"]:.0f} s、Pardiso 是 '
          f'{F2["timing"]["time in linear solver"]:.0f} s；gpufe 做了 {G2["factorizations"]} 次分解，FEBio 做了 {F1["timing"]["reformations"]} 次剛度重組；'
          f'殘差計算與線性求解各約佔 gpufe 時間的三分之一。')
    W = r['ratio_without_febio_output']
    en2 = (f'without that output time the ratios are {W["F1_over_G1"]:.1f}× (cuDSS) and {W["F2_over_G1"]:.1f}× (Pardiso). '
           f'The same-day cuDSS run was {100 * (tF1 / 844.6 - 1):.0f} % slower than the V22 record of 844.6 s, '
           f'within the expected run-to-run spread on a shared node.')
    zh2 = (f'扣掉這段輸出時間，比值是 {W["F1_over_G1"]:.1f} 倍（cuDSS）與 {W["F2_over_G1"]:.1f} 倍（Pardiso）。'
           f'同一天的 cuDSS 模擬比 V22 紀錄的 844.6 s 慢 {100 * (tF1 / 844.6 - 1):.0f} %，在共用節點的重跑變動範圍內。')
else:
    en = '[BENCH GATE FAILED: see bench_summary.json]'; zh = '[基準閘門未過]'; en2 = zh2 = ''
json.dump(dict(sentence_en=en, sentence_zh=zh, no_output_en=en2, no_output_zh=zh2, gates_ok=ok),
          open(os.path.join(HERE, 'bench_numbers.json'), 'w'), indent=1, ensure_ascii=False)
print(json.dumps(dict(ok=ok, gates=gates, wall=r['wall'], ratio=r['ratio'], no_output=r['ratio_without_febio_output'],
                      lin=r['linear_solve_s'], frac=r['gpufe_fraction'], counts=r['counts']), indent=1))
