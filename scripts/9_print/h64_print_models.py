"""h64: printable STL files for a bench loading test of the C3-C4 cage (2026-12-12).

Four parts, in the same file format as the printed reference Ring_With_Pores_Final.stl (binary STL, 80-byte zero header,
millimetres, one closed body, outward normals, bounding-box minimum corner at the origin). Print orientation is left to the
slicer: the cage faces are curved (supports needed) and C3 is stored bone-down (turn it block-down on the bed).
  Cage_Simple_C3C4_Contour_Final.stl   simplest cage: plain elliptical ring (no pores), d = 0 (fills the intact disc space)
  Cage_Classic_C3C4_Contour_Final.stl  classic cage: Family A contoured ring of the simulations (h12 design A outline,
                                       3 perimeters = 1.2 mm wall), d = 0.5 mm (mesh cage_A_axial_mix_d0.500 = p105 PASS, p062 pilot)
  Cage_Classic_With_Pores_C3C4_Contour_Final.stl  the classic cage with 8 side-wall pores like the reference ring
                                       (1.6 mm diameter, every 45 deg starting anterior, axis normal to the wall, at mid-height).
                                       Not simulated: the FE results of p105 / p062 are for the cage without pores.
  C3_With_Top_Block_Final.stl          C3 with its upper part embedded in a block
  C4_With_Bottom_Block_Final.stl       C4 with its lower part embedded in a block
Both cages: top face = C3 inferior endplate + d, bottom face = C4 superior endplate (same interpolation as h12, cage_geom.Endplates).
Blocks: faces normal to the disc axis Z of h04_frame; block face at the potting plane of the simulation (h08: disc top + 5 mm for C3,
disc bottom - 5 mm for C4), so the bench part that is held rigid is the part the FE model holds rigid. Relief pocket: where the
moving C3 (+ block), rotated +/-10 deg about each frame axis through the ICR (flexion-extension, lateral bending, axial rotation;
C3-C4 ROM at 1.5 N m is about 13 deg flexion + extension in this model), would bring bone within 1 mm of the other vertebra's
block, that block face is pushed back locally. Without it the C4 block top sits 1.3 mm under the C3 spinous process and would stop
extension after about 1 deg. Bone-to-bone contact (facets, spinous processes) is anatomy and is not changed.
Every part is built in the disc frame (X anterior, Y left, Z superior), then shifted to the origin; the shift is in parts.json
(frame coordinates = file coordinates + offset_mm), so the four parts can be put back together.
An STL holds shape only: the hard / soft material map of the classic design is not in the file.

usage: python scripts/9_print/h64_print_models.py [out_dir=print_models]
"""
import os, sys, json, struct
import numpy as np
import shapely.geometry as sg
import trimesh
import pymeshlab
from scipy.spatial.transform import Rotation

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'scripts', 'common'))
from cage_geom import Endplates, Frame

OUT = os.path.join(ROOT, sys.argv[1] if len(sys.argv) > 1 else 'print_models')
FSU = os.path.join(ROOT, 'human_study/fsu/C34_fsu_refined.feb'); FRAME = os.path.join(ROOT, 'human_study/frame_c3c4.json')
BONE = os.path.join(ROOT, 'human bone/stl')
LINE, N_PERIM = 0.4, 3            # h12: 0.4 mm lines; the 60 % window gives 3 perimeters (cage_A_axial_mix_d0.500 info)
WALL = N_PERIM * LINE             # 1.2 mm
D_CLASSIC = 0.5                   # p105 (PASS) and p062 (pilot) use d = 0.50 mm
PORE_D, N_PORE, PORE_SECT, PORE_CLEAR = 1.6, 8, 16, 0.6   # side pores: diameter like the reference ring (1.64 mm) = 4 lines,
                                                          # 8 pores like the reference, 16-sided, >= 0.6 mm (3 layers) of wall above and below
N_THETA, N_R = 90, 3              # ring grid: 90 angular x 3 radial nodes. Fineness matched to the reference print file (its curved
                                  # outline uses about 0.5 mm segments): outer segment 35 mm / 90 = 0.39 mm = one 0.4 mm line, 0.6 mm
                                  # across the wall; 1080 triangles. Face-to-bone error stays below 0.05 mm (360 x 7 gave 0.024 mm).
