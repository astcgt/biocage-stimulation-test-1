"""Properties of the decks that the case builder writes (scripts/3_cage_case/h14_build_case.py, with h30_split_windows.py for split
cases), checked on real builds from generated parameters.

Fixed errors behind these properties (DECISIONS 2026-10-22 ... 2026-10-31):
  FE-105  the notes called 'push_ant' 'cage driven posteriorly'; the label names the direction of CAGE MOTION: push_ant drives the
          posterior wall nodes +X (X anterior), push_post the anterior wall nodes -X;
  FE-121  the seating pins (+-1 mm from the footprint centre) lay in the window, i.e. on 0.03 MPa biodisc nodes: expand-mode pins
          moved to cage-wall nodes. The log adds (2026-10-22 03:45): the release in-plane hold 'cage_hold' uses the same centre
          picks and 'should be fixed in the re-run';
  FE-123  the window filler (biodisc) inverted and ended runs: with biodisc False the deck has no biodisc element, its own nodes are
          fixed and no contact surface holds a biodisc face;
  FE-128  the annulus remnant made distraction 50-100x too stiff: with annulus_remnant False its hexes and endplate ties are
          removed and the nodes left unconnected are fixed (deck part of the row; the force check needs a solver run);
  FE-145  the physio moment curves lacked the window-start zero (ts, 0): every moment ramped from t 3.5 (combined loading);
  FE-150  the follower and window steps were solved with a symmetric stiffness (rigid joint and frictional contact need 0);
  FE-156  the restart LoadData redefinition of a window's rotation curve did not act (FEBio addresses curves by index): every window
          curve sits at t 3.5-4.0-4.5 in the insertion deck itself and restart.feb has no LoadData.
Decided behaviour that differs from the ledger wording:
  FE-150  the fix wrote symmetric_stiffness 0 in the follower and window steps only (insertion steps unchanged); every step only
          with nonsym 'all', every non-insertion step with nonsym 'test';
  FE-156  restart.feb carries LoadData for the pilot keys window_lc_redefine / window_drive_thy_rad by design: not used here;
  FE-121  pins are checked in expand mode (the fixed mode); overlap mode is the superseded mode and keeps the centre picks.

How the production code is reached
  h14 is run as a subprocess (cwd = platform root, it reads the FSU and cage meshes there) into pytest's temporary directory; it
  writes only into its output directory, and h30 (called by h14 for split cases) only into the same directory. Four parameter sets
  are generated from the production template p062 (physio_fric3) with a fixed seed and built in parallel, once per module.
  The buggy twins are the same decks with the original mistake put back in memory (small subtrees only).
"""
import copy, json, os, random, subprocess, sys, xml.etree.ElementTree as ET
import numpy as np
import pytest
from _harness import P, HS, assert_catches

H14 = os.path.join(P, 'scripts', '3_cage_case', 'h14_build_case.py')
TEMPLATE = os.path.join(HS, 'al_v2', 'physio_fric3', 'p062_params.json')
MESHES = os.path.join(HS, 'al', 'meshes')
WINS = ['flexion', 'extension', 'LB_right', 'LB_left', 'AR_left', 'AR_right']
INSERTION = ('distract', 'insert_seat', 'release')


def generated_params(seed=20261208):
    """Four builds: a production-like split rotation case, push_ant, push_post and a moment-control physio case. Mesh, materials,
    windows, amplitudes and switches are drawn; one expand build keeps the biodisc and one keeps the annulus remnant."""
    rng = random.Random(seed); base = json.load(open(TEMPLATE))
    for k in ('physio_windows', 'physio_rot_rad', 'physio_dynamic', 'physio_split', 'nonsym'): base.pop(k, None)
    meshes = sorted(f for f in os.listdir(MESHES) if f.startswith('cage_') and f.endswith('.npz') and '_HZ' not in f)
    def common():
        m = rng.choice(meshes); d = float(m.split('_d')[-1][:-4])
        return dict(base, cage_npz=os.path.relpath(os.path.join(MESHES, m), P), d=d, E_soft=round(rng.uniform(3, 30), 3), E_hard=round(rng.uniform(300, 2000), 2),
                    theta=round(rng.uniform(0.1, 0.6), 3), nonsym=rng.choice(['all', 'test', None]))
    wins = rng.sample(WINS, rng.randint(1, 4))
    # nonsym off on the split build: the 2026-10-29 lines alone must give symmetric_stiffness 0
    rot = dict(common(), nonsym=None, test='physio_rot', physio_split=True, physio_windows=wins, physio_rot_rad={w: round(rng.uniform(0.03, 0.2), 4) for w in wins},
               physio_dynamic=dict(density=1e-6, rhoi=0.0), biodisc=False, annulus_remnant=False, insert_mode='expand')
    ant = dict(common(), test='push_ant', biodisc=True, insert_mode='expand', annulus_remnant=True)
    post = dict(common(), test='push_post', biodisc=False, insert_mode=rng.choice(['expand', 'overlap']), annulus_remnant=False)
    phys = dict(common(), test='physio', biodisc=rng.choice([True, False]), insert_mode='expand', annulus_remnant=rng.choice([True, False]),
                physio_scale={w: round(rng.uniform(0.5, 1.2), 3) for w in rng.sample(WINS, 3)})
    return dict(rot=rot, push_ant=ant, push_post=post, physio=phys)


