"""h65: numerical check that the printed cages follow the C3 / C4 endplate contour, plus figures and an interactive 3D page.

Independent of how h64 built the faces: h64 lifts the faces from the finite-element endplate nodes (cage_geom.Endplates,
Delaunay interpolation in the disc plane). Here the EXPORTED STL files are read back, put into the disc frame with the
offsets in parts.json, and every cage face is compared with the EXPORTED bone + block STLs (Herron surface triangles).
C3 is lifted by the cage's d along the disc axis Z (the distracted position the cage is built for).

Per cage and face (top = against C3, bottom = against C4), on ~20 000 area-weighted points of the face:
  vertical gap  = distance along Z from the cage face to the bone surface (+ = open gap, - = cage inside the bone)
  normal gap    = signed closest-point distance to the bone mesh (+ = outside the bone, - = inside)
Whole cage: volume of cage AND bone (boolean intersection, side walls included); should be ~0.
Negative control (not exported): the classic outline with FLAT faces (least-squares planes moved to touch the endplates,
as h12 design B); it shows that the same check reports large gaps when a face does not follow the contour.
Yardstick: print layer 0.2 mm and line width 0.4 mm (h12); a gap below half a layer (0.1 mm) cannot be printed anyway.

usage: python scripts/9_print/h65_print_contour_check.py [dir=print_models]
outputs in <dir>/validation/: contour_check.json, contour_check.csv, contour_check.md, gap_maps.png/.svg, gap_hist.png,
viewer_cdn.html,
and <dir>/C3C4_Cage_Contour_3D.html (interactive 3D viewer, three.js inlined, opens offline).
"""
import os, sys, json
import numpy as np
import trimesh, pymeshlab
import shapely.geometry as sg
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(ROOT, 'scripts', 'common'), os.path.dirname(os.path.abspath(__file__))]
DIR = os.path.join(ROOT, sys.argv[1] if len(sys.argv) > 1 else 'print_models'); VAL = os.path.join(DIR, 'validation')
N_SAMPLE, SEED = 20000, 0
LAYER, LINE = 0.2, 0.4
BLUE, RED, MID = '#257de0', '#ec4647', '#efefef'    # diverging pair (gap / penetration), neutral grey midpoint
INK, INK2 = '#191919', '#666666'
DIV = LinearSegmentedColormap.from_list('gap', [RED, MID, BLUE])
REF = os.path.join(ROOT, 'print_models', 'Ring_With_Pores_Final.stl')      # printed reference ring (flat faces), compared with the contoured cages
KEYS = ['simple', 'classic', 'classic_pores', 'reference', 'flat_control']     # every figure, table and page lists the parts in this order
NAME = {'simple': 'Simple cage', 'classic': 'Classic cage', 'classic_pores': 'Classic cage, side pores', 'reference': 'Reference ring (flat)', 'flat_control': 'Flat-face control'}
COL = {'simple': '#257de0', 'classic': '#0aa58a', 'classic_pores': '#e07a10', 'reference': '#7b5cd6', 'flat_control': '#8a8982'}
CAGES = [('simple', 'Cage_Simple_C3C4_Contour_Final.stl', 'Simple cage (ellipse ring, d 0)'),
         ('classic', 'Cage_Classic_C3C4_Contour_Final.stl', 'Classic cage (Family A ring, d 0.5 mm)'),
         ('classic_pores', 'Cage_Classic_With_Pores_C3C4_Contour_Final.stl', 'Classic cage with 8 side-wall pores (d 0.5 mm)')]


def load(fn, parts):
    m = trimesh.load(os.path.join(DIR, fn)); m.vertices += np.array(parts[fn]['offset_mm']); return m


