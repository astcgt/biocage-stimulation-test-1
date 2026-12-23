#!/usr/bin/env python3
"""New-design runner, DRY-RUN level (2026-12-07). One command from "design description" to "ready to launch", and the commands
from "runs finished" to "read-outs", for a NEW cage design of the second evolution round. Nothing here starts FEBio or uses a GPU.

Recipe (every element is a PI decision; the VALUES are read from the records at run time, they are not typed in this file):
  1 geometry   an existing design-A family (genes E_hard, E_soft, theta) or a compiled Design-Grammar specification
               (../biocage-evo/ops/geom_compile.py, ../biocage-evo/docs/DESIGN_GRAMMAR.md)
  2 heights    every design at TWO cage heights (gene d, 撐高量): reference 0.8 mm (the verdict is read here) and loosened 0.5 mm
               PI 2026-11-18 item G1: human_study/PI_PENDING_DECISIONS.md:47, human_study/DECISIONS.md:2405-2406,
               ../biocage-evo/ops/propose_round.py:45 (H_REF, H_LOOSE), ../biocage-evo/docs/ROUND2_ARCHITECTURE.md:242-243
  3 insertion  process G for every new design: PI 2026-11-22 item 16(a), PI_PENDING_DECISIONS.md:126, DECISIONS.md:2642 and :2651.
               Process G = the keys of the settings class (h50_relG_batch.py:5-9 and :24 "the keys come from the settings class,
               never from this script"); launch convention h18 + cbuild_fric + BIOCAGE_STICK_MEMORY (pilot_mu03/drive_mu03r_e.sh:14)
  4 R17        before any simulation of a new shape: every cage element's material in the deck = the design field
               (usage limit R17, DECISIONS.md:2664; scripts/8_audit/h59_design_field_check.py:29 one())
  5 gate       scripts/5_compute/h24_preflight.py check() must pass on every built case dir (h24_preflight.py:99)
  6 windows    flexion + extension by route E (window_drive_mode rigid_relative: PI 2026-11-11 decision 1a,
               ../biocage-evo/ops/fric_compare.py:26-32, h30_split_windows.py:75), full Newton (window_max_ups 0: PI 2026-11-22 item 12,
               PI_PENDING_DECISIONS.md:122, DECISIONS.md:2644), official friction coefficient 0.3 (PI 2026-11-20 decision 9,
               DECISIONS.md:2575); built and run by h51 generic mode (keys ../biocage-evo/ops/mu03rN_lane.sh:7; call form pilot_mu03/drive_mu03r_e.sh:21-22)
  7 read-outs  the verdict chain, in the order of human_study/al_v2/pilot_mu03/finish_e.sh:9-10; it reads FIXED lists of sets:
               `plan` prints what has to be added there. This script edits none of those files.

usage: python scripts/5_compute/h63_new_design_runner.py plan   <design.json> [--set NAME]
       python scripts/5_compute/h63_new_design_runner.py build  <design.json> [--set NAME] [--slim] [--make-mesh]
       python scripts/5_compute/h63_new_design_runner.py build-tied <design.json> --set r2_tied_prerun --stage tied_prerun
       python scripts/5_compute/h63_new_design_runner.py build-tied <design.json> --set r2_tied_split --stage tied_split [--prerun r2_tied_prerun] [--prev SET]
       python scripts/5_compute/h63_new_design_runner.py launch <design.json> --set NAME [--stage tied_prerun --split SET] [--gpu N]
                    PRINT ONLY (PI 2026-12-11 item 43 U3): checks that the cases are ready (registered classes, built deck, passing and current
                    h24 preflight, no run files) and prints the one project-lane command for them. It starts nothing. Exit 3 = ready, 1 = not ready.
                    The lane is started by the caller (round driver ../biocage-evo/ops/r2_round.py pump, or by hand) with exactly that command.
  --set NAME   set directory human_study/al_v2/NAME (default dryrun_b10); build only writes into a set this runner created
  --slim       after hashing, delete the two w_*/case.feb copies h30 writes (15 MB each); the case dir is then NOT launchable
  --make-mesh  create a missing family mesh with h12 in the shared cache human_study/al/meshes, as h22 does (h22:83-86)

design.json:
  {"design": "A-01",                                   label (file-name safe)
   "source": "where the design comes from",
   "geometry": {"kind": "family", "family": "axial_mix"}                 <gradient>_<fabrication> of design A
            or {"kind": "compiled", "spec": "<grammar spec.json>", "base_family": "axial_mix"},
   "genes": {"E_hard": 840.5, "E_soft": 10.5, "theta": 0.201},
   "case_ids": {"0.8": "p901", "0.5": "p902"},        one pNNN per height: p150+ from ../biocage-evo/results/round2/case_ids.json (ops/alloc_case_ids.py; PI 2026-12-11 item 43 U2), p900-p999 test ids
   "heights_mm": [1.15], "heights_reason": "...",    only for a test that is NOT the recipe (e.g. reproduction of an old deck)
   "reproduce": {"1.15": {"params": "<existing params.json>", "run_dir": "<its finished _gpuN run dir>"}}}   optional
build writes human_study/al_v2/<set>/<pNNN>_params.json, <pNNN>/ (h14 + h30), <pNNN>/preflight.json (h24) and
<set>/<design>_runner_report.json (what passed, what failed, sha256 of the built decks). Exit 0 = every case passed R17 and h24.
"""
import os, sys
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'; sys.dont_write_bytecode = True      # the audit system tracks the modification times under scripts/: no .pyc is (re)written by this process or its children
BUILD_THREADS = 4                                                                 # CPU-only pre-processing (task limit 2026-12-07: at most 4 threads); h12 / h14 / h24 / h37 children inherit it
for _v in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS'): os.environ[_v] = str(BUILD_THREADS)
import json, glob, re, time, hashlib, subprocess, argparse

P = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EV = os.path.normpath(os.path.join(P, '..', 'biocage-evo'))
AL = 'human_study/al_v2'
SETTINGS = os.path.join(P, 'human_study/current_settings.json')
H12 = os.path.join(P, 'scripts/3_cage_case/h12_cage_mesh.py'); H14 = os.path.join(P, 'scripts/3_cage_case/h14_build_case.py')
H30 = os.path.join(P, 'scripts/3_cage_case/h30_split_windows.py'); H37 = os.path.join(P, 'scripts/8_audit/h37_qa_check.py')
GEOM_COMPILE = os.path.join(EV, 'ops/geom_compile.py')
FEBIO_FRIC = 'third_party/FEBio/cbuild_fric/bin/febio4'      # the binary of the stick-memory law (h50_relG_batch.py:23; pilot_mu03/drive_mu03r_e.sh:14)

# ---- recipe constants: only names of records; the values behind them are read at run time
HEIGHTS = (('reference', 0.8), ('loosened', 0.5))            # PI 2026-11-18 item G1 (PI_PENDING_DECISIONS.md:47; propose_round.py:45)
INSERTION_CLASS = AL + '/pilot_mu03G/'                       # the registered settings class that holds process G (PI 2026-11-22 item 16(a)) AND mu 0.3 (PI 2026-11-20 decision 9); made by pilot_mu03/build_e.py:3 as "physio_relG params + mu 0.3"
WINDOW_CLASS = AL + '/pilot_mu03GrN/'                        # the same + route E + full Newton (PI 2026-11-22 item 12): h37_qa_check.py:423, ../biocage-evo/ops/mu03rN_lane.sh:12
H51_KEY_ORDER = ('restart_env', 'window_drive_mode', 'window_min_residual', 'window_max_ups')   # the keys of H51_KEYS in ../biocage-evo/ops/mu03rN_lane.sh:7 (values come from WINDOW_CLASS)
SKIP_MARK = 'BIOCAGE_WINDOWS_BY_RESTART'                      # a name inside restart_env that no solver reads (PI 2026-12-23, pending item 89 (b)): h31_split_run.py stops after the insertion when the lane does not export it; see set_classes()
MESHES = 'human_study/al/meshes'                             # shared cage-mesh cache (h22_active_learning.py:36)
CORES = 6                                                    # threads per FEBio run of the process-G lanes (../biocage-evo/ops/relG_drive.py:19; pilot_mu03/drive_mu03r_e.sh:12-14)
QUOTA = 32                                                   # account core quota (h51_relG_fallback.py:32; wait_quota.sh)
GPU_NEED_MIB = int(1.5 * 7000)                               # free GPU memory h19 asks for one cage case (h19_scheduler.py:22: "cage case peak ~7 GB on GPU (measured 2026-10-20)")
OWNER_MARK = 'H63_SET.json'                                  # written into a set directory this runner created; build refuses any other existing directory