class Deck:
    """A built case: the insertion deck parsed once, the parameters, the schedule and the window restart files."""
    def __init__(self, out, prm):
        self.prm = prm; self.root = ET.parse(os.path.join(out, 'case.feb')).getroot(); g = self.root.find('Geometry')
        sch = os.path.join(out, 'physio_schedule.json'); self.sch = json.load(open(sch)) if os.path.exists(sch) else None
        self.restart = {w[2:]: ET.parse(os.path.join(out, w, 'restart.feb')).getroot() for w in sorted(os.listdir(out)) if w.startswith('w_')}
        self.xyz = {int(n.get('id')): [float(v) for v in n.text.split(',')] for n in g.find('Nodes')}
        self.blocks = {eb.get('name'): {int(v) for e in eb for v in e.text.split(',')} for eb in g.findall('Elements')}
        self.sets = {s.get('name'): [int(n.get('id')) for n in s] for s in g.findall('NodeSet')}
        self.surf = {s.get('name'): {int(v) for f in s for v in f.text.split(',')} for s in g.findall('Surface')}
        self.discrete = {int(v) for d in g.findall('DiscreteSet') for e in d for v in e.text.split(',')}
        self.offset = json.load(open(os.path.join(out, 'case.json')))['cage_node_id_offset']

    def wall(self): return set().union(*(v for k, v in self.blocks.items() if k.startswith('cage_') and 'biodisc' not in k))
    def curves(self): return {lc.get('id'): [tuple(float(x) for x in p.text.split(',')) for p in lc] for lc in self.root.find('LoadData')}