def outer_faces(m, up):
    """Faces of the top (up) or bottom contact face: normal pointing up / down AND nothing of the part above / below them.
    The second test drops the inner surfaces of side-wall pores, which also face up or down but never touch bone."""
    sel = m.face_normals[:, 2] > 0.3 if up else m.face_normals[:, 2] < -0.3
    idx = np.nonzero(sel)[0]; d = np.array([0, 0, 1.0 if up else -1.0])
    o = m.triangles_center[idx] + 1e-3 * d
    hit = m.ray.intersects_any(o, np.tile(d, (len(idx), 1)))
    sel[idx[hit]] = False
    return sel


def face_points(m, up, rng):
    """Area-weighted points on the contact faces (outer_faces); side walls and pore walls excluded."""
    sel = outer_faces(m, up)
    sub = m.submesh([np.nonzero(sel)[0]], append=True)
    P, _ = trimesh.sample.sample_surface(sub, N_SAMPLE, seed=rng)
    return P, sub


def vertical_gap(P, bone, up):
    """Distance along Z from each point to the first bone surface (searching from 3 mm on the other side)."""
    o = P.copy(); o[:, 2] += -3.0 if up else 3.0
    dirs = np.tile([0, 0, 1.0 if up else -1.0], (len(P), 1))
    loc, ray, _ = bone.ray.intersects_location(o, dirs, multiple_hits=True)
    first = np.full(len(P), np.nan)
    t = (loc[:, 2] - o[ray, 2]) * (1 if up else -1)               # distance from the origin along the ray
    order = np.lexsort((t, ray)); ray, t = ray[order], t[order]
    u, i0 = np.unique(ray, return_index=True); first[u] = t[i0]
    return first - 3.0                                             # + gap, - penetration


def stats(g):
    g = g[np.isfinite(g)]; a = np.abs(g)
    return dict(n=int(len(g)), mean_mm=round(float(g.mean()), 4), mean_abs_mm=round(float(a.mean()), 4), p95_abs_mm=round(float(np.percentile(a, 95)), 4),
                max_gap_mm=round(float(max(g.max(), 0)), 4), max_penetration_mm=round(float(max(-g.min(), 0)), 4),
                frac_within_0p05=round(float((a <= 0.05).mean()), 4), frac_within_0p1=round(float((a <= 0.1).mean()), 4))


def intersect_volume(a, b):
    ms = pymeshlab.MeshSet(); ms.add_mesh(pymeshlab.Mesh(a.vertices, a.faces)); ms.add_mesh(pymeshlab.Mesh(b.vertices, b.faces))
    try:
        ms.generate_boolean_intersection(first_mesh=0, second_mesh=1)
        m = ms.current_mesh(); return 0.0 if m.face_number() == 0 else abs(float(trimesh.Trimesh(m.vertex_matrix(), m.face_matrix()).volume))
    except Exception as e:
        return f'boolean failed: {e}'


def flat_control(parts):
    """Classic outline, flat faces: least-squares planes of the classic faces, moved until they touch the endplates."""
    from h64_print_models import ring_mesh, WALL, D_CLASSIC, FSU, FRAME
    from cage_geom import Endplates
    ep = Endplates(FSU, FRAME); fp = ep.footprint
    g = np.array(fp.exterior.coords)[:, :2]; x, y = np.meshgrid(np.linspace(*fp.bounds[0::2], 60), np.linspace(*fp.bounds[1::2], 60))
    import shapely.vectorized as sv
    k = sv.contains(fp, x, y); A = np.c_[x[k], y[k], np.ones(k.sum())]
    zt = ep.z_top(x[k], y[k]) + D_CLASSIC; zb = ep.z_bot(x[k], y[k])
    ct = np.linalg.lstsq(A, zt, rcond=None)[0]; ct[2] -= np.max(A @ ct - zt)
    cb = np.linalg.lstsq(A, zb, rcond=None)[0]; cb[2] -= np.min(A @ cb - zb)
    return ring_mesh(fp, fp.buffer(-WALL, join_style=1), lambda X, Y: ct[0] * X + ct[1] * Y + ct[2], lambda X, Y: cb[0] * X + cb[1] * Y + cb[2])