DECIDED = [   # PI 2026-12-11 「43 照建議」 (human_study/PI_PENDING_DECISIONS.md item 43; DECISIONS 2026-12-11 11:4x)
    ('U1 set names and settings classes',
     'Round 2: insertion set pilot_mu03_r2G, window set pilot_mu03_r2GrN (= --set pilot_mu03_r2G; the window set is <set>rN). Their classes in '
     'human_study/current_settings.json are copies of pilot_mu03G / pilot_mu03GrN, apart from the one name BIOCAGE_WINDOWS_BY_RESTART that restart_env of both may carry (PI 2026-12-23, pending item 89 (b); set_classes() stops on any other difference). The names keep the three name-based rules working (h37 R7 "pilot", '
     'replicate_agreement "mu03", obs01_batch "pilot_mu03" tag); the fixed set lists of CHAIN still need one line each per new set.'),
    ('U2 case ids (pNNN) of new designs',
     'p150 and up, handed out only by ../biocage-evo/ops/alloc_case_ids.py from a proposal file into ../biocage-evo/results/round2/case_ids.json '
     '(id -> batch, design, height). This runner refuses p000-p149, refuses p150-p899 ids that are not in that table for the same design and height, '
     'and accepts p900-p999 only as test ids outside the round-2 sets.'),
    ('U3 GPU scheduler and declared resources',
     'Project lanes, as pending item 21 甲 (tmux lane + scripts/5_compute/wait_quota.sh + h18 / h51), not gpusched. The lane form below is the one to use; '
     'host RAM is not declared (the lanes gate on cores and GPU memory).'),
    ('U4 tied screening of a new design',
     'Yes: every new design gets the tied screening first (the verdict chain builds its design list and the compression gate only from tied runs). '
     'Built 2026-12-12 as `build-tied --stage tied_prerun` (set r2_tied_prerun: moment-control prerun, as al_v2/physio_v3) and '
     '`build-tied --stage tied_split` (set r2_tied_split: split run, amplitudes by the h28 rot_targets rule from the design\'s own prerun; refused '
     'without a finished prerun) with retarget passes `--prev r2_tied_split` -> r2_tied_split_b -> r2_tied_split_c (as physio_rot_split3 / split4). '
     'Accepted by rebuilding physio_v3/p062, physio_rot_split2/p062 and physio_rot_split4/p036 (decks, params and window decks identical: '
     'human_study/al_v2/gap_1208/tied_1212/). Same two h28 functions as the first round (all 42 split2 amplitude sets trace to rot_targets or '
     'rot_retarget; 15 of 17 retarget passes trace, 13 of 17 with today\'s code after the 2026-11-02/03 filter fixes); per-window fallback kept as '
     'in the first round. Only 41 of the 149 first-round designs have a split read-out (the rest come from sequential runs), so comparing a new '
     'design with them also rests on NUM-07 (split = sequential, R24). The verdict chain reads new tied sets only after its SETS lists are extended (CHAIN).'),
]
UNDECIDED = [
    ('U5 joint-driven windows of the insertion run',
     'h18 -> h31 runs the two joint-driven windows after the insertion when the stick-memory environment is exported (h31_split_run.py:57-65), as in pilot_mu03G. '
     'The verdict chain does not read them (pilot_mu03G is not in fric_compare SETS). Keep or skip is not on record; h31 has no switch to skip them under process G.'),
    ('U6 window that stops under route E + full Newton',
     'Usage limit R18: a stopped run is not a verdict. The production-law fallback exists only for physio_relG at mu 0.35 (fric_compare.py:48 FALLBACK_SRC); nothing is defined for a new mu 0.3 design.'),
    ('U7 pairing of the two heights in the read-out',
     'G1 reads the verdict at 0.8 mm and uses 0.5 mm as the loosened condition; verdicts.json has one row per pNNN and no field that links the two heights of one design.'),
    ('U8 replicate decks',
     'Arm A = 4 new designs x 2 heights + 2 replicates (PI_PENDING_DECISIONS.md:47); this runner builds one deck per (design, height). How a replicate is named and launched is not on record.'),
    ('U9 a family mesh that is not in the cache',
     'h22 writes a new mesh into the shared cache human_study/al/meshes (h22_active_learning.py:83-86). The runner does the same only with --make-mesh.'),
]

CHAIN = [   # what a new pair of sets (insertion set INS, window set WIN) needs before the chain reads it; this runner edits none of these files
    ('human_study/current_settings.json', 'classes "human_study/al_v2/INS/" and ".../WIN/" (h24 compares every case with them; h47 build runs h24 on the window case). '
                                          'Any edit of this file invalidates every unstarted preflight (h24 fingerprint).'),
    ('scripts/8_audit/h37_qa_check.py', ':48 PRODUCTION_OPTIONS for INS and WIN if their names do not contain "pilot" (R7); :415-423 ROUTE_E row for WIN (R19: base class, src_set INS, extra keys, plus mu / window_max_ups)'),
    ('../biocage-evo/ops/fric_compare.py', ':18 SETS += WIN (position = rank); :37 MU03_SETS += WIN (else the window is labelled mu 0.35, :45); :41 NEWTON_SETS += WIN (else window_solver says quasi-Newton); '
                                           ':47 STICK_SETS += WIN; :42-44 PROCESS[WIN], WINDOW_LAW[WIN], WINDOW_DRIVE[WIN] (else None / the joint-drive text of :31)'),
    ('../biocage-evo/ops/e07_batch.py', ':21 SETS += WIN; :85 the route-E tuple += WIN (else window_drive says "absolute rigid joint")'),
    ('../biocage-evo/ops/replicate_agreement.py', 'argument list of finish_e.sh:9 += WIN; :17 MU is 0.3 only when the set NAME contains "mu03"'),
    ('../biocage-evo/ops/surrogate_fit.py', ':53 PROC_G += INS / WIN (insertion process as a model input)'),
    ('../biocage-evo/ops/collect_split.py', ':28 SETS are the tied sets only; :145 the design list comes from them (see U4)'),
    ('../biocage-evo/ops/obs01_batch.py', ':48 the result tag carries the set name only when it starts with "pilot_mu03" (two sets with the same pNNN and window would share one tag)'),
    ('scripts/8_audit/h59_design_field_check.py', ':21-22 SETS += INS (the stored R17 audit file human_study/qa/design_field_check.json)'),
    ('scripts/8_audit/h62_weak_spots.py', ':23-24 SETS friction += INS, WIN (weak-spot register of stopped runs, usage limit R18)'),
    ('scripts/8_audit/h57_rebuild_sweep.py', ':22-23 INSERTION_OF[WIN] = INS (rebuild sweep of the verdict-source decks)'),
]


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def rel(path): return os.path.relpath(os.path.abspath(path), P)


def settings():
    S = json.load(open(SETTINGS))
    for c in (INSERTION_CLASS, WINDOW_CLASS):
        if c not in S['classes']: sys.exit(f'settings class {c} is not in human_study/current_settings.json (renamed? PI 2026-11-22 item 18(a)): point INSERTION_CLASS / WINDOW_CLASS at the registered process-G mu 0.3 classes')
    return S


def template(S):
    """The per-case keys that are neither genes nor settings (today: fsu_info, test). Value = the one every params file of the
    reference set carries; a key with two values stops the runner (it would be a silent choice)."""
    ref = sorted(glob.glob(os.path.join(P, INSERTION_CLASS, 'p[0-9][0-9][0-9]_params.json')))
    known = set(S['common']) | set(S['classes'][INSERTION_CLASS]) | {'cage_npz', 'd', 'E_hard', 'E_soft', 'theta', 'insertion_process'}
    vals = {}
    for f in ref:
        for k, v in json.load(open(f)).items():
            if k not in known: vals.setdefault(k, set()).add(json.dumps(v, sort_keys=True))
    bad = {k: sorted(v) for k, v in vals.items() if len(v) != 1}
    if not ref or bad: sys.exit(f'template keys not determined by the reference set {INSERTION_CLASS}: files {len(ref)}, keys with several values {bad}')
    return {k: json.loads(next(iter(v))) for k, v in sorted(vals.items())}, ref


def mesh_rel(letter, grad, fab, d): return f'{MESHES}/cage_{letter}_{grad}_{fab}_d{d:.3f}.npz'      # naming of h22_active_learning.py:75-76


def compose(S, tmpl, cage_npz, d, genes, cls=None):
    """params of one process-G mu 0.3 insertion case = settings 'common' + the registered class + the template keys + mesh, height, genes
    (the same content h50_relG_batch.py:52-57 and pilot_mu03/build_e.py:13 reach by copying an older params file).
    cls = the class content to use (set_classes()); None = INSERTION_CLASS (the composer self-test stays on that class)."""
    prm = dict(S['common']); prm.update(S['classes'][INSERTION_CLASS] if cls is None else cls); prm.update(tmpl)
    prm.update(cage_npz=cage_npz, d=d, E_hard=genes['E_hard'], E_soft=genes['E_soft'], theta=genes['theta'])
    prm['insertion_process'] = 'G'                      # provenance key (PI 2026-11-10; h50_relG_batch.py:56)
    return prm