POT_MM, COVER, MARGIN = 5.0, 3.0, 3.0   # potting depth (h08), block cover above / below the bone, block margin around the bone
ROM_DEG, CLEAR_MM = 10, 1.0             # free rotation the blocks must allow (each axis, both signs, 1 deg steps) and clearance


def write_stl(path, V, F):
    """Binary STL like the reference: 80 zero bytes, count, (normal, 3 vertices, attribute 0) per facet, float32."""
    T = V[F]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True)
    rec = np.zeros(len(F), dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
    rec['n'], rec['v'] = n, T
    with open(path, 'wb') as f:
        f.write(b'\0' * 80); f.write(struct.pack('<I', len(F))); f.write(rec.tobytes())


def ray_hits(poly, c, ang):
    """Points where rays from c at angles ang cross the polygon boundary (exactly one crossing each = star-shaped)."""
    R = 100.0; out = []
    for a in ang:
        seg = sg.LineString([c, (c[0] + R * np.cos(a), c[1] + R * np.sin(a))]); h = seg.intersection(poly.exterior)
        pts = [h] if h.geom_type == 'Point' else list(getattr(h, 'geoms', []))
        assert len(pts) == 1, f'boundary not star-shaped from the centre at angle {a:.3f} ({len(pts)} crossings)'
        out.append((pts[0].x, pts[0].y))
    return np.array(out)


def ring_mesh(outer, inner, ztop, zbot):
    """Closed ring: structured (angle x radius) grid between the outer and inner outlines, lifted to the top and bottom
    surfaces; vertical walls on both outlines. Watertight by construction."""
    c = (inner.centroid.x, inner.centroid.y)
    ang = np.linspace(0, 2 * np.pi, N_THETA, endpoint=False)
    Po, Pi = ray_hits(outer, c, ang), ray_hits(inner, c, ang)
    s = np.linspace(0, 1, N_R)
    XY = (Po[:, None, :] * (1 - s)[None, :, None] + Pi[:, None, :] * s[None, :, None]).reshape(-1, 2)   # (theta, r)
    zt, zb = ztop(XY[:, 0], XY[:, 1]), zbot(XY[:, 0], XY[:, 1])
    assert np.all(zt - zb > 1.0), 'cage height below 1 mm somewhere'
    nT = len(XY); V = np.vstack([np.c_[XY, zt], np.c_[XY, zb]])
    idx = lambda i, j: (i % N_THETA) * N_R + j
    F = []
    for i in range(N_THETA):
        for j in range(N_R - 1):
            a, b, cc, d = idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)
            F += [[a, cc, b], [a, d, cc]]                               # top (outward +Z, orientation fixed below)
            F += [[a + nT, b + nT, cc + nT], [a + nT, cc + nT, d + nT]] # bottom
        for j in (0, N_R - 1):                                          # outer (j 0) and inner (j N_R-1) walls
            a, b = idx(i, j), idx(i + 1, j)
            F += [[a, b, b + nT], [a, b + nT, a + nT]]
    m = trimesh.Trimesh(V, np.array(F), process=True)
    trimesh.repair.fix_normals(m)
    assert m.is_watertight and m.is_winding_consistent and m.volume > 0 and len(m.split(only_watertight=False)) == 1
    return m


def inscribed_ellipse(poly, c, aspect, wall):
    """Largest ellipse with the footprint's bbox aspect, centred at c, inside poly (bisection on the scale)."""
    lo, hi = 0.1, 20.0
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        e = sg.Point(c).buffer(1.0, resolution=128)
        e = sg.Polygon(np.c_[c[0] + (np.array(e.exterior.xy[0]) - c[0]) * mid * aspect[0], c[1] + (np.array(e.exterior.xy[1]) - c[1]) * mid * aspect[1]])
        lo, hi = (mid, hi) if poly.contains(e) else (lo, mid)
    e = sg.Point(c).buffer(1.0, resolution=128)
    return sg.Polygon(np.c_[c[0] + (np.array(e.exterior.xy[0]) - c[0]) * lo * aspect[0], c[1] + (np.array(e.exterior.xy[1]) - c[1]) * lo * aspect[1]])