def reference_ring(C3, C4):
    """Ring_With_Pores_Final.stl placed in the disc space as printed (rigid, real size, flat faces normal to the disc axis Z).
    Its kidney outline is read like a vertebral body: long axis left-right (frame Y), notched side posterior, rounded side
    anterior; centred on the disc outline. It is lowered onto C4 (bottom face at the highest C4 point under the ring) and C3 is
    lifted until it no longer cuts into the ring top: that lift is the distraction the ring would need."""
    import shapely.vectorized as sv
    from shapely.ops import unary_union
    from cage_geom import Endplates
    from h64_print_models import FSU, FRAME
    ol = Endplates(FSU, FRAME).outline
    m = trimesh.load(REF); c = m.bounds.mean(0)
    V = m.vertices - [c[0], c[1], m.bounds[0][2]]
    V = np.c_[-V[:, 1], V[:, 0], V[:, 2]] + [ol.centroid.x, ol.centroid.y, 0]      # 90 deg about Z (a rotation, not a mirror)
    m = trimesh.Trimesh(V, m.faces, process=True)
    sec = m.section(plane_origin=[0, 0, 0.5], plane_normal=[0, 0, 1])
    foot = unary_union([sg.Polygon(e[:, :2]) for e in sec.discrete]).buffer(0)
    foot = sg.Polygon(max(foot.geoms, key=lambda q: q.area).exterior) if foot.geom_type == 'MultiPolygon' else sg.Polygon(foot.exterior)
    ring_area = foot.area - sum(sg.Polygon(e[:, :2]).area for e in sec.discrete if sg.Polygon(e[:, :2]).area < 0.9 * foot.area)
    b = foot.bounds; g = np.mgrid[b[0]:b[2]:0.2, b[1]:b[3]:0.2].reshape(2, -1).T
    g = g[sv.contains(foot, g[:, 0], g[:, 1])]
    def first(mesh, z0, dz):
        loc, ri, _ = mesh.ray.intersects_location(np.c_[g, np.full(len(g), z0)], np.tile([0, 0, dz], (len(g), 1)), multiple_hits=False)
        z = np.full(len(g), np.nan); z[ri] = loc[:, 2]; return z
    zb = first(C4, 60.0, -1.0); z0 = np.nanmax(zb)
    m.vertices[:, 2] += z0
    zt = first(C3, -60.0, 1.0); lift = max(0.0, float(np.nanmax(z0 + m.extents[2] - zt)))
    info = dict(source='Ring_With_Pores_Final.stl', size_mm=[round(float(v), 2) for v in m.extents],
                orientation='long axis left-right, notched side posterior, centred on the disc outline',
                outline_area_mm2=round(foot.area, 1), disc_outline_area_mm2=round(ol.area, 1),
                outline_outside_disc_frac=round(foot.difference(ol).area / foot.area, 3),
                bottom_face_z_mm=round(float(z0), 3), c3_lift_needed_mm=round(lift, 3))
    return m, lift, info