def composer_selftest(S, tmpl, ref):
    """compose() must give back every existing params file of the reference set from its own mesh name, height and genes"""
    diff = []
    for f in ref:
        old = json.load(open(f)); m = re.match(r'cage_([AB])_([a-z]+)_([a-z]+)_d[\d.]+\.npz$', os.path.basename(old['cage_npz']))
        new = compose(S, tmpl, mesh_rel(m.group(1), m.group(2), m.group(3), old['d']) if m else None, old['d'], old)
        if new != old: diff.append(dict(file=rel(f), keys=sorted(k for k in set(new) | set(old) if new.get(k) != old.get(k))))
    return dict(reference_set=INSERTION_CLASS, n_files=len(ref), n_identical=len(ref) - len(diff), differing=diff)


def only_mark_differs(own, base):
    """[] when the class content `own` equals `base` apart from the one name SKIP_MARK inside restart_env; else the keys that differ"""
    oe = dict(own.get('restart_env') or {}); be = dict(base.get('restart_env') or {}); oe.pop(SKIP_MARK, None)
    bad = sorted(k for k in set(own) | set(base) if k != 'restart_env' and (k not in own or k not in base or own[k] != base[k]))
    return bad + (['restart_env'] if oe != be else [])


def set_classes(S, set_name):
    """(insertion class name, its content, window class name, its content) that the cases of a set are composed from.
    A round-2 friction set whose own classes <set>/ and <set>rN/ are registered uses THOSE (h24 compares a case with the class found by its path, and
    h31 / h47 read restart_env from the built case). The runner stops unless each of the two equals its base class (INSERTION_CLASS, WINDOW_CLASS) apart
    from the one name SKIP_MARK inside restart_env, and unless the two carry SKIP_MARK alike (both without it, or both with the same value). So a
    round-2 class cannot drift from the registered process-G mu 0.3 recipe in any other key. Every other set: the base classes, as before."""
    C = S['classes']; ni, nw = f'{AL}/{set_name}/', f'{AL}/{set_name}rN/'
    if set_name not in ROUND2_SETS or set_name in TIED_ROUND2_SETS or ni not in C or nw not in C: return INSERTION_CLASS, C[INSERTION_CLASS], WINDOW_CLASS, C[WINDOW_CLASS]
    for n, base in ((ni, INSERTION_CLASS), (nw, WINDOW_CLASS)):
        bad = only_mark_differs(C[n], C[base])
        if bad: sys.exit(f'settings class {n} differs from {base} in {bad}: a round-2 class may differ from its base class only by the name {SKIP_MARK} inside restart_env')
    mi, mw = ((C[n].get('restart_env') or {}).get(SKIP_MARK) for n in (ni, nw))
    if mi != mw: sys.exit(f'{SKIP_MARK} must stand in restart_env of BOTH {ni} and {nw} with one value, or in neither: {mi!r} / {mw!r}')
    return ni, C[ni], nw, C[nw]


def window_keys(S, set_name=None):
    """H51_KEYS string for h51 generic mode: the keys of mu03rN_lane.sh:7 with the values of the registered window class; the
    insertion class + these keys must BE the window class (else the two records disagree and the runner stops).
    set_name given: the classes of that set (set_classes()); None: INSERTION_CLASS / WINDOW_CLASS."""
    ni, ins, nw, win = set_classes(S, set_name) if set_name else (INSERTION_CLASS, S['classes'][INSERTION_CLASS], WINDOW_CLASS, S['classes'][WINDOW_CLASS])
    keys = {k: win[k] for k in H51_KEY_ORDER}
    if dict(ins, **keys) != win: sys.exit(f'{nw} is not {ni} + {list(H51_KEY_ORDER)}: ' + str(sorted(k for k in set(win) | set(ins) if dict(ins, **keys).get(k) != win.get(k))))
    return '|'.join(f'{k}={json.dumps(v)}' for k, v in keys.items()), keys


ROUND2_SETS = ('pilot_mu03_r2G', 'r2_tied_prerun', 'r2_tied_split', 'r2_tied_split_b', 'r2_tied_split_c')   # PI 2026-12-11 item 43 U1 (window set = <set>rN) and U4 (tied sets, names 授權自行決定 2026-12-11)
CASE_IDS = os.path.join(EV, 'results/round2/case_ids.json')                     # PI 2026-12-11 item 43 U2: written only by ../biocage-evo/ops/alloc_case_ids.py


def check_case_id(pid, design, height, set_name, table=None, reproduce=False):
    """PI 2026-12-11 item 43 U2: p000-p149 are first-round designs (refused, except a reproduction test of that design outside the
    round-2 sets); p900-p999 are test ids (refused in a round-2 set); p150-p899 must be in the id table for this design and height"""
    n = int(pid[1:])
    if n < 150 and reproduce and set_name not in ROUND2_SETS: return
    if n < 150: sys.exit(f'case id {pid}: p000-p149 are first-round designs; new designs get p150+ from {os.path.relpath(CASE_IDS, P)}')
    if n >= 900:
        if set_name in ROUND2_SETS: sys.exit(f'case id {pid}: p900-p999 are test ids, not allowed in the round-2 set {set_name}')
        return
    rows = (table if table is not None else (json.load(open(CASE_IDS)) if os.path.exists(CASE_IDS) else {'rows': []}))['rows']
    hit = [r for r in rows if r['id'] == pid]
    if not hit: sys.exit(f'case id {pid} is not in {os.path.relpath(CASE_IDS, P)} (hand ids out with ../biocage-evo/ops/alloc_case_ids.py)')
    r = hit[0]
    if r['design'] != design or abs(float(r['height_mm']) - float(height)) > 1e-9:
        sys.exit(f"case id {pid} belongs to design {r['design']} at {r['height_mm']} mm in the id table, not to {design} at {height} mm")


def load_design(path, set_name):
    D = json.load(open(path)); g = D.get('geometry') or {}
    if not re.match(r'^[A-Za-z0-9_.-]+$', D.get('design', '')): sys.exit('design.json: "design" must be a file-name-safe label')
    if g.get('kind') not in ('family', 'compiled'): sys.exit('design.json: geometry.kind must be "family" or "compiled"')
    fam = g.get('family') if g['kind'] == 'family' else g.get('base_family')
    if not fam or not re.match(r'^(axial|radial|both)_(mix|interleave)$', fam): sys.exit('design.json: geometry.family / base_family must be <axial|radial|both>_<mix|interleave> (design-A families: ROUND2_ARCHITECTURE.md "PI decisions 2026-11-18 04:58")')
    for k in ('E_hard', 'E_soft', 'theta'):
        if not isinstance((D.get('genes') or {}).get(k), (int, float)): sys.exit(f'design.json: genes.{k} missing')
    recipe = [d for _, d in HEIGHTS]; hs = D.get('heights_mm') or recipe; off = [float(h) for h in hs] != recipe
    if off and not D.get('heights_reason'): sys.exit(f'design.json: heights_mm {hs} differ from the recipe {recipe} (PI 2026-11-18 item G1); give "heights_reason" if this is a test and not a round-2 run')
    roles = {d: r for r, d in HEIGHTS}; ids = D.get('case_ids') or {}; cases = []
    for h in hs:
        h = float(h); pid = ids.get(f'{h:g}'); grad, fab = fam.split('_')
        if pid is not None and not re.match(r'^p\d{3}$', pid): sys.exit(f'design.json: case id {pid!r} must be pNNN (fric_compare.py:68 keys on the first 4 characters)')
        c = dict(height_mm=h, role=roles.get(h, 'NOT a recipe height: ' + str(D.get('heights_reason'))), pid=pid, family_mesh=mesh_rel('A', grad, fab, h))
        if pid:
            c.update(case_dir=f'{AL}/{set_name}/{pid}', params=f'{AL}/{set_name}/{pid}_params.json')
            c['cage_npz'] = c['family_mesh'] if g['kind'] == 'family' else f'{AL}/{set_name}/meshes/{pid}_grammar.npz'
        cases.append(c)
    got = [c['pid'] for c in cases if c['pid']]
    for c in cases:
        if c['pid']: check_case_id(c['pid'], D['design'], c['height_mm'], set_name, reproduce=f"{c['height_mm']:g}" in (D.get('reproduce') or {}))
    if len(set(got)) != len(got): sys.exit('design.json: one pNNN per height (two heights with the same id would be one design in the verdict chain)')
    return D, cases, off