@pytest.fixture(scope='module')
def decks(tmp_path_factory):
    base = tmp_path_factory.mktemp('h14'); prms = generated_params(); procs = {}
    for k, prm in prms.items():
        pj = os.path.join(base, k + '_params.json'); json.dump(prm, open(pj, 'w'))
        procs[k] = subprocess.Popen([sys.executable, H14, pj, os.path.join(base, k)], cwd=P, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                                    env=dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1'))
    out = {}
    for k, p in procs.items():
        err = p.communicate(timeout=240)[1]
        assert p.returncode == 0, f'h14 build {k} failed: {err.decode()[-800:]}'
        out[k] = Deck(os.path.join(base, k), prms[k])
    return out


def value(pts, t):
    """Piecewise-linear load-curve value (FEBio 'linear', constant outside the points)."""
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return float(np.interp(t, xs, ys))


# ==================================================================================================================================
# FE-105: push label = direction of cage motion
# ==================================================================================================================================
def push_facts(d):
    st_ = d.root.findall('Step')[-1]; pr = st_.find('Boundary/prescribe')
    nodes = d.sets[pr.get('node_set')]; cage = [i for i in d.xyz if i >= d.offset]
    return dict(test=d.prm['test'], bc=pr.get('bc'), sign=float(pr.find('scale').text),
                set_x=float(np.mean([d.xyz[i][0] for i in nodes])), cage_x=float(np.mean([d.xyz[i][0] for i in cage])))


def prop_push_direction(f):
    if f['test'] == 'push_ant': assert f['bc'] == 'x' and f['sign'] > 0 and f['set_x'] < f['cage_x'], f'push_ant must drive the POSTERIOR wall +X (cage moves anteriorly): {f}'
    else: assert f['bc'] == 'x' and f['sign'] < 0 and f['set_x'] > f['cage_x'], f'push_post must drive the ANTERIOR wall -X (cage moves posteriorly): {f}'


@pytest.mark.fe('FE-105')
def test_push_label_names_the_direction_of_cage_motion(decks):
    facts = [push_facts(decks[k]) for k in ('push_ant', 'push_post')]
    for f in facts: prop_push_direction(f)
    for f in facts:                                  # the reading of the old notes: the label names the loaded face
        assert_catches(prop_push_direction, dict(f, sign=-f['sign'], set_x=2 * f['cage_x'] - f['set_x']))


# ==================================================================================================================================
# FE-121: expand-mode pins and the release hold act on cage-wall nodes
# ==================================================================================================================================
def prop_pins_on_wall(d, sets=('pin1', 'pin2', 'pin3')):
    if d.prm.get('insert_mode', 'overlap') != 'expand': return
    wall = d.wall(); off = {s: [i for i in d.sets[s] if i not in wall] for s in sets}
    assert not any(off.values()), f'biodisc {d.prm.get("biodisc", True)}: nodes of {sets} that belong to no cage-wall element: {off}'


@pytest.mark.fe('FE-121')
def test_seating_pins_are_cage_wall_nodes(decks):
    for d in decks.values(): prop_pins_on_wall(d)
    d = decks['push_ant']; old = copy.copy(d); old.sets = dict(d.sets, pin1=d.sets['cage_hold'][:1], pin2=d.sets['cage_hold'][1:2])   # the centre picks
    assert_catches(prop_pins_on_wall, old)


@pytest.mark.fe('FE-121')
@pytest.mark.xfail(strict=True, reason="NEW FINDING (latent: no current settings class builds expand + biodisc True): h14_build_case.py:152 "
                   "'hold = [pin1, pin2]' is taken from the centre-based picks BEFORE the expand block re-picks the pins on the wall, so with "
                   "biodisc True the release in-plane hold 'cage_hold' acts on two biodisc-only nodes (the log, 2026-10-22 03:45, said it "
                   "should be fixed in the re-run; biodisc False hides it because the bottom faces are then wall faces).")
def test_release_hold_acts_on_cage_wall_nodes(decks):
    for d in decks.values(): prop_pins_on_wall(d, ('cage_hold',))


# ==================================================================================================================================
# FE-123: no biodisc in a biodisc False deck
# ==================================================================================================================================
def fixed_sets(d):
    return {f.get('node_set') for f in d.root.findall('Boundary/fix') if set(f.get('bc').split(',')) >= {'x', 'y', 'z'}}


def prop_no_biodisc(d):
    assert not [k for k in d.blocks if 'biodisc' in k], 'biodisc element block in a biodisc False deck'
    used = set().union(*d.blocks.values()); cage = {i for i in d.xyz if i >= d.offset}
    loose = cage - used - set(d.sets.get('orphans', []))
    assert not loose and 'orphans' in fixed_sets(d), f'{len(loose)} cage nodes of no element are not fixed'
    wall = d.wall()
    for s in ('cage_top', 'cage_bot', 'cage_wall'):
        assert d.surf[s] <= wall, f'contact surface {s} holds {len(d.surf[s] - wall)} non-wall nodes'


@pytest.mark.fe('FE-123')
def test_biodisc_free_deck_has_no_biodisc_element_face_or_loose_node(decks):
    n = 0
    for d in decks.values():
        if d.prm.get('biodisc', True) is False: prop_no_biodisc(d); n += 1
    assert n >= 2
    assert_catches(prop_no_biodisc, decks['push_ant'])                 # the screening model before 2026-10-22 (biodisc kept)


# ==================================================================================================================================
# FE-128 (deck part): no annulus remnant, no endplate tie, every loose node fixed
# ==================================================================================================================================
def prop_remnant_removed(d):
    left = [k for k in d.blocks if k.startswith('disc_or_facet') and k != 'disc_or_facet_mat5']
    ties = [c.get('name') for c in d.root.iter('contact') if (c.get('name') or '').startswith('tie_disc')]
    assert not left and not ties, f'annulus remnant blocks {left} / endplate ties {ties} in an annulus_remnant False deck'
    loose = set(d.xyz) - set().union(*d.blocks.values()) - d.discrete - set(d.sets['orphans'])
    assert not loose and 'orphans' in fixed_sets(d), f'{len(loose)} nodes of no element, spring or fixed set'


@pytest.mark.fe('FE-128')
def test_remnant_free_deck_has_no_remnant_tie_or_loose_node(decks):
    n = 0
    for d in decks.values():
        if d.prm.get('annulus_remnant', True) is False: prop_remnant_removed(d); n += 1
    assert n >= 2
    assert_catches(prop_remnant_removed, decks['push_ant'])           # the surgery model before 2026-10-22 (remnant kept)


# ==================================================================================================================================
# FE-145: one moment direction at a time (moment-control physio deck)
# ==================================================================================================================================
def moment_curves(d):
    st_ = [s for s in d.root.findall('Step') if s.get('name') == 'physio'][0]; c = d.curves()
    return {f.get('bc'): c[f.get('lc')] for f in st_.findall('Boundary/rigid_body/force') if f.get('bc') in ('Rx', 'Ry', 'Rz')}


def prop_one_direction_at_a_time(curves, windows, scale):
    t_end = max(w['t1'] for w in windows)
    grid = sorted({round(3.0 + 0.025 * k, 6) for k in range(int((t_end + 0.5 - 3.0) / 0.025) + 1)} | {w[k] for w in windows for k in ('t0', 't_peak', 't1')})
    for t in grid:
        on = {dof: value(pts, t) for dof, pts in curves.items() if abs(value(pts, t)) > 1e-12}
        inside = [w for w in windows if w['t0'] < t < w['t1']]
        assert set(on) <= {w['dof'] for w in inside}, f't {t}: moments {on} outside their windows {[(w["name"], w["t0"], w["t1"]) for w in inside]}'
        assert len(on) <= 1, f't {t}: combined loading {on}'
    for w in windows:
        assert abs(value(curves[w['dof']], w['t_peak']) - w['sign'] * scale.get(w['name'], 1.0)) < 1e-9, f'{w["name"]}: peak value'


def twin_no_window_start(curves, windows):
    """The curves before 2026-10-26: the (ts, 0) point of each window was missing."""
    starts = {w['t0'] for w in windows}
    return {dof: [p for p in pts if not (p[0] in starts and p[1] == 0.0 and p[0] > 3.5)] for dof, pts in curves.items()}


@pytest.mark.fe('FE-145')
def test_physio_moment_curves_load_one_direction_at_a_time(decks):
    d = decks['physio']; cur = moment_curves(d); wins = d.sch['windows']
    prop_one_direction_at_a_time(cur, wins, d.prm.get('physio_scale', {}))
    assert_catches(prop_one_direction_at_a_time, twin_no_window_start(cur, wins), wins, d.prm.get('physio_scale', {}))


# ==================================================================================================================================
# FE-150: non-symmetric stiffness where the rigid joint and the frictional contact act
# ==================================================================================================================================
def steps_of(d):
    """(step name, step element, where) of the insertion deck and of every window restart file."""
    return [(s.get('name'), s, 'case.feb') for s in d.root.findall('Step')] + [(s.get('name'), s, 'w_' + w) for w, r in d.restart.items() for s in r.findall('Step')]


def prop_nonsym(d):
    test, ns = d.prm['test'], d.prm.get('nonsym')
    for name, s, where in steps_of(d):
        sym = s.find('Control/symmetric_stiffness'); sym = None if sym is None else sym.text
        joint = s.find("Constraints/constraint[@type='generic rigid joint']") is not None
        need = ns == 'all' or (ns == 'test' and name not in INSERTION) or (test == 'physio_rot' and (joint or name == test))
        if need: assert sym == '0', f'{where} step {name} (joint {joint}, nonsym {ns}): symmetric_stiffness {sym}'


def twin_symmetric(d):
    """The physio_rot decks before 2026-10-29: no symmetric_stiffness in any Control block (solver default: symmetric)."""
    t = copy.copy(d)
    t.restart = {w: copy.deepcopy(r) for w, r in d.restart.items()}
    for r in t.restart.values():
        for c in r.iter('Control'):
            for x in c.findall('symmetric_stiffness'): c.remove(x)
    t.prm = dict(d.prm, nonsym=None); return t


@pytest.mark.fe('FE-150')
def test_joint_and_follower_steps_use_a_nonsymmetric_stiffness(decks):
    for d in decks.values(): prop_nonsym(d)
    assert decks['rot'].restart, 'the split build has no window restarts'
    assert_catches(prop_nonsym, twin_symmetric(decks['rot']))


# ==================================================================================================================================
# FE-156: the window drive curve is in the insertion deck, restart.feb redefines nothing
# ==================================================================================================================================
def prop_split_window_drive(curves, restarts, amp):
    assert restarts, 'no window restart file'
    for w, r in restarts.items():
        assert r.find('LoadData') is None, f'w_{w}/restart.feb redefines load curves (FEBio maps them by index, not by id)'
        pr = [x for x in r.iter() if x.tag.startswith('prescribe_')]
        assert len(pr) == 1, f'w_{w}: {len(pr)} prescribed drives'
        lc = curves.get(pr[0].get('lc'))
        assert lc is not None, f'w_{w}: drive curve {pr[0].get("lc")} is not in the insertion deck'
        assert value(lc, 3.5) == 0.0 and abs(value(lc, 4.0) - 1.0) < 1e-12 and all(value(lc, 3.5 + 0.05 * k) > 0 for k in range(1, 11)), \
            f'w_{w}: drive curve {lc} does not ramp 0 -> 1 over the restart step t 3.5 -> 4.0'
        assert abs(abs(float(pr[0].text)) - amp[w]) < 1e-6, f'w_{w}: amplitude {pr[0].text}, requested {amp[w]}'


@pytest.mark.fe('FE-156')
def test_split_window_drive_acts_inside_the_restart_step(decks):
    d = decks['rot']; cur = d.curves(); amp = d.prm['physio_rot_rad']
    assert sorted(d.restart) == sorted(d.prm['physio_windows'])
    prop_split_window_drive(cur, d.restart, amp)
    # the original split build: the curve stayed at its sequential slot (t 3.5 + i ... 4.5 + i) and restart.feb redefined it
    w = sorted(d.restart)[0]; lid = next(x for x in d.restart[w].iter() if x.tag.startswith('prescribe_')).get('lc'); i = 2
    old_cur = dict(cur, **{lid: [(3.5 + i, 0.0), (4.0 + i, 1.0), (4.5 + i, 0.0)]}); old_r = dict(d.restart)
    old_r[w] = copy.deepcopy(d.restart[w]); ld = ET.Element('LoadData'); old_r[w].insert(1, ld)
    lc = ET.SubElement(ld, 'loadcurve', id=lid, type='linear')
    for t in ('3.5,0', '4.0,1', '4.5,0'): ET.SubElement(lc, 'point').text = t
    assert_catches(prop_split_window_drive, old_cur, old_r, amp)


# ==================================================================================================================================
# FE-797: a window step-size override keeps the window length (the restart step still ends at the schedule peak)
# ==================================================================================================================================
@pytest.fixture(scope='module')
def dt_deck(tmp_path_factory):
    """The generated split rotation case, built again with the pilot key window_dt (one drawn value below the source step 0.05)."""
    base = tmp_path_factory.mktemp('h14dt'); rng = random.Random(20261209)
    prm = dict(generated_params()['rot'], window_dt=rng.choice([0.005, 0.01, 0.0125, 0.025, 0.004]))
    pj = os.path.join(base, 'rotdt_params.json'); json.dump(prm, open(pj, 'w'))
    p = subprocess.run([sys.executable, H14, pj, os.path.join(base, 'rotdt')], cwd=P, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=240,
                       env=dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1'))
    assert p.returncode == 0, f'h14 build with window_dt failed: {p.stderr.decode()[-800:]}'
    return Deck(os.path.join(base, 'rotdt'), prm)


def prop_window_ends_at_the_schedule_peak(restarts, windows, dt=None):
    assert restarts, 'no window restart file'
    for w in windows:
        c = restarts[w['name']].find('Step/Control'); n = int(c.find('time_steps').text); h = float(c.find('step_size').text)
        assert abs(n * h - (w['t_peak'] - w['t0'])) < 1e-9, f"w_{w['name']}: {n} steps of {h} end at t {w['t0'] + n * h}, the schedule peak is t {w['t_peak']}"
        if dt is not None: assert h == dt and float(c.find('time_stepper/dtmax').text) == dt, f"w_{w['name']}: step {h}, requested {dt}"


def twin_step_count_kept(restarts, n_source=10):
    """The builder before 2026-12-08: the step size changes, the step count stays that of the source window."""
    out = {w: copy.deepcopy(r) for w, r in restarts.items()}
    for r in out.values(): r.find('Step/Control/time_steps').text = str(n_source)
    return out


@pytest.mark.fe('FE-797')
def test_window_step_override_keeps_the_window_length(decks, dt_deck):
    prop_window_ends_at_the_schedule_peak(decks['rot'].restart, decks['rot'].sch['windows'])                    # no override: unchanged
    prop_window_ends_at_the_schedule_peak(dt_deck.restart, dt_deck.sch['windows'], dt_deck.prm['window_dt'])
    assert_catches(prop_window_ends_at_the_schedule_peak, twin_step_count_kept(dt_deck.restart), dt_deck.sch['windows'], dt_deck.prm['window_dt'])