def main():
    os.makedirs(VAL, exist_ok=True)
    parts = json.load(open(os.path.join(DIR, 'parts.json')))
    C3 = load('C3_With_Top_Block_Final.stl', parts); C4 = load('C4_With_Bottom_Block_Final.stl', parts)
    rng = np.random.default_rng(SEED)
    cages = [(k, load(fn, parts), lab, parts[fn]['d_mm']) for k, fn, lab in CAGES]
    ring, lift, ring_info = reference_ring(C3, C4)
    cages.append(('reference', ring, 'Reference ring Ring_With_Pores_Final.stl (flat faces, as printed)', round(lift, 3)))
    cages.append(('flat_control', flat_control(parts), 'Negative control: classic outline, flat faces (not exported)', parts[CAGES[1][1]]['d_mm']))
    res, maps, vgap = {}, {}, {}
    for key, m, lab, d in cages:
        c3 = C3.copy(); c3.vertices[:, 2] += d
        r = dict(label=lab, d_mm=d, watertight=bool(m.is_watertight), volume_mm3=round(float(m.volume), 2))
        for face, up, bone in (('top_vs_C3', True, c3), ('bottom_vs_C4', False, C4)):
            P, sub = face_points(m, up, rng)
            gv = vertical_gap(P, bone, up)
            sd = -trimesh.proximity.signed_distance(bone, P)          # trimesh: + inside -> flip so + = outside (gap)
            r[face] = dict(face_area_mm2=round(float(sub.area), 2), vertical=stats(gv), normal=stats(sd),
                           rays_without_hit=int(np.isnan(gv).sum()))
            maps[(key, face)] = (P, gv)
        r['overlap_volume_mm3'] = dict(C3=intersect_volume(m, c3), C4=intersect_volume(m, C4))
        # per-triangle gap for the 3D page: the cage vertices lie on the bone by construction, so a vertex colour would show ~0;
        # the gap lives inside the triangles. Each triangle gets the largest |gap| of 7 points (corners, edge midpoints, centre).
        T = m.triangles; Pt = np.concatenate([T, (T + np.roll(T, 1, axis=1)) / 2, T.mean(1, keepdims=True)], axis=1)   # (nf, 7, 3)
        g = np.zeros(len(T))
        for sel, up, bone in ((outer_faces(m, True), True, c3), (outer_faces(m, False), False, C4)):
            if sel.any():
                gg = vertical_gap(Pt[sel].reshape(-1, 3), bone, up).reshape(-1, 7); gg = np.nan_to_num(gg)
                g[sel] = gg[np.arange(len(gg)), np.abs(gg).argmax(1)]
        vgap[key] = (m, np.nan_to_num(g), d)
        if key == 'reference': r['placement'] = ring_info
        res[key] = r
    res['_yardstick'] = dict(print_layer_mm=LAYER, line_width_mm=LINE, pass_rule='|gap| p95 <= 0.1 mm (half a layer) and penetration <= 0.1 mm on both faces; overlap volume ~0',
                             sampling=f'{N_SAMPLE} area-weighted points per face, seed {SEED}', bones='exported C3/C4 block STLs, C3 lifted by d')
    for key in KEYS:
        r = res[key]; ok = all(r[f]['vertical']['p95_abs_mm'] <= 0.1 and r[f]['vertical']['max_penetration_mm'] <= 0.1 for f in ('top_vs_C3', 'bottom_vs_C4'))
        r['fits_contour'] = bool(ok)
    json.dump(res, open(os.path.join(VAL, 'contour_check.json'), 'w'), indent=1, ensure_ascii=False)
    table(res); figures(res, maps); section(C3, C4, vgap); page(C3, C4, vgap, res, maps)
    for k in KEYS:
        r = res[k]; print(k, r['fits_contour'], {f: r[f]['vertical'] for f in ('top_vs_C3', 'bottom_vs_C4')}, r['overlap_volume_mm3'])


def table(res):
    rows = []; hdr = ['cage', 'face', 'area_mm2', 'mean_gap_mm', 'mean_abs_mm', 'p95_abs_mm', 'max_gap_mm', 'max_penetration_mm',
                      'within_0.05mm_%', 'within_0.1mm_%', 'normal_p95_abs_mm', 'overlap_volume_mm3', 'fits_contour']
    for k in KEYS:
        r = res[k]
        for f, b in (('top_vs_C3', 'C3'), ('bottom_vs_C4', 'C4')):
            v = r[f]['vertical']; ov = r['overlap_volume_mm3'][b]
            rows.append([k, f, r[f]['face_area_mm2'], v['mean_mm'], v['mean_abs_mm'], v['p95_abs_mm'], v['max_gap_mm'], v['max_penetration_mm'],
                         round(100 * v['frac_within_0p05'], 1), round(100 * v['frac_within_0p1'], 1), r[f]['normal']['p95_abs_mm'],
                         round(ov, 4) if isinstance(ov, float) else ov, r['fits_contour']])
    with open(os.path.join(VAL, 'contour_check.csv'), 'w') as f:
        f.write(','.join(hdr) + '\n'); [f.write(','.join(map(str, x)) + '\n') for x in rows]
    with open(os.path.join(VAL, 'contour_check.md'), 'w') as f:
        f.write('| ' + ' | '.join(hdr) + ' |\n|' + '---|' * len(hdr) + '\n'); [f.write('| ' + ' | '.join(map(str, x)) + ' |\n') for x in rows]