def commands(D, cases, set_name, S):
    """the exact command lines of every stage, per case (cwd = platform repo unless stated)"""
    _, ins, _, _ = set_classes(S, set_name); ienv = {k: v for k, v in (ins.get('restart_env') or {}).items() if k != SKIP_MARK}   # the insertion step never gets SKIP_MARK (that is how h31 skips its own windows)
    env = ' '.join(f'{k}={v}' for k, v in ienv.items())
    h51k, _ = window_keys(S, set_name); win_set = set_name + 'rN'; fam = (D['geometry'].get('family') or D['geometry'].get('base_family')).split('_'); out = []
    for c in cases:
        p = c['pid'] or '<pNNN>'; cd = f'{AL}/{set_name}/{p}'; b = []
        if not os.path.exists(os.path.join(P, c['family_mesh'])):
            b.append(f"python scripts/3_cage_case/h12_cage_mesh.py {ins['fsu']} {S['common']['frame']} A {c['height_mm']:.3f} {fam[0]} {fam[1]} {c['family_mesh']}    # mesh not in the cache (h22_active_learning.py:85-86)")
        if D['geometry']['kind'] == 'compiled':
            b.append(f"python ../biocage-evo/ops/geom_compile.py {AL}/{set_name}/{p}_grammar_spec.json {AL}/{set_name}/meshes/{p}_grammar.npz {AL}/{set_name}/{p}_grammar_report.json    # spec = the design's spec with base_mesh {c['family_mesh']}")
        b += [f'python scripts/3_cage_case/h14_build_case.py {cd}_params.json {cd}    # params written by this runner: compose()',
              f'python -c "import sys; sys.path.insert(0, \'scripts/8_audit\'); import h59_design_field_check as h; print(h.one(\'{cd}\'))"    # R17 on this deck (the h59 command line scans only its fixed SETS)',
              f'python scripts/5_compute/h24_preflight.py {cd}']
        job = f'{env} BIOCAGE_FEBIO=$PWD/{FEBIO_FRIC} python scripts/5_compute/h18_run_gpu_case.py {{GPU}} {cd} {CORES}'
        launch = dict(resources=dict(gpus=1, cpu_threads=CORES, gpu_memory_free_MiB=GPU_NEED_MIB, host_ram='not declared (project lanes, U3)', febio=FEBIO_FRIC, env=ienv or None),
                      lane_form=[f'bash scripts/5_compute/wait_quota.sh {CORES}', job.replace('{GPU}', '<GPU>')],
                      gpusched_form_NOT_USED=f"gpusched add --res gpu --vram {GPU_NEED_MIB} --ram <not declared> --threads {CORES} --name {set_name}_{p}_ins --cmd '{job}' --done '<not defined>'")
        wins = ' '.join(f'{p}:{w}' for w in ins['physio_windows'])
        window = dict(resources=dict(gpus=1, workers=2, cpu_threads=2 * CORES, gpu_memory_free_MiB=2 * GPU_NEED_MIB, host_ram='not declared (project lanes, U3)'),
                      lane_form=[f"export H51_SRC={set_name} H51_DST={win_set} H51_KEYS='{h51k}'",
                                 f'python scripts/5_compute/h51_relG_fallback.py build {p}',
                                 f'python scripts/5_compute/h51_relG_fallback.py run 2 <GPU> {CORES} {wins}'])
        out.append(dict(pid=c['pid'], height_mm=c['height_mm'], build=b, launch=launch, window=window))
    readout = ['cd ../biocage-evo',
               f'python ops/fric_compare.py 3 && python ops/e07_batch.py 3 && python ops/replicate_agreement.py physio_fric5r physio_relGr pilot_mu03r pilot_mu03Gr {win_set} && \\',
               'python ops/collect_split.py 3 && python ops/mu_req_field.py && python ops/shortcut_consistency.py && python ops/obs01_batch.py 2',
               'cd ../biocage_simulation_test_oct2026 && python scripts/8_audit/h59_design_field_check.py && python scripts/8_audit/h37_qa_check.py']
    return out, readout, win_set


def plan(D, cases, off, set_name, S, show=True):
    cmds, readout, win_set = commands(D, cases, set_name, S); g = D['geometry']; L = []; a = L.append
    a(f"NEW-DESIGN RUNNER PLAN (dry run: nothing is built or launched by `plan`)   {time.strftime('%Y-%m-%d %H:%M')}")
    a(f"design    {D['design']}   source: {D.get('source', 'not given')}")
    a(f"geometry  {g['kind']}: " + (f"design-A family {g['family']}" if g['kind'] == 'family' else f"Design-Grammar spec {g.get('spec')} on the lattice of family {g.get('base_family')}") +
      f"; genes E_hard {D['genes']['E_hard']} MPa, E_soft {D['genes']['E_soft']} MPa, theta {D['genes']['theta']}")
    if g['kind'] == 'compiled': a('          launch gate: h24_preflight.py grammar_mesh_current() builds the family mesh with the current h12, compiles the stored specification again with the current geom_compile.py and compares the arrays (2026-12-23)')
    a(f"heights   " + '; '.join(f"{c['height_mm']:g} mm = {c['role']}" for c in cases) + ('   [NOT the G1 recipe]' if off else '   [PI 2026-11-18 item G1, PI_PENDING_DECISIONS.md:47]'))
    ni, ins_c, nw, win_c = set_classes(S, set_name); skip = SKIP_MARK in (ins_c.get('restart_env') or {})
    same = lambda n, base: '' if n == base else f' = {base}' + (f' + the name {SKIP_MARK} in restart_env' if skip else '')
    a(f"sets      insertion set {AL}/{set_name}/ (class content = {ni}{same(ni, INSERTION_CLASS)}: process G, PI 2026-11-22 item 16(a); mu {ins_c['mu']}, PI 2026-11-20 decision 9)")
    a(f"          window set    {AL}/{win_set}/ (class content = {nw}{same(nw, WINDOW_CLASS)}: + route E, full Newton, PI 2026-11-22 item 12)   names: PI 2026-12-11 U1 for round 2 (pilot_mu03_r2G / pilot_mu03_r2GrN)")
    reg = [s for s in (f'{AL}/{set_name}/', f'{AL}/{win_set}/') if s not in S['classes']]
    if reg: a(f"          NOT REGISTERED in human_study/current_settings.json: {reg} -> h24 FAILS on every case of these sets until they are registered (gate file; round 2 is registered, U1)")
    a('cases')
    for c in cases:
        a(f"  {c['pid'] or '<pNNN from case_ids.json (U2)>'}  d {c['height_mm']:g} mm  case dir {c.get('case_dir', '-')}  mesh {c.get('cage_npz', c['family_mesh'])}" + ('' if os.path.exists(os.path.join(P, c['family_mesh'])) else '   [family mesh NOT in the cache: h12 first, --make-mesh, U9]'))
    a(''); a('1 BUILD (CPU, no FEBio; `h63 build` runs exactly these and writes the report)')
    for c in cmds:
        a(f"  # {c['pid']}  d {c['height_mm']:g} mm"); [a('  ' + x) for x in c['build']]
    a(''); a(f'2 LAUNCH insertion, process G (NOT run by this script; `h63 launch` is a stub)   per case: 1 GPU with >= {GPU_NEED_MIB} MiB free (h19_scheduler.py:22) and < 60 % memory used (h50_relG_batch.py:78), {CORES} CPU threads (relG_drive.py:19), account quota {QUOTA} cores; host RAM UNDECIDED (U3)')
    a(f'  after the insertion h18 -> h31 stops (windows_skipped.json): the class names {SKIP_MARK} in restart_env and the lane does not export it (PI 2026-12-23, pending item 89 (b))' if skip else
      f'  after the insertion h18 -> h31 also runs the two joint-driven windows in the same run dir (U5)')
    for c in cmds:
        a(f"  # {c['pid']}  lane form (pilot_mu03/drive_mu03r_e.sh:12-14)"); [a('  ' + x) for x in c['launch']['lane_form']]
        a(f"  # {c['pid']}  gpusched form: NOT USED (PI 2026-12-11 U3: project lanes). h18 sets CUDA_VISIBLE_DEVICES itself from its first argument (h18_run_gpu_case.py:34)")
    a(''); a(f'3 WINDOWS flexion + extension, route E + full Newton + mu {win_c["mu"]}, from the finished insertion checkpoint (h51 generic mode -> h47 build + run; keys mu03rN_lane.sh:7, call form pilot_mu03/drive_mu03r_e.sh:21-22)')
    a(f'  per case: 2 workers x {CORES} threads on 1 GPU; h51 holds a window until its own gate passes (threads <= {QUOTA}, GPU < 60 % memory: h51_relG_fallback.py:115); a window that stops is not a verdict (U6)')
    for c in cmds:
        a(f"  # {c['pid']}"); [a('  ' + x) for x in c['window']['lane_form']]
    a(''); a('4 READ-OUTS (order of pilot_mu03/finish_e.sh:9-10; they see the new sets ONLY after the edits of section 5)'); [a('  ' + x) for x in readout]
    a('  usage limit R13 applies to every read-out: the flexion read-out is 0.02-0.05 mm lower under process G, extension equal (DECISIONS.md:2651)')
    a(''); a(f'5 WHAT THE VERDICT CHAIN NEEDS for INS = {set_name}, WIN = {win_set} (fixed lists; this runner edits none of them)')
    for f, t in CHAIN: a(f'  {f}: {t}')
    a(''); a('6 DECIDED (PI 2026-12-11, pending item 43)')
    for k, t in DECIDED: a(f'  {k}: {t}')
    a('7 UNDECIDED (the records do not determine these; the runner does not choose)')
    for k, t in UNDECIDED: a(f'  {k}: {t}')
    if show: print('\n'.join(L))
    return L, cmds, readout