GRID = 0.5                         # block height-field grid (mm)


def add_pores(cage, fp, ztop, zbot):
    """Cut N_PORE horizontal pores through the wall. Pore k sits where the ray from the window centre at 45 k deg
    (0 = anterior, counter-clockwise = towards the left) meets the wall mid-line; its axis is the outward wall normal there and
    its centre is at mid-height. Each pore must leave PORE_CLEAR of wall above and below on both wall faces."""
    mid = fp.buffer(-WALL / 2, join_style=1).exterior; c = fp.buffer(-WALL, join_style=1).centroid
    r = PORE_D / 2; cut = []; info = []
    for k in range(N_PORE):
        a = 2 * np.pi * k / N_PORE
        p = ray_hits(sg.Polygon(mid), (c.x, c.y), [a])[0]
        sdist = mid.project(sg.Point(p)); q1, q0 = mid.interpolate(sdist + 0.2), mid.interpolate(sdist - 0.2)
        t = np.array([q1.x - q0.x, q1.y - q0.y]); t /= np.linalg.norm(t)
        n = np.array([t[1], -t[0]])
        if sg.Polygon(mid).contains(sg.Point(p + 0.1 * n)): n = -n           # outward
        zt, zb = float(ztop(p[:1], p[1:])[0]), float(zbot(p[:1], p[1:])[0]); zm = 0.5 * (zt + zb)
        # clearance on the outer and inner wall faces, around the pore circle
        phi = np.linspace(0, 2 * np.pi, 32, endpoint=False); worst = np.inf
        for side in (-WALL / 2, WALL / 2):
            xy = p + side * n + np.outer(r * np.cos(phi), t); zc = zm + r * np.sin(phi)
            worst = min(worst, float(np.min(ztop(xy[:, 0], xy[:, 1]) - zc)), float(np.min(zc - zbot(xy[:, 0], xy[:, 1]))))
        assert worst >= PORE_CLEAR, f'pore {k}: only {worst:.2f} mm of wall left above or below'
        T = np.eye(4); z = np.r_[n, 0]; x = np.r_[t, 0]; T[:3, 0], T[:3, 1], T[:3, 2] = x, np.cross(z, x), z; T[:3, 3] = [p[0], p[1], zm]
        cut.append(trimesh.creation.cylinder(radius=r, height=WALL + 2.0, sections=PORE_SECT, transform=T))
        info.append(dict(angle_deg=round(float(np.degrees(a)), 1), centre_frame_mm=[round(float(v), 3) for v in (p[0], p[1], zm)],
                         wall_height_mm=round(zt - zb, 3), min_wall_left_mm=round(worst, 3)))
    tool = trimesh.util.concatenate(cut)                       # 8 separate cylinders, none touching
    ms = pymeshlab.MeshSet(); ms.add_mesh(pymeshlab.Mesh(cage.vertices, cage.faces)); ms.add_mesh(pymeshlab.Mesh(tool.vertices, tool.faces))
    ms.generate_boolean_difference(first_mesh=0, second_mesh=1)
    m = ms.current_mesh(); out = trimesh.Trimesh(m.vertex_matrix(), m.face_matrix(), process=True); trimesh.repair.fix_normals(out)
    return out, info


def rotations():
    return [Rotation.from_euler(ax, a, degrees=True).as_matrix() for ax in 'xyz' for a in range(-ROM_DEG, ROM_DEG + 1) if a]


def bone_frame(name, F):
    b = trimesh.load(os.path.join(BONE, f'{name}.stl')); m = trimesh.Trimesh(F.to(b.vertices), b.faces, process=True)
    trimesh.repair.fix_normals(m)
    return m, np.vstack([m.vertices, trimesh.sample.sample_surface(m, 40000, seed=0)[0]])