def figures(res, maps):
    plt.rcParams.update({'font.size': 8, 'text.color': INK, 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK2,
                         'axes.edgecolor': '#cccccc'})
    keys = KEYS; faces = [('top_vs_C3', 'Top face vs C3'), ('bottom_vs_C4', 'Bottom face vs C4')]
    fig, ax = plt.subplots(len(KEYS), 2, figsize=(7.2, 3.15 * len(KEYS)), constrained_layout=True, sharex=True, sharey=True)
    norm = TwoSlopeNorm(vmin=-0.2, vcenter=0.0, vmax=0.2)
    for i, k in enumerate(keys):
        for j, (f, ft) in enumerate(faces):
            P, g = maps[(k, f)]; a = ax[i, j]
            sc = a.scatter(P[:, 1], P[:, 0], c=np.clip(g, -0.2, 0.2), cmap=DIV, norm=norm, s=1.2, linewidths=0, rasterized=True)
            v = res[k][f]['vertical']
            a.set_title(f"{NAME[k]}" + (f" (C3 lifted {res[k]['d_mm']:.2f} mm)" if k == 'reference' else '') + f" - {ft}\n"
                        f"p95 |gap| {v['p95_abs_mm']:.3f} mm; max gap {v['max_gap_mm']:.3f} mm\nmax penetration {v['max_penetration_mm']:.3f} mm",
                        fontsize=7.5, loc='left')
            a.set_aspect('equal'); a.set_xlabel('Y, left (mm)'); a.set_ylabel('X, anterior (mm)')
            if k == 'reference':
                nh = res[k][f]['rays_without_hit']
                if nh: a.text(0.01, 0.01, f'{100 * nh / len(g):.0f} % of points have no bone {"above" if j == 0 else "below"} (overhang)', transform=a.transAxes, fontsize=6.5, color=INK2)
            a.grid(color='#eeeeee', lw=0.5)
    cb = fig.colorbar(sc, ax=ax, shrink=0.5, location='bottom', pad=0.02)
    cb.set_label('Vertical gap from cage face to bone (mm): blue = open gap, red = cage inside bone\ncolour clipped at +/-0.2 mm = one print layer')
    fig.suptitle('Cage face to endplate gap, measured on the exported STL files', x=0.02, ha='left', fontsize=10)
    for ext in ('png', 'svg'): fig.savefig(os.path.join(VAL, f'gap_maps.{ext}'), dpi=200)
    plt.close(fig)
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.8), constrained_layout=True)
    cols = COL
    for j, (f, ft) in enumerate(faces):
        for k in keys:
            g = maps[(k, f)][1]; g = np.clip(g[np.isfinite(g)], -10, 10); g = np.where(np.abs(g) < 1.01e-5, 1.01e-5, g)
            ax[j].hist(np.abs(g), bins=np.logspace(-5, 1, 61), histtype='step', lw=2, color=cols[k], label=NAME[k])
        ax[j].set_xscale('log'); ax[j].axvline(0.1, color=INK2, lw=1, ls='--'); ax[j].axvline(0.2, color=INK2, lw=1, ls=':')
        ax[j].text(0.1, ax[j].get_ylim()[1] * 0.95, ' half layer', fontsize=7, color=INK2, va='top'); ax[j].text(0.2, ax[j].get_ylim()[1] * 0.8, ' 1 layer', fontsize=7, color=INK2, va='top')
        ax[j].set_title(ft, loc='left', fontsize=9); ax[j].set_xlabel('|vertical gap| (mm, log scale)'); ax[j].set_ylabel('sample points')
    ax[0].legend(fontsize=7, frameon=False, loc='upper left')
    fig.savefig(os.path.join(VAL, 'gap_hist.png'), dpi=200); plt.close(fig)