def classify(errors, h37_lines):
    """h24 errors that come ONLY from the missing settings class of the set (h24_preflight.py:105-111 setting items, :116-117 stray
    process keys, :140-141 h37 R7) versus everything else. A class-registration error is still a FAIL of the gate."""
    r7_only = bool(h37_lines) and all(l.startswith(('PASS', 'WARN')) or (l.startswith('FAIL R7-pilot-keys') and 'settings/h14: [];' in l) for l in h37_lines)
    cls, other = [], []
    for e in errors:
        ok = e.startswith('setting ') or e.startswith('pilot / process option(s)') or (e.startswith('h37 QA launch gate:') and r7_only)
        (cls if ok else other).append(e)
    return cls, other


def build(D, cases, off, set_name, S, slim, make_mesh, design_path):
    if any(not c['pid'] for c in cases): sys.exit('build needs case_ids for every height in design.json (U2: ids come from ../biocage-evo/results/round2/case_ids.json, ops/alloc_case_ids.py; this runner does not allocate pNNN)')
    sd = os.path.join(P, AL, set_name)
    if os.path.isdir(sd) and not os.path.exists(os.path.join(sd, OWNER_MARK)) and glob.glob(os.path.join(sd, 'p[0-9][0-9][0-9]*')):
        sys.exit(f'{rel(sd)} holds cases and was not created by this runner ({OWNER_MARK} missing): refused')
    sys.path[:0] = [os.path.join(P, 'scripts/5_compute'), os.path.join(P, 'scripts/8_audit')]
    import h24_preflight, h59_design_field_check as h59
    # h24 runs the one-hex FEBio test (cube_ok, h24_preflight.py:54) unless its cache matches the installed library: this runner never starts FEBio
    try: cube = json.load(open(h24_preflight.CUBE_CACHE))
    except (OSError, ValueError): cube = {}
    if cube.get('lib') != sha(h24_preflight.LIB): sys.exit('h24 one-hex cache (human_study/.preflight_febio_cube.json) does not match the installed FEBio library: h24 would start FEBio; refused (run h24 on any production case first)')
    tmpl, ref = template(S); st = composer_selftest(S, tmpl, ref)
    if st['differing']: sys.exit(f'composer self-test FAILED: {st["differing"][:3]} (compose() no longer reproduces the params files of {INSERTION_CLASS})')
    for c in cases:
        cd = os.path.join(P, c['case_dir'])
        if glob.glob(cd + '_gpu*') or glob.glob(os.path.join(cd, 'started_at*')) or glob.glob(os.path.join(cd, '*.dmp')) or glob.glob(os.path.join(cd, '*.log')): sys.exit(f'{c["case_dir"]} has run files: refused')
    os.makedirs(sd, exist_ok=True)
    if not os.path.exists(os.path.join(sd, OWNER_MARK)): json.dump(dict(created=time.strftime('%Y-%m-%d %H:%M'), by='h63_new_design_runner.py', level='DRY RUN: built decks only, nothing launched; not a verdict source'), open(os.path.join(sd, OWNER_MARK), 'w'), indent=1)
    L, cmds, readout = plan(D, cases, off, set_name, S, show=False); g = D['geometry']; t00 = time.time(); ni, ins_c, nw, _ = set_classes(S, set_name)
    rep = dict(runner='scripts/5_compute/h63_new_design_runner.py', level='DRY RUN - built and checked only; FEBio not started, no GPU used', time=time.strftime('%Y-%m-%d %H:%M'), design=D, design_file=rel(design_path),
               set=f'{AL}/{set_name}', recipe=dict(heights_mm=[d for _, d in HEIGHTS], heights_are_recipe=not off, insertion_class=ni, window_class=nw, base_classes=[INSERTION_CLASS, WINDOW_CLASS],
                                                   insertion_class_content=ins_c, window_keys=window_keys(S, set_name)[1], template_keys=tmpl),
               gate_files_sha256={rel(f): sha(f) for f in (H12, H14, H30, SETTINGS, h24_preflight.LIB, h24_preflight.__file__, H37, h59.__file__)}, composer_selftest=st, slim=slim, cases=[])
    for c in cases:
        r = dict(pid=c['pid'], height_mm=c['height_mm'], role=c['role'], case_dir=c['case_dir'], params=c['params'], cage_npz=c['cage_npz']); rep['cases'].append(r); cd = os.path.join(P, c['case_dir']); t0 = time.time()
        print(time.strftime('%H:%M:%S'), c['pid'], f"d {c['height_mm']:g} mm", flush=True)
        # -- geometry
        fm = os.path.join(P, c['family_mesh'])
        if not os.path.exists(fm):
            if not make_mesh: r['stopped'] = f'family mesh {c["family_mesh"]} is not in the cache; rerun with --make-mesh (writes into the shared cache, U9)'; continue
            fam = (g.get('family') or g.get('base_family')).split('_')
            q = subprocess.run(['python', H12, S['classes'][INSERTION_CLASS]['fsu'], S['common']['frame'], 'A', f"{c['height_mm']:.3f}", fam[0], fam[1], fm], cwd=P, capture_output=True, text=True)   # h22_active_learning.py:85-86
            if q.returncode: r['stopped'] = 'h12 failed: ' + q.stderr.strip()[-300:]; continue
        if g['kind'] == 'compiled':
            spec = json.load(open(g['spec'] if os.path.isabs(g['spec']) else os.path.join(P, g['spec']))); spec['base_mesh'] = c['family_mesh']      # "any design-A h12 mesh at the wanted d" (geom_compile.py docstring)
            sp = os.path.join(sd, c['pid'] + '_grammar_spec.json'); json.dump(spec, open(sp, 'w'), indent=1); os.makedirs(os.path.join(sd, 'meshes'), exist_ok=True)
            q = subprocess.run([sys.executable, GEOM_COMPILE, sp, os.path.join(P, c['cage_npz']), os.path.join(sd, c['pid'] + '_grammar_report.json')], cwd=EV, capture_output=True, text=True)
            r['compile'] = dict(returncode=q.returncode, stdout=q.stdout.strip()[-600:], stderr=q.stderr.strip()[-300:], spec=rel(sp))
            if q.returncode: r['stopped'] = 'geom_compile refused the specification (exit %d)' % q.returncode; continue
        # -- params + deck (h14 as a subprocess from the repo root, as h50_relG_batch.py:58 and pilot_mu03/build_e.py:15)
        prm = compose(S, tmpl, c['cage_npz'], c['height_mm'], D['genes'], cls=ins_c); json.dump(prm, open(os.path.join(P, c['params']), 'w'), indent=1)
        q = subprocess.run([sys.executable, H14, c['params'], c['case_dir']], cwd=P, capture_output=True, text=True); r['h14'] = dict(returncode=q.returncode, seconds=round(time.time() - t0, 1))
        if q.returncode: r['h14']['stderr'] = q.stderr.strip()[-600:]; r['stopped'] = 'h14 failed'; continue
        r['sha256'] = {os.path.relpath(f, cd): sha(f) for f in [os.path.join(cd, 'case.feb')] + sorted(glob.glob(os.path.join(cd, 'w_*', '*.feb')))}
        r['sha256']['params'] = sha(os.path.join(P, c['params'])); r['sha256']['cage_npz'] = sha(os.path.join(P, c['cage_npz'])); r['sha256']['cage_elems.npz'] = sha(os.path.join(cd, 'cage_elems.npz'))
        # -- reproduction of a recorded launch (acceptance test of the build path)
        rp = (D.get('reproduce') or {}).get(f"{c['height_mm']:g}")
        if rp:
            old = json.load(open(os.path.join(P, rp['params']))); rd = os.path.join(P, rp['run_dir']); rec = open(os.path.join(rd, 'launched_feb.sha256')).read().strip()
            x = dict(params_file=rp['params'], run_dir=rp['run_dir'], params_identical=(prm == old), params_differing_keys=sorted(k for k in set(prm) | set(old) if prm.get(k) != old.get(k)),
                     recorded_launched_feb_sha256=rec, rebuilt_case_feb_sha256=r['sha256']['case.feb'], deck_identical=(rec == r['sha256']['case.feb']), windows={})
            for k, v in r['sha256'].items():
                if k.startswith('w_'): o = os.path.join(rd, k); x['windows'][k] = dict(rebuilt=v, run_dir=sha(o) if os.path.exists(o) else None, identical=os.path.exists(o) and sha(o) == v)
            r['reproduce'] = x
        # -- R17: every cage element's material block = the design field (h59 one(), the function behind the stored audit)
        t1 = time.time(); r['r17'] = h59.one(cd); r['r17']['pass'] = not r['r17'].get('problem'); r['r17']['seconds'] = round(time.time() - t1, 1)
        # -- h24 launch gate on the built case dir, and the h37 launch gate once more by itself (h24 keeps only the last 400 characters of it)
        t1 = time.time(); chk = h24_preflight.check(cd)
        q = subprocess.run([sys.executable, H37, 'launch', cd], cwd=P, capture_output=True, text=True); h37 = [l for l in q.stdout.splitlines() if l[:4] in ('PASS', 'FAIL', 'WARN', 'SKIP')]
        cls, other = classify(chk['errors'], h37)
        r['h24'] = dict(ok=chk['ok'], errors=chk['errors'], warnings=chk['warnings'], checked=chk['checked'], errors_from_missing_settings_class=cls, errors_other=other,
                        h37_launch=dict(returncode=q.returncode, lines=h37), seconds=round(time.time() - t1, 1))
        if slim:
            gone = [f for f in glob.glob(os.path.join(cd, 'w_*', 'case.feb'))]; [os.remove(f) for f in gone]
            r['slim'] = dict(deleted=[os.path.relpath(f, cd) for f in gone], note='hashes above were taken before; this case dir is NOT launchable (rebuild without --slim)')
            open(os.path.join(cd, 'NOT_LAUNCHABLE_slim_dry_run'), 'w').write('w_*/case.feb deleted by h63 --slim after hashing; rebuild before any launch\n')
        r['seconds'] = round(time.time() - t0, 1)
    done = [r for r in rep['cases'] if 'h24' in r]
    rep['summary'] = dict(n_cases=len(rep['cases']), n_built=len(done), stopped={r['pid']: r['stopped'] for r in rep['cases'] if r.get('stopped')},
                          r17_pass=[r['pid'] for r in done if r['r17']['pass']], r17_fail={r['pid']: r['r17'].get('problem') for r in done if not r['r17']['pass']},
                          h24_pass=[r['pid'] for r in done if r['h24']['ok']], h24_fail={r['pid']: r['h24']['errors'] for r in done if not r['h24']['ok']},
                          h24_fail_only_missing_settings_class=[r['pid'] for r in done if not r['h24']['ok'] and not r['h24']['errors_other']],
                          reproduction={r['pid']: dict(params_identical=r['reproduce']['params_identical'], deck_identical=r['reproduce']['deck_identical']) for r in done if r.get('reproduce')},
                          ready_to_launch=bool(done) and len(done) == len(rep['cases']) and all(r['r17']['pass'] and r['h24']['ok'] for r in done), seconds=round(time.time() - t00, 1))
    rep.update(commands=dict(cases=cmds, readout=readout), chain_requirements=[dict(file=f, needs=t) for f, t in CHAIN], decided=[dict(item=k, text=t) for k, t in DECIDED], undecided=[dict(item=k, text=t) for k, t in UNDECIDED], plan=L)
    out = os.path.join(sd, D['design'] + '_runner_report.json'); json.dump(rep, open(out, 'w'), indent=1, ensure_ascii=False)
    s = rep['summary']
    for r in rep['cases']:
        if r.get('stopped'): print(f"  {r['pid']} STOPPED: {r['stopped']}"); continue
        print(f"  {r['pid']} d {r['height_mm']:g}  case.feb {r['sha256']['case.feb'][:16]}  R17 {'PASS' if r['r17']['pass'] else 'FAIL ' + str(r['r17'].get('problem'))} ({r['r17'].get('n_cage_elements')} cage elements, {r['r17'].get('n_mismatch')} mismatches)"
              f"  h24 {'PASS' if r['h24']['ok'] else 'FAIL'}" + (f"  reproduction: params {'identical' if r['reproduce']['params_identical'] else 'DIFFER'}, deck {'identical' if r['reproduce']['deck_identical'] else 'DIFFERS'}" if r.get('reproduce') else ''))
        for e in r['h24']['errors']: print('      h24 error' + (' [missing settings class]' if e in r['h24']['errors_from_missing_settings_class'] else ' [OTHER]') + ': ' + e)
    print(f"report {rel(out)}   ready to launch: {s['ready_to_launch']}   ({s['seconds']:.0f} s)")
    return 0 if s['ready_to_launch'] else 1