def block_field(V, z_plane, side, P_other, other_free, inverse):
    """Block as a height field on a GRID mm grid. Flat face at z_plane, except where the other vertebra's bone (outside its own
    block), rotated through every test rotation, would come within CLEAR_MM: there the face is pushed back locally (relief).
    Returns grid x, y (nodes) and the face height per node, plus the far face height."""
    from scipy.ndimage import minimum_filter, maximum_filter
    sel = V[:, 2] >= z_plane if side == 'top' else V[:, 2] <= z_plane
    lo, hi = V[sel, :2].min(0) - MARGIN, V[sel, :2].max(0) + MARGIN
    nx, ny = int(np.ceil((hi[0] - lo[0]) / GRID)), int(np.ceil((hi[1] - lo[1]) / GRID))
    far = V[:, 2].max() + COVER if side == 'top' else V[:, 2].min() - COVER
    face = np.full((nx, ny), z_plane)
    Q = P_other[other_free]
    k = int(np.ceil(CLEAR_MM / GRID)) * 2 + 1
    for Rm in rotations():
        X = Q @ (Rm if inverse else Rm.T)             # C3 moves by Rm; C4 seen from the moving C3 block moves by Rm^T
        i, j = np.floor((X[:, 0] - lo[0]) / GRID).astype(int), np.floor((X[:, 1] - lo[1]) / GRID).astype(int)
        ok = (i >= 0) & (i < nx) & (j >= 0) & (j < ny); i, j, z = i[ok], j[ok], X[ok, 2]
        if side == 'bottom':                          # C4 block: its top must stay CLEAR_MM below the lowest swept C3 point
            zz = np.full((nx, ny), np.inf); np.minimum.at(zz, (i, j), z)
            face = np.minimum(face, minimum_filter(zz, size=k, mode='constant', cval=np.inf) - CLEAR_MM)
        else:                                         # C3 block: its bottom must stay CLEAR_MM above the highest swept C4 point
            zz = np.full((nx, ny), -np.inf); np.maximum.at(zz, (i, j), z)
            face = np.maximum(face, maximum_filter(zz, size=k, mode='constant', cval=-np.inf) + CLEAR_MM)
    return lo, nx, ny, face, far


def field_solid(lo, nx, ny, face, far):
    """Closed solid between the flat far face and the per-cell face height (node height = the more conservative neighbour)."""
    top_side = far > face.max()
    pad = np.pad(face, 1, mode='edge')
    nodes = np.stack([pad[:-1, :-1], pad[1:, :-1], pad[:-1, 1:], pad[1:, 1:]])
    zf = nodes.max(0) if top_side else nodes.min(0)  # C3 block: bottom face; C4 block: top face
    xs, ys = lo[0] + np.arange(nx + 1) * GRID, lo[1] + np.arange(ny + 1) * GRID
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    n = (nx + 1) * (ny + 1)
    V = np.vstack([np.c_[X.ravel(), Y.ravel(), zf.ravel()], np.c_[X.ravel(), Y.ravel(), np.full(n, far)]])
    idx = lambda i, j: i * (ny + 1) + j
    F = []
    for i in range(nx):
        for j in range(ny):
            a, b, c, d = idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)
            F += [[a, b, c], [a, c, d], [a + n, c + n, b + n], [a + n, d + n, c + n]]
    ring = [idx(i, 0) for i in range(nx)] + [idx(nx, j) for j in range(ny)] + [idx(i, ny) for i in range(nx, 0, -1)] + [idx(0, j) for j in range(ny, 0, -1)]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        F += [[a, b + n, b], [a, a + n, b + n]]
    m = trimesh.Trimesh(V, np.array(F), process=True); trimesh.repair.fix_normals(m)
    assert m.is_watertight and m.volume > 0
    return m, zf


def coarsen(box, tol=0.02):
    """The height-field block has a 0.5 mm grid even where it is flat. Quadric decimation merges the flat parts into large
    triangles (like the reference file's flat faces); accepted only if no surface point moves more than tol mm."""
    import pyvista as pv
    pd = pv.PolyData(box.vertices, np.c_[np.full(len(box.faces), 3), box.faces].ravel())
    for red in (0.97, 0.95, 0.9, 0.8, 0.6):
        q = pd.decimate(red, volume_preservation=True)
        m = trimesh.Trimesh(q.points, q.faces.reshape(-1, 4)[:, 1:], process=True); trimesh.repair.fix_normals(m)
        if not (m.is_watertight and m.volume > 0): continue
        P = np.vstack([box.vertices, trimesh.sample.sample_surface(box, 20000, seed=0)[0]])
        Q = np.vstack([m.vertices, trimesh.sample.sample_surface(m, 20000, seed=0)[0]])
        dev = max(np.abs(trimesh.proximity.signed_distance(m, P)).max(), np.abs(trimesh.proximity.signed_distance(box, Q)).max())
        if dev <= tol: return m
    return box