def section(C3, C4, vgap):
    """Mid-sagittal (Y = 0) and frontal (X = cage centre) cuts of each assembly: bones + blocks, cage, potting planes."""
    fig, ax = plt.subplots(4, 2, figsize=(7.2, 14.9), constrained_layout=True)
    for i, key in enumerate(('simple', 'classic', 'classic_pores', 'reference')):
        m, _, d = vgap[key]; c3 = C3.copy(); c3.vertices[:, 2] += d
        xc, yc = float(m.centroid[0]), 0.0
        if key == 'reference':     # cut through solid wall, not through one of the ring's 8 pores
            def area(o, n):
                sec = m.section(plane_origin=o, plane_normal=n); k = [i for i in range(3) if not n[i]]
                return 0.0 if sec is None else sum(sg.Polygon(e[:, k]).area for e in sec.discrete if len(e) > 2)
            yc = max(np.arange(-3, 3.01, 0.25), key=lambda y: area([0, y, 0], [0, 1, 0]))
            xc = max(xc + np.arange(-3, 3.01, 0.25), key=lambda x: area([x, 0, 0], [1, 0, 0]))
        if key == 'classic_pores':  # frontal cut through the two side pores (smallest section); Y = 0 already cuts the front and back pores
            def area(o, n):
                sec = m.section(plane_origin=o, plane_normal=n); k = [i for i in range(3) if not n[i]]
                return 0.0 if sec is None else sum(sg.Polygon(e[:, k]).area for e in sec.discrete if len(e) > 2)
            xc = min(xc + np.arange(-1.5, 1.51, 0.05), key=lambda x: area([x, 0, 0], [1, 0, 0]))
        for j, (nrm, org, h, lab) in enumerate((([0, 1, 0], [0, yc, 0], 0, 'X anterior (mm)'), ([1, 0, 0], [xc, 0, 0], 1, 'Y left (mm)'))):
            a = ax[i, j]
            for mesh, col, z in ((c3, '#d9b27c', 1), (C4, '#7d9cc4', 1), (m, COL[key], 3)):
                sec = mesh.section(plane_origin=org, plane_normal=nrm)
                if sec is None: continue
                for e in sec.discrete:
                    a.fill(e[:, h], e[:, 2], color=col, ec='#52514e', lw=0.4, zorder=z)
            a.set_aspect('equal'); a.set_xlabel(lab); a.set_ylabel('Z superior (mm)'); a.grid(color='#eeeeee', lw=0.5)
            a.set_title(f"{NAME[key]}\n{f'sagittal cut (Y = {yc:.1f})' if j == 0 else f'frontal cut (X = {xc:.1f})'}"
                        + (f', C3 lifted {d:.2f} mm' if d else ''), fontsize=8, loc='left')
            if j == 0:
                ins = a.inset_axes([0.02, 0.66, 0.36, 0.3])
                for mesh, col in ((c3, '#d9b27c'), (C4, '#7d9cc4'), (m, COL[key])):
                    sec = mesh.section(plane_origin=org, plane_normal=nrm)
                    for e in (sec.discrete if sec is not None else []): ins.fill(e[:, 0], e[:, 2], color=col, ec='#52514e', lw=0.3)
                ins.set_xlim(m.bounds[0][0] - 1, m.bounds[1][0] + 1); ins.set_ylim(m.bounds[0][2] - 1, m.bounds[1][2] + 1)
                ins.set_aspect('equal'); ins.tick_params(labelsize=6); ins.set_title('cage zoom', fontsize=6)
    fig.suptitle('Assembled parts, cut through the cage (tan = C3 + block, blue-grey = C4 + block)', x=0.02, ha='left', fontsize=10)
    fig.savefig(os.path.join(VAL, 'assembly_sections.png'), dpi=200); plt.close(fig)