# ---- tied screening stage (PI 2026-12-11 「43 照建議」 item 43 U4: every new design gets the tied screening first; built 2026-12-12) -------
# The first round's tied screening, reduced to its rule (DECISIONS 2026-10-26..31; h28_physio_prerun.py):
#   tied_prerun  moment-controlled run of the six motions (as al_v2/physio_v3: the compress-case params with test 'physio')
#   tied_split   rotation-controlled split run (as al_v2/physio_rot_split2: test 'physio_rot', physio_split, the six windows built by h14);
#                amplitudes = h28 rot_targets(): 1.15 x the rotation the design reached at the moment-control peak of ITS prerun, per window,
#                and the first round's per-window fallback 1.4 x median cage/intact ratio x intact where the prerun did not reach that peak;
#                retarget passes (as split3 / split4) = h28 rot_retarget() from the previous split set (--prev).
# The runner REFUSES a tied_split case whose design has no finished prerun at all (no silent use of the fallback for every window), so the
# compression gate of a new design is read on amplitudes made by the same rule as the 149 first-round designs.
TIED_STAGES = {'tied_prerun': dict(ref=AL + '/physio_v3/', extra=()),
               'tied_split': dict(ref=AL + '/physio_rot_split2/', extra=('physio_rot_rad',))}
TIED_ROUND2_SETS = {'r2_tied_prerun': 'tied_prerun', 'r2_tied_split': 'tied_split', 'r2_tied_split_b': 'tied_split', 'r2_tied_split_c': 'tied_split'}
H28 = os.path.join(P, 'scripts/6_active_learning/h28_physio_prerun.py')
TIED_CORES = 4                                               # threads per tied run (h28_physio_prerun.py one(): job cores 4)


def template_ref(S, ref_class, extra=()):
    """template() for another reference set: the per-case keys that are neither genes, settings nor `extra`; one value each or stop"""
    ref = sorted(glob.glob(os.path.join(P, ref_class, 'p[0-9][0-9][0-9]_params.json')))
    known = set(S['common']) | set(S['classes'][ref_class]) | {'cage_npz', 'd', 'E_hard', 'E_soft', 'theta'} | set(extra)
    vals = {}
    for f in ref:
        for k, v in json.load(open(f)).items():
            if k not in known: vals.setdefault(k, set()).add(json.dumps(v, sort_keys=True))
    bad = {k: sorted(v)[:3] for k, v in vals.items() if len(v) != 1}
    if not ref or bad: sys.exit(f'template keys not determined by the reference set {ref_class}: files {len(ref)}, keys with several values {bad}')
    return {k: json.loads(next(iter(v))) for k, v in sorted(vals.items())}, ref


def compose_tied(S, stage, tmpl, cage_npz, d, genes, rot=None):
    """params of one tied case = settings 'common' + the reference class + the template keys + mesh, height, genes (+ amplitudes)"""
    prm = dict(S['common']); prm.update(S['classes'][TIED_STAGES[stage]['ref']]); prm.update(tmpl)
    prm.update(cage_npz=cage_npz, d=d, E_hard=genes['E_hard'], E_soft=genes['E_soft'], theta=genes['theta'])
    if rot is not None: prm['physio_rot_rad'] = rot
    return prm


def tied_selftest(S, stage, tmpl, ref):
    """compose_tied() must give back every params file of the reference set from its own mesh name, height, genes (and amplitudes)"""
    diff = []
    for f in ref:
        old = json.load(open(f)); m = re.match(r'cage_([AB])_([a-z]+)_([a-z]+)_d[\d.]+\.npz$', os.path.basename(old['cage_npz']))
        new = compose_tied(S, stage, tmpl, mesh_rel(m.group(1), m.group(2), m.group(3), old['d']) if m else None, old['d'], old, old.get('physio_rot_rad') if stage == 'tied_split' else None)
        if new != old: diff.append(dict(file=rel(f), keys=sorted(k for k in set(new) | set(old) if new.get(k) != old.get(k))))
    return dict(reference_set=TIED_STAGES[stage]['ref'], n_files=len(ref), n_identical=len(ref) - len(diff), differing=diff)


def load_h28():
    """h28 parses sys.argv at import (its defaults are harmless); import it with an empty argument list"""
    import importlib.util
    argv = sys.argv; sys.argv = [H28]
    try:
        spec = importlib.util.spec_from_file_location('_h28_physio_prerun', H28); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    finally: sys.argv = argv
    return m


def tied_amplitudes(h28, pid, prerun_set, prev_set=None):
    """the first-round amplitude rule for one design; None + reason when the design has no finished prerun in prerun_set"""
    pre = os.path.join(P, AL, prerun_set)
    dirs = [d for d in sorted(glob.glob(os.path.join(pre, pid)) + glob.glob(os.path.join(pre, pid + '_gpu*')))
            if os.path.exists(os.path.join(d, 'C3pot.txt')) and os.path.exists(os.path.join(d, 'physio_schedule.json'))]
    if not dirs: return None, dict(refused=f'no finished prerun of {pid} in {AL}/{prerun_set} (C3pot.txt + physio_schedule.json): run the tied_prerun stage first')
    rot = h28.rot_targets(pid, v3=pre); fb = {k: 1.4 * h28.RATIO_MED[k] * h28.INTACT[k] for k in h28.INTACT}
    info = dict(prerun_dirs=[rel(d) for d in dirs], windows_on_fallback=[k for k in rot if rot[k] == fb[k]], prerun_amplitudes=dict(rot))
    if prev_set:
        rot = h28.rot_retarget(pid, os.path.join(P, AL, prev_set), rot); info['retarget_from'] = f'{AL}/{prev_set}'
    return rot, info