def bone_with_block(bone, field, z_plane, side):
    lo, nx, ny, face, far = field
    box, zf = field_solid(lo, nx, ny, face, far)
    box = coarsen(box)
    ms = pymeshlab.MeshSet()
    ms.add_mesh(pymeshlab.Mesh(bone.vertices, bone.faces)); ms.add_mesh(pymeshlab.Mesh(box.vertices, box.faces))
    ms.generate_boolean_union(first_mesh=0, second_mesh=1)
    m = ms.current_mesh(); u = trimesh.Trimesh(m.vertex_matrix(), m.face_matrix(), process=True)
    trimesh.repair.fix_normals(u)
    V = bone.vertices; relief = np.abs(zf - z_plane)
    info = dict(block_bounds_frame_mm=[[round(float(v), 3) for v in (lo[0], lo[1], min(far, z_plane))],
                                       [round(float(v), 3) for v in (lo[0] + nx * GRID, lo[1] + ny * GRID, max(far, z_plane))]],
                block_size_mm=[round(nx * GRID, 2), round(ny * GRID, 2), round(abs(far - z_plane), 2)],
                bone_z_range_frame_mm=[round(float(V[:, 2].min()), 3), round(float(V[:, 2].max()), 3)],
                embedded_height_frac=round(float((V[:, 2].max() - z_plane) / np.ptp(V[:, 2]) if side == 'top' else (z_plane - V[:, 2].min()) / np.ptp(V[:, 2])), 3),
                relief_pocket=dict(area_mm2=round(float((relief > 1e-6).sum() * GRID * GRID), 1), max_depth_mm=round(float(relief.max()), 2),
                                   rule=f'face pushed back where the other vertebra, rotated +/-{ROM_DEG} deg about each frame axis through the ICR, comes within {CLEAR_MM} mm'))
    return u, info


def check_clearance(c3b, c4b, d3, d4, P3, P4, free3, free4):
    """Independent check on the finished block solids: minimum distance from the other bone, over all test rotations."""
    from trimesh.proximity import signed_distance
    worst = {}
    for nm, blk, P, inv in (('C4 block vs moving C3', d4, P3[free3], False), ('C3 block vs C4', d3, P4[free4], True)):
        sub = P[::4]; best = np.inf
        for Rm in rotations():
            X = sub @ (Rm if inv else Rm.T)
            near = np.all((X >= blk.bounds[0] - 3) & (X <= blk.bounds[1] + 3), 1)
            if near.any(): best = min(best, float(-signed_distance(blk, X[near]).max()))
        worst[nm] = round(best, 3)
    return worst