FIGS = [
    ('gap_maps.png', 'Gap maps of each cage face',
     'Gap maps: each face seen from above.',
     'Every dot is one of 20,000 measuring points on the cage face; its colour is the vertical distance from that point to the bone. '
     'Grey means the face touches the bone, blue an open gap, red the cage pushed into the bone. The scale ends at 0.2 mm, one print layer. '
     'The two contoured cages stay grey everywhere. The reference ring and the flat-face control are saturated blue: their flat faces stand off '
     'the curved endplates by millimetres. The control proves the measurement can see a bad fit. The classic cage with side pores has the same faces as the classic cage.'),
    ('gap_hist.png', 'Histogram of gap sizes',
     'Gap size distribution.',
     'All measuring points sorted by gap size. The x axis is logarithmic: each step is ten times larger. Dashed line = half a print layer (0.1 mm), '
     'dotted line = one layer (0.2 mm). Curves left of the dashed line fit tighter than the printer can resolve; the contoured cages sit 10 to 100 '
     'times below it, the reference ring and the flat control lie far to the right.'),
    ('assembly_sections.png', 'Cross-sections of the assembled parts',
     'Cuts through the assembly.',
     'The assembly sliced like a cake: tan = C3 with its top block, blue-grey = C4 with its bottom block, coloured = cage. Left column: front-to-back cut, '
     'right column: left-to-right cut; the small box zooms on the cage. The contoured cages fill the space between the endplates; the reference ring '
     'rests on the raised side edges of C4 (uncinate processes) and leaves wide gaps above and below. The notch in the C4 block under the C3 spinous '
     'process lets C3 tilt backwards without hitting the block. In the row of the classic cage with side pores, both cuts pass through pores.'),
]