def build_tied(D, cases, set_name, S, stage, prerun_set, prev_set, design_path):
    if any(not c['pid'] for c in cases): sys.exit('build-tied needs case_ids for every height in design.json (U2)')
    if set_name in TIED_ROUND2_SETS and TIED_ROUND2_SETS[set_name] != stage: sys.exit(f'--set {set_name} is a {TIED_ROUND2_SETS[set_name]} set, not {stage}')
    if stage == 'tied_prerun' and prev_set: sys.exit('--prev belongs to the tied_split stage (retarget pass)')
    sd = os.path.join(P, AL, set_name)
    if os.path.isdir(sd) and not os.path.exists(os.path.join(sd, OWNER_MARK)) and glob.glob(os.path.join(sd, 'p[0-9][0-9][0-9]*')):
        sys.exit(f'{rel(sd)} holds cases and was not created by this runner ({OWNER_MARK} missing): refused')
    sys.path[:0] = [os.path.join(P, 'scripts/5_compute'), os.path.join(P, 'scripts/8_audit')]
    import h24_preflight, h59_design_field_check as h59
    try: cube = json.load(open(h24_preflight.CUBE_CACHE))
    except (OSError, ValueError): cube = {}
    if cube.get('lib') != sha(h24_preflight.LIB): sys.exit('h24 one-hex cache does not match the installed FEBio library: h24 would start FEBio; refused')
    tmpl, ref = template_ref(S, TIED_STAGES[stage]['ref'], TIED_STAGES[stage]['extra']); st = tied_selftest(S, stage, tmpl, ref)
    if st['differing']: sys.exit(f'tied composer self-test FAILED: {st["differing"][:3]}')
    h28 = load_h28() if stage == 'tied_split' else None
    for c in cases:
        cd = os.path.join(P, AL, set_name, c['pid'])
        if glob.glob(cd + '_gpu*') or glob.glob(os.path.join(cd, 'started_at*')) or glob.glob(os.path.join(cd, '*.dmp')) or glob.glob(os.path.join(cd, '*.log')): sys.exit(f'{rel(cd)} has run files: refused')
    os.makedirs(sd, exist_ok=True)
    if not os.path.exists(os.path.join(sd, OWNER_MARK)): json.dump(dict(created=time.strftime('%Y-%m-%d %H:%M'), by='h63_new_design_runner.py build-tied', stage=stage, level='built decks only, nothing launched'), open(os.path.join(sd, OWNER_MARK), 'w'), indent=1)
    t00 = time.time()
    rep = dict(runner='scripts/5_compute/h63_new_design_runner.py build-tied', stage=stage, level='built and checked only; FEBio not started', time=time.strftime('%Y-%m-%d %H:%M'), design=D, design_file=rel(design_path),
               set=f'{AL}/{set_name}', prerun_set=f'{AL}/{prerun_set}' if stage == 'tied_split' else None, prev_set=f'{AL}/{prev_set}' if prev_set else None,
               reference_class=TIED_STAGES[stage]['ref'], reference_class_content=S['classes'][TIED_STAGES[stage]['ref']], template_keys=tmpl, composer_selftest=st,
               gate_files_sha256={rel(f): sha(f) for f in (H14, SETTINGS, H28, h24_preflight.LIB, h24_preflight.__file__, H37, h59.__file__)}, cases=[])
    for c in cases:
        cdr = f"{AL}/{set_name}/{c['pid']}"; prf = f"{AL}/{set_name}/{c['pid']}_params.json"; cd = os.path.join(P, cdr); t0 = time.time()
        r = dict(pid=c['pid'], height_mm=c['height_mm'], role=c['role'], case_dir=cdr, params=prf, cage_npz=c['family_mesh']); rep['cases'].append(r)
        print(time.strftime('%H:%M:%S'), c['pid'], f"d {c['height_mm']:g} mm  {stage}", flush=True)
        if not os.path.exists(os.path.join(P, c['family_mesh'])): r['stopped'] = f"family mesh {c['family_mesh']} is not in the cache (build the frictional stage with --make-mesh, or h12)"; continue
        cage = c['family_mesh']
        if D['geometry']['kind'] == 'compiled':      # same compile step as build(): the design's specification on the family mesh of this height (2026-12-23; h24 checks it by rebuild)
            g = D['geometry']; cage = f"{AL}/{set_name}/meshes/{c['pid']}_grammar.npz"; r['cage_npz'] = cage
            spec = json.load(open(g['spec'] if os.path.isabs(g['spec']) else os.path.join(P, g['spec']))); spec['base_mesh'] = c['family_mesh']
            sp = os.path.join(sd, c['pid'] + '_grammar_spec.json'); json.dump(spec, open(sp, 'w'), indent=1); os.makedirs(os.path.join(sd, 'meshes'), exist_ok=True)
            q = subprocess.run([sys.executable, GEOM_COMPILE, sp, os.path.join(P, cage), os.path.join(sd, c['pid'] + '_grammar_report.json')], cwd=EV, capture_output=True, text=True)
            r['compile'] = dict(returncode=q.returncode, stdout=q.stdout.strip()[-600:], stderr=q.stderr.strip()[-300:], spec=rel(sp))
            if q.returncode: r['stopped'] = 'geom_compile refused the specification (exit %d)' % q.returncode; continue
        rot = None
        if stage == 'tied_split':
            rot, r['amplitudes'] = tied_amplitudes(h28, c['pid'], prerun_set, prev_set)
            if rot is None: r['stopped'] = r['amplitudes']['refused']; continue
        prm = compose_tied(S, stage, tmpl, cage, c['height_mm'], D['genes'], rot); json.dump(prm, open(os.path.join(P, prf), 'w'), indent=1)
        q = subprocess.run([sys.executable, H14, prf, cdr], cwd=P, capture_output=True, text=True); r['h14'] = dict(returncode=q.returncode, seconds=round(time.time() - t0, 1))
        if q.returncode: r['h14']['stderr'] = q.stderr.strip()[-600:]; r['stopped'] = 'h14 failed'; continue
        r['sha256'] = {os.path.relpath(f, cd): sha(f) for f in [os.path.join(cd, 'case.feb')] + sorted(glob.glob(os.path.join(cd, 'w_*', '*.feb')))}
        r['sha256']['params'] = sha(os.path.join(P, prf)); r['sha256']['cage_elems.npz'] = sha(os.path.join(cd, 'cage_elems.npz'))
        rp = (D.get('reproduce') or {}).get(f"{c['height_mm']:g}")
        if rp:
            old = json.load(open(os.path.join(P, rp['params']))); rd = os.path.join(P, rp['run_dir']); rec = open(os.path.join(rd, 'launched_feb.sha256')).read().strip()
            x = dict(params_file=rp['params'], run_dir=rp['run_dir'], params_identical=(prm == old), params_differing_keys=sorted(k for k in set(prm) | set(old) if prm.get(k) != old.get(k)),
                     recorded_launched_feb_sha256=rec, rebuilt_case_feb_sha256=r['sha256']['case.feb'], deck_identical=(rec == r['sha256']['case.feb']), windows={})
            for k, v in r['sha256'].items():
                if k.startswith('w_'): o = os.path.join(rd, k); x['windows'][k] = dict(rebuilt=v, run_dir=sha(o) if os.path.exists(o) else None, identical=os.path.exists(o) and sha(o) == v)
            r['reproduce'] = x
        t1 = time.time(); r['r17'] = h59.one(cd); r['r17']['pass'] = not r['r17'].get('problem'); r['r17']['seconds'] = round(time.time() - t1, 1)
        t1 = time.time(); chk = h24_preflight.check(cd)
        q = subprocess.run([sys.executable, H37, 'launch', cd], cwd=P, capture_output=True, text=True); h37 = [l for l in q.stdout.splitlines() if l[:4] in ('PASS', 'FAIL', 'WARN', 'SKIP')]
        cls, other = classify(chk['errors'], h37)
        r['h24'] = dict(ok=chk['ok'], errors=chk['errors'], warnings=chk['warnings'], checked=chk['checked'], errors_from_missing_settings_class=cls, errors_other=other,
                        h37_launch=dict(returncode=q.returncode, lines=h37), seconds=round(time.time() - t1, 1))
        r['launch_lane_form'] = [f'bash scripts/5_compute/wait_quota.sh {TIED_CORES}', f'python scripts/5_compute/h18_run_gpu_case.py <GPU> {cdr} {TIED_CORES}']   # U3: project lane; the default (production) FEBio binary, as the first-round h19 jobs
        r['seconds'] = round(time.time() - t0, 1)
    done = [r for r in rep['cases'] if 'h24' in r]
    rep['summary'] = dict(n_cases=len(rep['cases']), n_built=len(done), stopped={r['pid']: r['stopped'] for r in rep['cases'] if r.get('stopped')},
                          r17_pass=[r['pid'] for r in done if r['r17']['pass']], h24_pass=[r['pid'] for r in done if r['h24']['ok']],
                          h24_fail_only_missing_settings_class=[r['pid'] for r in done if not r['h24']['ok'] and not r['h24']['errors_other']],
                          reproduction={r['pid']: dict(params_identical=r['reproduce']['params_identical'], deck_identical=r['reproduce']['deck_identical'],
                                                       windows_identical=all(w['identical'] for w in r['reproduce']['windows'].values())) for r in done if r.get('reproduce')},
                          ready_to_launch=bool(done) and len(done) == len(rep['cases']) and all(r['r17']['pass'] and r['h24']['ok'] for r in done), seconds=round(time.time() - t00, 1))
    out = os.path.join(sd, f"{D['design']}_{stage}_{'_'.join(c['pid'] for c in cases)}_runner_report.json"); json.dump(rep, open(out, 'w'), indent=1, ensure_ascii=False)   # 2026-12-12: case ids in the name (two builds of one design, one height each, overwrote each other's report)
    for r in rep['cases']:
        if r.get('stopped'): print(f"  {r['pid']} STOPPED: {r['stopped']}"); continue
        rp = r.get('reproduce')
        print(f"  {r['pid']} d {r['height_mm']:g}  case.feb {r['sha256']['case.feb'][:16]}  R17 {'PASS' if r['r17']['pass'] else 'FAIL ' + str(r['r17'].get('problem'))}  h24 {'PASS' if r['h24']['ok'] else 'FAIL'}"
              + (f"  reproduction: params {'identical' if rp['params_identical'] else 'DIFFER ' + str(rp['params_differing_keys'])}, deck {'identical' if rp['deck_identical'] else 'DIFFERS'}, windows {sum(w['identical'] for w in rp['windows'].values())}/{len(rp['windows'])} identical" if rp else '')
              + (f"  fallback windows {r['amplitudes']['windows_on_fallback']}" if r.get('amplitudes') else ''))
        for e in r['h24']['errors']: print('      h24 error' + (' [missing settings class]' if e in r['h24']['errors_from_missing_settings_class'] else ' [OTHER]') + ': ' + e)
    print(f"report {rel(out)}   ready to launch: {rep['summary']['ready_to_launch']}   ({rep['summary']['seconds']:.0f} s)")
    return 0 if rep['summary']['ready_to_launch'] else 1