def main():
    os.makedirs(OUT, exist_ok=True)
    F = Frame(FRAME); ep = Endplates(FSU, FRAME)
    fp = ep.footprint                                   # disc outline inset 1 mm (S1)
    parts = {}

    # --- classic cage: h12 design A outline (footprint, window = footprint - 3 perimeters), top C3 + d, bottom C4
    win = fp.buffer(-WALL, join_style=1)
    classic = ring_mesh(fp, win, lambda x, y: ep.z_top(x, y) + D_CLASSIC, ep.z_bot)
    pored, pores = add_pores(classic, fp, lambda x, y: ep.z_top(x, y) + D_CLASSIC, ep.z_bot)
    # --- simple cage: largest ellipse (footprint bbox aspect) inside the footprint, uniform 1.2 mm wall, d = 0
    bx = fp.bounds; c = (fp.centroid.x, fp.centroid.y)
    ell = inscribed_ellipse(fp, c, ((bx[2] - bx[0]) / 2, (bx[3] - bx[1]) / 2), WALL)
    simple = ring_mesh(ell, ell.buffer(-WALL, join_style=1), lambda x, y: ep.z_top(x, y), ep.z_bot)

    # --- bones + blocks at the simulation's potting planes (h08: disc nodes' z max + 5 / z min - 5)
    disc = trimesh.load(os.path.join(BONE, 'C3C4_disc.stl')); dz = F.to(disc.vertices)[:, 2]
    zc3, zc4 = dz.max() + POT_MM, dz.min() - POT_MM
    (b3, P3), (b4, P4) = bone_frame('C3', F), bone_frame('C4', F)
    free3, free4 = P3[:, 2] < zc3, P4[:, 2] > zc4          # bone outside its own block slab
    f3 = block_field(b3.vertices, zc3, 'top', P4, free4, True)
    f4 = block_field(b4.vertices, zc4, 'bottom', P3, free3, False)
    c3b, i3 = bone_with_block(b3, f3, zc3, 'top')
    c4b, i4 = bone_with_block(b4, f4, zc4, 'bottom')
    d3, d4 = field_solid(*f3)[0], field_solid(*f4)[0]
    clear = dict(rom_checked_deg=ROM_DEG, required_clearance_mm=CLEAR_MM,
                 min_distance_bone_to_other_block_mm=check_clearance(c3b, c4b, d3, d4, P3, P4, free3, free4))
    assert min(clear['min_distance_bone_to_other_block_mm'].values()) >= CLEAR_MM - 0.3, clear

    items = [('Cage_Simple_C3C4_Contour_Final.stl', simple, dict(kind='cage', d_mm=0.0, outline='ellipse inscribed in the footprint',
                                                                       ellipse_axes_mm=[round(ell.bounds[2] - ell.bounds[0], 3), round(ell.bounds[3] - ell.bounds[1], 3)])),
             ('Cage_Classic_C3C4_Contour_Final.stl', classic, dict(kind='cage', d_mm=D_CLASSIC, outline='h12 design A footprint (disc outline inset 1 mm)',
                                                                         source_mesh='human_study/al/meshes/cage_A_axial_mix_d0.500.npz', designs=['p105 PASS', 'p062 pilot (grey)'])),
             ('Cage_Classic_With_Pores_C3C4_Contour_Final.stl', pored, dict(kind='cage', d_mm=D_CLASSIC, outline='as the classic cage',
                                                                                    pores=dict(diameter_mm=PORE_D, sides=PORE_SECT, n=N_PORE, each=pores),
                                                                                    genus=int(round(1 - pored.euler_number / 2)), simulated=False)),
             ('C3_With_Top_Block_Final.stl', c3b, dict(kind='bone+block', potting_plane_frame_z_mm=round(float(zc3), 3), **i3)),
             ('C4_With_Bottom_Block_Final.stl', c4b, dict(kind='bone+block', potting_plane_frame_z_mm=round(float(zc4), 3), **i4))]
    for fn, m, meta in items:
        assert m.is_watertight and m.is_winding_consistent and m.volume > 0, fn
        nb = len(m.split(only_watertight=False)); assert nb == 1, f'{fn}: {nb} bodies'
        off = m.bounds[0].copy(); V = m.vertices - off
        write_stl(os.path.join(OUT, fn), V, m.faces)
        parts[fn] = dict(offset_mm=[round(float(v), 6) for v in off], extents_mm=[round(float(v), 3) for v in m.extents],
                         volume_mm3=round(float(m.volume), 2), n_triangles=int(len(m.faces)), watertight=True, bodies=1, **meta)
    parts['_frame'] = dict(axes='X anterior, Y left, Z superior (disc normal), origin = C3-C4 ICR (human_study/frame_c3c4.json)',
                           block_clearance=clear,
                           assemble='frame coordinates = file coordinates + offset_mm; for a cage with d > 0 lift C3 by d along Z',
                           wall_mm=WALL, footprint_area_mm2=round(fp.area, 2), window_area_frac_classic=round(win.area / fp.area, 3),
                           sources=dict(endplates='human_study/fsu/C34_fsu_refined.feb (disc nodes shared with C3 / C4)', bones='human bone/stl/C3.stl, C4.stl (Herron 2020 26yoF)'))
    json.dump(parts, open(os.path.join(OUT, 'parts.json'), 'w'), indent=1)
    print(json.dumps({k: {q: v[q] for q in ('extents_mm', 'volume_mm3', 'n_triangles')} for k, v in parts.items() if not k.startswith('_')}, indent=1))


if __name__ == '__main__':
    main()