def page(C3, C4, vgap, res, maps):
    """Interactive 3D viewer (three.js r128): drag parts (they spring back), click the cage to measure the gap to the bone in
    the current positions, marks of the largest gap / deepest penetration per face, gap colours, section planes, exploded view.
    Template scripts/9_print/h65_viewer.html; three.js is inlined from third_party/three-r128 when present (works offline)."""
    import base64
    b64 = lambda a, t: base64.b64encode(np.ascontiguousarray(a, dtype=t).tobytes()).decode()
    pm = lambda m: dict(p=b64(m.vertices, '<f4'), i=b64(m.faces, '<u4'))
    parts = dict(c3=pm(C3), c4=pm(C4))
    for k in ('simple', 'classic', 'classic_pores', 'reference'):            # cages unindexed: 3 own vertices per triangle, coloured by that triangle's gap
        m = vgap[k][0]; Vt = m.vertices[m.faces].reshape(-1, 3)
        parts[k] = dict(p=b64(Vt, '<f4'), i=b64(np.arange(len(Vt)), '<u4'), g=b64(np.repeat(vgap[k][1], 3), '<f4'))
    markers = {}
    for k in ('simple', 'classic', 'classic_pores', 'reference'):
        markers[k] = []
        for f, tag in (('top_vs_C3', 'top'), ('bottom_vs_C4', 'bottom')):
            P, g = maps[(k, f)]; ok = np.isfinite(g)
            for j in (np.nanargmax(np.where(ok, g, -np.inf)), np.nanargmin(np.where(ok, g, np.inf))):
                markers[k].append(dict(face=tag, gap=round(float(g[j]), 4), xyz=[round(float(v), 3) for v in P[j]]))
    # print files the reader may open again: their design position (frame = file + offset); the ring is turned as in reference_ring()
    known = {fn.lower(): dict(offset=v['offset_mm'], kind=v.get('kind')) for fn, v in json.load(open(os.path.join(DIR, 'parts.json'))).items()
             if isinstance(v, dict) and 'offset_mm' in v}
    known[os.path.basename(REF).lower()] = dict(rot=['Z'], kind='reference')
    data = dict(parts=parts, d={k: vgap[k][2] for k in ('simple', 'classic', 'classic_pores', 'reference')}, markers=markers, known=known,
                center=[round(float(v), 3) for v in vgap['classic'][0].bounds.mean(0)])
    name = NAME
    rows = ''.join(f"<tr><td>{name[k]}</td><td>{'Top face to C3' if f.startswith('top') else 'Bottom face to C4'}</td>"
                   f"<td>{res[k][f]['vertical']['p95_abs_mm']:.3f} mm</td><td>{res[k][f]['vertical']['max_gap_mm']:.3f} mm</td><td>{res[k][f]['vertical']['max_penetration_mm']:.3f} mm</td>"
                   f"<td>{100 * res[k][f]['vertical']['frac_within_0p1']:.1f} %</td><td>{'yes' if res[k]['fits_contour'] else 'no'}</td></tr>"
                   for k in KEYS for f in ('top_vs_C3', 'bottom_vs_C4'))
    worst = max(res[k][f]['vertical'][q] for k in ('simple', 'classic', 'classic_pores') for f in ('top_vs_C3', 'bottom_vs_C4') for q in ('max_gap_mm', 'max_penetration_mm'))
    rr = res['reference']; pl = rr['placement']
    ring = (f"The printed reference ring (Ring_With_Pores_Final.stl, flat faces) is {pl['size_mm'][1]:.1f} x {pl['size_mm'][0]:.1f} mm: "
            f"{100 * pl['outline_outside_disc_frac']:.0f} % of its outline lies outside this C3-C4 disc, it rests on the C4 uncinate processes, "
            f"C3 has to be lifted {pl['c3_lift_needed_mm']:.1f} mm to clear it, and its faces stand off the endplates by "
            f"{rr['top_vs_C3']['vertical']['mean_mm']:.1f} mm (top) and {rr['bottom_vs_C4']['vertical']['mean_mm']:.1f} mm (bottom) on average.")
    from PIL import Image
    import io
    def img(fn, alt):
        im = Image.open(os.path.join(VAL, fn)).convert('RGB'); w = 1400
        if im.width > w: im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        buf = io.BytesIO(); im.save(buf, 'PNG', optimize=True)
        return f'<img alt="{alt}" src="data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}">'
    figs = ''.join(f'<figure>{img(fn, alt)}<figcaption><b>{title}</b> {cap}</figcaption></figure>' for fn, alt, title, cap in FIGS)
    here = os.path.dirname(os.path.abspath(__file__)); html = open(os.path.join(here, 'h65_viewer.html')).read()
    fill = lambda t: t.replace('%WORST%', f'{worst:.2f}').replace('%RING%', ring).replace('%ROWS%', rows).replace('%FIGS%', figs).replace('%DATA%', json.dumps(data).replace('</', '<\\/'))
    html = fill(html)
    vend = os.path.join(ROOT, 'third_party', 'three-r128')
    for url, fn in (('https://cdn.jsdelivr.net/npm/three@0.128.0/build/three.min.js', 'three.min.js'),
                    ('https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js', 'OrbitControls.js')):
        if os.path.exists(os.path.join(vend, fn)):
            html = html.replace(f'<script src="{url}"></script>', '<script>' + open(os.path.join(vend, fn)).read().replace('</script', '<\\/script') + '</script>')
    open(os.path.join(DIR, 'C3C4_Cage_Contour_3D.html'), 'w').write(html)
    tmpl = open(os.path.join(here, 'h65_viewer.html')).read()        # CDN copy (no inlined library) for hosting
    tmpl = fill(tmpl)
    open(os.path.join(VAL, 'viewer_cdn.html'), 'w').write(tmpl)

if __name__ == '__main__':
    main()