def launch(D, cases, off, set_name, S, stage=None, split_set='r2_tied_split', gpu=None, design_path=None):
    """PRINT ONLY (PI 2026-12-11 item 43 U3: `launch` stays a print-only command and names the lane form). 2026-12-23: it also checks that
    the cases are ready and prints the ONE command of the project lane (tmux + wait_quota.sh + h18, pending item 21): the lane program
    ../biocage-evo/ops/r2_lane.sh (one start per step, wait_quota.sh before every FEBio start) under the starter ../biocage-evo/ops/r2_start.sh
    (tmux session + placeholder in the shared scheduler, account rule of 2026-12-23). This function starts nothing.
    Ready = the set and (friction) its window set are registered settings classes; every case dir has a passing h24 preflight that is still
    current (h24_preflight.valid) and no run files. A tied_split stage has no command here: the tied lane builds and runs it after its prerun."""
    if stage == 'tied_split': sys.exit('launch --stage tied_split: the tied lane builds the split decks from the finished prerun and runs them; launch --stage tied_prerun')
    sys.path[:0] = [os.path.join(P, 'scripts/5_compute')]
    import h24_preflight
    tied = stage == 'tied_prerun'; ids = [c['pid'] for c in cases]; need = [set_name] + ([split_set] if tied else [set_name + 'rN']); problems = []
    if any(not p for p in ids): sys.exit('launch needs case_ids for every height in design.json')
    for n in need:
        if f'{AL}/{n}/' not in S['classes']: problems.append(f'settings class {AL}/{n}/ is not registered in human_study/current_settings.json')
    for p in ids:
        cd = os.path.join(P, AL, set_name, p)
        if not os.path.exists(os.path.join(cd, 'case.feb')): problems.append(f'{p}: no built deck in {AL}/{set_name} (build' + ('-tied' if tied else '') + ' first)'); continue
        if glob.glob(cd + '_gpu*') or glob.glob(os.path.join(cd, 'started_at*')): problems.append(f'{p}: has run files (one start per case)'); continue
        if not h24_preflight.valid(cd): problems.append(f'{p}: no passing, current h24 preflight (build again: the launch fingerprint files changed, or the gate failed)')
    threads = TIED_CORES if tied else CORES; sess = f"r2{'t' if tied else 'f'}_{set_name}_{ids[0]}"
    lane = (['bash', os.path.join(EV, 'ops/r2_lane.sh'), 'tied', str(gpu if gpu is not None else '<GPU>'), set_name, split_set, os.path.abspath(design_path)] if tied
            else ['bash', os.path.join(EV, 'ops/r2_lane.sh'), 'fric', str(gpu if gpu is not None else '<GPU>'), set_name]) + ids
    cmd = ['bash', os.path.join(EV, 'ops/r2_start.sh'), sess, str(threads), 'febio'] + lane
    print(f"design {D['design']}   set {AL}/{set_name}   cases {' '.join(ids)}   {'tied screening (prerun, then split)' if tied else 'insertion + windows (friction)'}   {threads} threads, 1 GPU with >= {GPU_NEED_MIB} MiB free")
    print('lane command:  ' + ' '.join(cmd)); print(f'log:           {AL}/{set_name}_r2_lanes.log')
    for x in problems: print('NOT READY: ' + x)
    print('Nothing started: this command only prints (item 43 U3).'); return 1 if problems else 3


if __name__ == '__main__':
    # STATUS 2026-12-11: accepted for the FRICTIONAL path and family geometry (rebuild of p061 reproduced the launched deck and window restart
    # files byte for byte: human_study/al_v2/dryrun_b10/accept_p061_runner_report.json; new design smoke_A passed R17 + h24 at both heights and ran:
    # human_study/al_v2/gap_1208/smoke_1211/). Lock removed after PI 2026-12-11 「43 照建議」. 2026-12-12: tied stage (U4) built and accepted
    # (human_study/al_v2/gap_1208/tied_1212/: physio_v3/p062, physio_rot_split2/p062, physio_rot_split4/p036 rebuilt identical).
    # 2026-12-23: compiled (Design-Grammar) meshes pass the launch gate by rebuild (h24 grammar_mesh_current) and are built for the tied stage too;
    # `launch` checks readiness and prints the one lane command (print only, item 43 U3). NOT covered: the 8-cycle stage, a small-step window class (U6).
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=('plan', 'build', 'build-tied', 'launch')); ap.add_argument('design'); ap.add_argument('--set', default='dryrun_b10')
    ap.add_argument('--slim', action='store_true'); ap.add_argument('--make-mesh', action='store_true')
    ap.add_argument('--stage', choices=tuple(TIED_STAGES), help='build-tied: tied_prerun or tied_split')
    ap.add_argument('--prerun', default='r2_tied_prerun', help='build-tied --stage tied_split: the set that holds the finished prerun runs')
    ap.add_argument('--prev', default=None, help='build-tied --stage tied_split: previous split set for a retarget pass (as physio_rot_split3 / split4)')
    ap.add_argument('--split', default='r2_tied_split', help='launch --stage tied_prerun: the set the tied lane builds the split decks in')
    ap.add_argument('--gpu', type=int, default=None, help='launch: the card written into the printed lane command')
    a = ap.parse_args()
    if not re.match(r'^[A-Za-z0-9_]+$', a.set): sys.exit('--set: letters, digits and _ only')
    S_ = settings(); D_, cases_, off_ = load_design(a.design, a.set)
    if a.cmd == 'plan': plan(D_, cases_, off_, a.set, S_)
    elif a.cmd == 'build': sys.exit(build(D_, cases_, off_, a.set, S_, a.slim, a.make_mesh, a.design))
    elif a.cmd == 'build-tied':
        if not a.stage: sys.exit('build-tied needs --stage tied_prerun | tied_split')
        for x in (a.prerun, a.prev or 'x'):
            if not re.match(r'^[A-Za-z0-9_]+$', x): sys.exit('--prerun / --prev: letters, digits and _ only')
        sys.exit(build_tied(D_, cases_, a.set, S_, a.stage, a.prerun, a.prev, a.design))
    else:
        if not re.match(r'^[A-Za-z0-9_]+$', a.split): sys.exit('--split: letters, digits and _ only')
        sys.exit(launch(D_, cases_, off_, a.set, S_, a.stage, a.split, a.gpu, a.design))
