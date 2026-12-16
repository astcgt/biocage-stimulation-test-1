"""Figures of the 15-page version of the BME 5911 midterm report (simulation section).

Run from the repository root:  python3 BME5911_midterm_report/make_figures15.py
Every figure of the long version is kept; related figures are merged into multi-panel figures (PI 2026-12-17:
no figure or table is deleted, they are merged or laid out). Panel titles carry no file names: sources are in the captions.
Inputs are read-only: result files of this repository and of ../biocage-evo, ../GPU-FEBio-Converger, and bench_p062/runs
(same-day timed runs, BENCH_P062_PREREGISTRATION.md). Schematics are re-drawn by make_figures.py without their titles.
Output: BME5911_midterm_report/figures_v2/F*.png at 300 dpi, 7.0 in wide (text width with 0.75 in margins).
"""
import json, os, re, csv, glob
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Patch
from matplotlib.lines import Line2D
from matplotlib.axes import Axes
from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
EVO = os.path.join(ROOT, "..", "biocage-evo")
GFC = os.path.join(ROOT, "..", "GPU-FEBio-Converger")
OUT = os.path.join(HERE, "figures_v2"); PARTS = os.path.join(OUT, "parts")
OLD = os.path.join(HERE, "figures"); BENCH = os.path.join(HERE, "bench_p062", "runs")
os.makedirs(PARTS, exist_ok=True)
W_IN = 7.0

INK, INK2, GRID = "#191919", "#5f5f5f", "#d9d9d9"
C1, C2, C3, C4, C7 = "#257de0", "#f47230", "#00b894", "#f2a600", "#6a4ce2"     # categorical slots (blue, orange, aqua, yellow, violet)
GOOD, WARN, SERIOUS, CRIT, NEUT = "#0aac23", "#fbb315", "#f18a59", "#dc3c3d", "#9a9a9a"   # status palette + neutral
BASE = "#9a9a9a"

RC = {"font.family": "DejaVu Sans", "font.size": 7.5, "axes.titlesize": 8, "axes.labelsize": 7.5, "xtick.labelsize": 7,
      "ytick.labelsize": 7, "legend.fontsize": 6.8, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
      "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6,
      "xtick.major.width": 0.6, "ytick.major.width": 0.6, "savefig.dpi": 300, "legend.frameon": False}


def title(ax, letter, text, pad=4, x=0.0):
    ax.set_title(f"$\\bf{{{letter}}}$  {text}", loc="left", fontsize=8, pad=pad, x=x)


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), bbox_inches="tight", pad_inches=0.03); plt.close(fig); print("wrote", name)


def autocrop(img, pad=8):
    img = img.convert("RGB"); bg = Image.new("RGB", img.size, (255, 255, 255))
    box = ImageChops.difference(img, bg).convert("L").point(lambda v: 255 if v > 12 else 0).getbbox()
    if not box: return img
    l, t, r, b = box
    return img.crop((max(0, l - pad), max(0, t - pad), min(img.size[0], r + pad), min(img.size[1], b + pad)))


def show(ax, path, letter=None, text=None, crop=None):
    im = Image.open(path)
    if crop: im = im.crop(crop)
    im = autocrop(im); ax.imshow(im); ax.axis("off")
    if letter: ax.set_title(f"$\\bf{{{letter}}}$  {text or ''}", loc="left", fontsize=8, pad=2)
    return im.size


# ------------------------------------------------------------ schematics of the long version, re-drawn without titles
def old_parts():
    import make_figures as mf
    mf.OUT = PARTS
    orig_text, orig_title = Axes.text, Axes.set_title
    def text(self, x, y, s, *a, **k):
        if isinstance(s, str) and (s.startswith("Schematic") or re.match(r"^\([ab]\) Schematic", s)): return None
        return orig_text(self, x, y, s, *a, **k)
    def set_title(self, s, *a, **k):
        if isinstance(s, str) and ("Schematic" in s or "source:" in s): s = ""
        return orig_title(self, s, *a, **k)
    Axes.text, Axes.set_title = text, set_title
    try:
        mf.fig_workflow(); mf.fig_protocol(); mf.fig_al(); mf.fig_gpu_pipelines(); mf.fig_governance()
        mf.fig_gpufe_harness(); mf.fig_explore_layers()
    finally:
        Axes.text, Axes.set_title = orig_text, orig_title


# ------------------------------------------------------------ F1 workflow + protocol
def F1():
    fig = plt.figure(figsize=(W_IN, 3.75))
    a = fig.add_axes([0, 0.36, 1, 0.64]); show(a, os.path.join(PARTS, "fig01_workflow.png"), "a", "Simulation and design-evaluation workflow")
    b = fig.add_axes([0.03, 0.07, 0.95, 0.20])
    spans = [(0, 1, "#eef3fb", "Distract C3\nby height d"), (1, 2, "#fff4ea", "Insert / seat\ncage"), (2, 3, "#eaf6f0", "Release\n(tissue clamps cage)"),
             (3, 3.5, "#f4f6f8", "100 N\nfollower load"), (3.5, 4.5, "#f3efff", "")]
    for x0, x1, c, t in spans:
        b.axvspan(x0, x1, color=c, lw=0); b.text((x0 + x1) / 2, 0.5, t, ha="center", va="center", fontsize=6.6)
    b.plot([3.5, 3.72, 4.5], [0.05, 0.62, 0.62], color=C7, lw=1.6); b.text(4.53, 0.62, "1.5 N·m pure moment, one direction per window:\nflexion, extension, left / right lateral bending,\nleft / right axial rotation", va="center", fontsize=6.4, color=INK)
    b.set_xlim(0, 6.3); b.set_ylim(0, 1); b.set_yticks([]); b.set_xticks([0, 1, 2, 3, 3.5, 4.5])
    b.spines["left"].set_visible(False); b.set_xlabel("analysis step (procedure order, not physical time)", fontsize=6.8, labelpad=1)
    title(b, "b", "Implantation procedure and loading protocol (moment control, C3 free to rotate)")
    save(fig, "F01_workflow_protocol.png")


# ------------------------------------------------------------ F2 validation (repository paper figure)
def F2():
    fig = plt.figure(figsize=(W_IN, 2.8)); a = fig.add_axes([0, 0, 1, 1])
    show(a, os.path.join(EVO, "paper/figures/F1_validation.png")); save(fig, "F02_validation.png")


# ------------------------------------------------------------ F3 capability scorecard merged with the capability table
def F3():
    caps = [("Physics", "Do the equations describe a real C3-C4 segment with a PLCL cage? (validation)", "Primary"),
            ("Numerical", "Are the equations solved correctly: mesh, time step, contact, solver? (verification)", "Primary"),
            ("Speed", "Same answer with the least machine time, storage and supervision?", "Primary"),
            ("Observability", "Are exactly the quantities a design decision needs measured, completely and traceably?", "Primary"),
            ("Diversity", "Can any design be computed to a verdict without homogenisation or tuning?", "Primary"),
            ("Generalization", "Would verdicts flip under plausible anatomy, material, friction or placement changes?", "Secondary"),
            ("Time", "Does the evidence cover the support period (creep, degradation)?", "Secondary")]
    # human_study/CAPABILITY_SCORECARD.md section 1, generated 2026-12-14 19:37
    S = [["NA", "NA", "n/a"], ["CQ", "CQ", "SUSP"], ["CQ", "Q", "n/a"], ["CQ", "NA", "SUSP"], ["NQ", "NQ", "SUSP"], ["DEF", "n/a", "n/a"], ["DEF", "n/a", "n/a"]]
    col = {"Q": "#7fd18e", "CQ": "#cdeccf", "NA": "#fde3a1", "NQ": "#f4a3a3", "DEF": "#e6e6e6", "SUSP": "#d8d0f4", "n/a": "#ffffff"}
    lab = {"Q": "Qualified", "CQ": "Cond. qualified", "NA": "Not yet assessed", "NQ": "Not qualified", "DEF": "Deferred", "SUSP": "Suspended", "n/a": "–"}
    fig, ax = plt.subplots(figsize=(W_IN, 2.55))
    xs = [0, 1.05, 4.55, 5.25, 6.05, 6.85]; wcol = [1.0, 3.45, 0.65, 0.78, 0.78, 0.78]
    heads = ["Capability", "Question it answers", "Type", "TIED", "FRIC", "GPUFE"]
    n = len(caps)
    for x, w, h in zip(xs, wcol, heads):
        ax.text(x + (w / 2 if x >= 4.5 else 0.03), n + 0.25, h, fontweight="bold", fontsize=7.3, ha="center" if x >= 4.5 else "left", va="center")
    ax.plot([0, 7.65], [n, n], color=INK2, lw=0.6)
    for i, (c, q, t) in enumerate(caps):
        y = n - 1 - i
        if c == "Generalization": ax.plot([0, 7.65], [y + 1, y + 1], color=INK2, lw=0.4, ls=":")
        ax.text(0.03, y + 0.5, c, fontsize=7.3, va="center", fontweight="bold")
        ax.text(xs[1] + 0.03, y + 0.5, q, fontsize=6.6, va="center", color=INK)
        ax.text(xs[2] + 0.03, y + 0.5, t, fontsize=6.6, va="center", color=INK2)
        for j, s in enumerate(S[i]):
            x = xs[3 + j]
            ax.add_patch(plt.Rectangle((x + 0.02, y + 0.06), wcol[3 + j] - 0.04, 0.88, fc=col[s], ec="white", lw=0.8))
            ax.text(x + wcol[3 + j] / 2, y + 0.5, lab[s], ha="center", va="center", fontsize=6.0)
    ax.set_xlim(0, 7.65); ax.set_ylim(0, n + 0.55); ax.axis("off")
    save(fig, "F03_capabilities.png")


# ------------------------------------------------------------ F4 TIED versus FRIC
def F4():
    d = json.load(open(os.path.join(EVO, "results/method/fric/shortcut_consistency.json")))
    mr = json.load(open(os.path.join(EVO, "results/method/fric/muroot.json")))["windows"]
    col = {"pass": GOOD, "grey": WARN, "fail": CRIT, "open": NEUT}
    fig = plt.figure(figsize=(W_IN, 4.5))
    gs = fig.add_gridspec(2, 2, hspace=0.62, wspace=0.32)
    # a: schematic of the two interface models
    a = fig.add_subplot(gs[0, 0]); a.set_xlim(0, 1); a.set_ylim(0, 1); a.axis("off"); title(a, "a", "Two interface models")
    for yy, t, body, ec in [(0.53, "TIED (screening)", "faces bonded after insertion; reads interface\nforces → friction demand μreq = |T| / N;\ncannot lift off or slide; 0.94 GPU-h per design", C2),
                            (0.03, "FRIC (verification)", "Coulomb contact, μ = 0.3 (adopted); faces may\nseparate, stick and slip; reads cage translation;\nslower, path dependent", C1)]:
        a.add_patch(FancyBboxPatch((0.01, yy), 0.97, 0.42, boxstyle="round,pad=0.01", fc="white", ec=ec, lw=1.1))
        a.text(0.05, yy + 0.35, t, fontweight="bold", color=ec, fontsize=7.4, va="top")
        a.text(0.05, yy + 0.22, body, fontsize=6.4, va="top", linespacing=1.25)
    # b, c: ranking agreement in extension and flexion
    rows = d["rows"]
    for k, (letter, key, usable, lab, rho, nn) in enumerate([("b", "ext_posterior_mm", "ext_usable", "FRIC posterior translation,\nextension (mm)", d["spearman_ext_posterior"], d["n_ext"]),
                                                            ("c", "flex_u_h_mm", "flex_usable", "FRIC translation,\nflexion (mm)", d["spearman_flex_u_h"], d["n_flex"])]):
        ax = fig.add_subplot(gs[0, 1]) if k == 0 else fig.add_subplot(gs[1, 0])
        rr = [r for r in rows if r.get(key) is not None and r.get("mu_req_max") is not None and r.get(usable)]
        for v in ["pass", "grey", "fail", "open"]:
            xs = [r["mu_req_max"] for r in rr if r["verdict"] == v]; ys = [r[key] for r in rr if r["verdict"] == v]
            ax.scatter(xs, ys, s=11, color=col[v], edgecolor="white", lw=0.4, label=f"{v} ({len(xs)})", zorder=3)
        if k == 0:
            ax.axhspan(0.45, 0.55, color=WARN, alpha=0.15, lw=0); ax.axhline(0.5, color=INK2, lw=0.6, ls="--")
            ax.axvline(d["mu_req_at_0p5mm"], color=INK2, lw=0.6, ls=":")
            ax.text(d["mu_req_at_0p5mm"] - 0.001, 0.205, f"μreq {d['mu_req_at_0p5mm']:.3f}", ha="right", fontsize=6.2, color=INK2)
            ax.legend(loc="upper left", fontsize=6.2, handletextpad=0.2, title="FRIC verdict (n)", title_fontsize=6.2, borderaxespad=0.1)
        ax.set_xlabel("TIED friction demand μreq (max over windows)"); ax.set_ylabel(lab)
        title(ax, letter, f"{'Extension' if k == 0 else 'Flexion'}: Spearman ρ = {rho:.3f} (n = {len(rr)})")
        ax.grid(True, color=GRID, lw=0.4); ax.set_axisbelow(True)
    # d: one-face versus two-face demand (MUROOT)
    ax = fig.add_subplot(gs[1, 1])
    keys = [k for k, v in mr.items() if ("flexion" in k or "extension" in k) and v["status"] == "onset"]
    keys = sorted(keys, key=lambda k: (k.split("/")[1], k))
    y = np.arange(len(keys))[::-1]
    two = [mr[k]["tied"]["Q_sq_tied"] for k in keys]
    one = [max(f["mu_scaled"] for f in mr[k]["tied"]["faces"].values()) for k in keys]
    ons = [mr[k]["mu_onset"] for k in keys]
    for yi, a_, b_ in zip(y, two, one): ax.plot([a_, b_], [yi, yi], color=GRID, lw=1.2, zorder=1)
    ax.scatter(two, y, s=14, color=C2, label="TIED, both faces (two-face μreq)", zorder=3)
    ax.scatter(one, y, s=14, color=C1, label="TIED, one face (larger face)", zorder=3)
    ax.scatter(ons, y, s=22, marker="|", color=INK, lw=1.4, label="FRIC slip onset (friction ramp)", zorder=4)
    ax.set_yticks(y); ax.set_yticklabels([k.replace("/flexion", " flex").replace("/extension", " ext") for k in keys], fontsize=6.2)
    ax.set_xlabel("friction coefficient (–)"); ax.set_xlim(-0.01, 0.98)
    ax.legend(loc="lower right", fontsize=5.9, handletextpad=0.2, borderaxespad=0.1)
    title(ax, "d", "Slip starts on one face (flexion, extension)")
    ax.grid(True, axis="x", color=GRID, lw=0.4); ax.set_axisbelow(True)
    save(fig, "F04_tied_fric.png")


# ------------------------------------------------------------ F5 design outcomes and principles
def F5():
    cls = json.load(open(os.path.join(EVO, "results/method/split/verdict_classes_merged.json")))["classes"]
    n = {k: len(v) for k, v in cls.items()}
    groups = [("Pass", ["PASS"], GOOD), ("Grey zone (0.45–0.55 mm)", ["GREY/friction-posterior-0.45-0.55"], WARN),
              ("Fixation failure", [k for k in n if k.startswith("DESIGN/dislocation") or k.startswith("DESIGN/cyclic")], SERIOUS),
              ("Compression failure", [k for k in n if k.startswith("DESIGN/compression")], CRIT),
              ("Excluded family (radial mix)", ["DESIGN/radial-mix-excluded"], NEUT),
              ("Platform limitation", [k for k in n if k.startswith("[")], C7)]
    vals = [sum(n.get(k, 0) for k in ks) for _, ks, _ in groups]
    assert sum(vals) == 149, vals
    fig = plt.figure(figsize=(W_IN, 4.3))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.0, 1.0], height_ratios=[1, 0.95], wspace=0.75, hspace=0.6)
    a = fig.add_subplot(gs[0, 0]); y = np.arange(len(groups))[::-1]
    a.barh(y, vals, color=[g[2] for g in groups], height=0.7)
    for yy, v in zip(y, vals): a.text(v + 1.2, yy, str(v), va="center", fontsize=6.8)
    a.set_yticks(y); a.set_yticklabels([g[0] for g in groups], fontsize=6.6); a.set_xlabel("designs (of 149)"); a.set_xlim(0, 84)
    title(a, "a", "Verdict class of the 149 designs (2026-12-17)", x=-0.75)
    # b: friction demand against height, by family
    rows = list(csv.DictReader(open(os.path.join(EVO, "results/method/mu_req_field.csv"))))
    b = fig.add_subplot(gs[0, 1])
    fam = [("axial_mix", "axial mix", C2, "o"), ("axial_interleave", "axial interleave", C3, "s"), ("radial_interleave", "radial interleave", C1, "^"), ("radial_mix", "radial mix (excl.)", NEUT, "D")]
    for key, lab, c, m in fam:
        rr = [r for r in rows if r["family"] == key and r["mu_req_max"]]
        exact = [r for r in rr if r["lower_bound"] != "True"]; lb = [r for r in rr if r["lower_bound"] == "True"]
        b.scatter([float(r["d_mm"]) for r in exact], [float(r["mu_req_max"]) for r in exact], s=9, color=c, marker=m, lw=0, label=lab)
        b.scatter([float(r["d_mm"]) for r in lb], [float(r["mu_req_max"]) for r in lb], s=9, facecolor="none", edgecolor=c, marker=m, lw=0.6)
    b.set_xlabel("cage height above disc space d (mm)"); b.set_ylabel("TIED friction demand μreq")
    hh, ll = b.get_legend_handles_labels()
    hh.append(Line2D([], [], marker="o", ls="", mfc="none", mec=INK2, ms=3.5)); ll.append("hollow = lower bound")
    b.legend(hh, ll, fontsize=6, loc="lower left", handletextpad=0.4, borderaxespad=0.2, markerscale=1.2)
    b.grid(True, color=GRID, lw=0.4); b.set_axisbelow(True)
    title(b, "b", "Taller cage, less friction needed")
    # c: rank correlations (docs/DESIGN_PRINCIPLES.md, 2026-11-18)
    c = fig.add_subplot(gs[1, :])
    labels = ["Height d\n(within family)", "Face stiffness,\nsame d:\npooled", "Face stiffness,\nsame d:\naxial mix", "Face stiffness,\nsame d:\nradial interleave"]
    ext = [-0.97, -0.51, -0.87, -0.10]; flex = [-0.82, -0.31, -0.73, -0.04]; mu = [-0.99, None, None, None]
    x = np.arange(4); w = 0.26
    c.axhspan(-0.3, 0.3, color="#eeeeee", zorder=0, lw=0)
    c.bar(x - w, ext, w, color=C1, label="posterior transl., extension")
    c.bar(x, flex, w, color=C2, label="translation, flexion")
    c.bar([x[0] + w], [mu[0]], w, color=C3, label="friction demand μreq")
    c.text(1 + w, 0.04, "no material feature\npassed |ρ| ≥ 0.3 for μreq", fontsize=5.6, ha="center", color=INK2)
    c.axhline(0, color=INK, lw=0.6); c.set_xticks(x); c.set_xticklabels(labels, fontsize=6.8); c.set_ylim(-1.05, 0.3); c.set_xlim(-0.5, 5.0)
    c.set_ylabel("Spearman ρ"); c.legend(fontsize=6.4, loc="lower right", borderaxespad=0.1)
    title(c, "c", "Which design variable goes with slip? Rank correlations, not causes (shaded: below the |ρ| ≥ 0.3 rule)")
    save(fig, "F05_outcomes.png")
    return dict(zip([g[0] for g in groups], vals))


# ------------------------------------------------------------ F6 active learning loop + three exploration layers
def F6():
    fig = plt.figure(figsize=(W_IN, 5.0))
    a = fig.add_axes([0.06, 0.60, 0.88, 0.40]); show(a, os.path.join(PARTS, "fig07_active_learning.png"), "a", "Active-learning loop: the surrogate chooses what to simulate; FEBio decides")
    b = fig.add_axes([0, 0, 1, 0.58]); show(b, os.path.join(PARTS, "fig17_explore_layers.png"), "b", "Three exploration layers around the validated simulation (solid = run; dashed = prepared, not run)")
    save(fig, "F06_active_learning_layers.png")


# ------------------------------------------------------------ F7 stick creep (repository figure)
def F7():
    fig = plt.figure(figsize=(W_IN * 0.78, 2.5)); a = fig.add_axes([0, 0, 1, 1])
    show(a, os.path.join(GFC, "validation/figures/stick_creep.png")); save(fig, "F07_stick_creep.png")


# ------------------------------------------------------------ F8 cuDSS plugin: two benchmarks + agreement
def F8():
    sp = json.load(open(os.path.join(GFC, "validation/results/speed_logged_runs.json")))["runs"]
    fig = plt.figure(figsize=(W_IN, 4.3))
    a = fig.add_axes([0.08, 0.62, 0.17, 0.30]); b = fig.add_axes([0.40, 0.62, 0.22, 0.30])
    A = sp[0]; a.bar([0, 1], [A["cpu_pardiso_16_cores_s"], A["gpu_cudss_a100_s"]], color=[BASE, C1], width=0.6)
    for i, v in enumerate([A["cpu_pardiso_16_cores_s"], A["gpu_cudss_a100_s"]]): a.text(i, v + 0.15, f"{v} s", ha="center", fontsize=6.6)
    a.set_xticks([0, 1]); a.set_xticklabels(["Pardiso\n16 cores", "cuDSS\nA100"]); a.set_ylabel("time (s)"); a.set_ylim(0, 9.5)
    a.text(1.55, 5.0, f"{A['cpu_pardiso_16_cores_s'] / A['gpu_cudss_a100_s']:.1f}×", ha="center", fontsize=10, fontweight="bold", color=C1)
    title(a, "a", "Benchmark A: linear solve only\n(linear elasticity, 201,720 equations)", x=-0.45)
    B = sp[1]; solv = [B["cpu_solver_part_s"] / 60, B["gpu_solver_part_s"] / 60]; tot = [B["cpu_pardiso_16_cores_s"] / 60, B["gpu_cudss_a100_s"] / 60]
    rest = [t - s_ for t, s_ in zip(tot, solv)]
    b.bar([0, 1], solv, color=[BASE, C1], width=0.6, label="linear solver")
    b.bar([0, 1], rest, bottom=solv, color=["#d4d4d4", "#a8cdf5"], width=0.6, edgecolor="white", lw=0.8, label="rest: assembly, contact, I/O (CPU)")
    for i in range(2):
        b.text(i, tot[i] + 0.8, f"{tot[i]:.1f} min", ha="center", fontsize=6.6)
        b.text(i, solv[i] / 2, f"{solv[i]:.1f}", ha="center", va="center", fontsize=6.2, color="white" if i == 1 else INK)
    b.set_xticks([0, 1]); b.set_xticklabels(["Pardiso\n16 cores", "cuDSS A100\n+ 16 cores"]); b.set_ylabel("time (min)"); b.set_ylim(0, 50)
    b.text(1.6, 33, f"{tot[0] / tot[1]:.1f}× end to end\n{solv[0] / solv[1]:.1f}× in the solver", fontsize=7.5, fontweight="bold", color=C1, va="center")
    b.legend(fontsize=6.2, loc="lower left", bbox_to_anchor=(1.05, 0.0))
    title(b, "b", "Benchmark B: whole nonlinear run\n(frictional cage model, ~218,000 equations)", x=-0.3)
    # c: agreement, redrawn from gpu_vs_cpu_equivalence.csv
    c = fig.add_axes([0.30, 0.0, 0.66, 0.46])
    rows = [r for r in csv.DictReader(open(os.path.join(GFC, "validation/results/gpu_vs_cpu_equivalence.csv"))) if r["margin"]]
    short = ["Intact FSU, rebuild, CPU solver", "Intact FSU, rebuild, GPU solver", "C0-C7 spine (frictional facets), rebuild",
             "Tied cage: squeeze-out μ", "Tied cage: one-face slip bound", "Tied cage: total normal force", "Tied cage: peak soft-phase compression",
             "Friction: interface shear, repeats", "Friction: cage slip, GPU vs CPU", "Friction: cage slip, GPU vs GPU"]
    y = np.arange(len(rows))[::-1]
    for yi, r, lab_ in zip(y, rows, short):
        m = float(r["margin"]); e = float(r["max_abs_e"]); ok = e <= m
        c.plot([1e-13, m], [yi, yi], color="#e6e6e6", lw=4, solid_capstyle="butt", zorder=1)
        c.plot([m, m], [yi - 0.32, yi + 0.32], color=INK2, lw=0.8)
        c.scatter([e], [yi], s=18, color=C1 if ok else C2, zorder=3)
        c.text(e * (2.2 if True else 1), yi, (f"{100 * e:.2g} %" if e >= 1e-4 else f"{e:.1e}") + ("" if ok else ", not equivalent"), va="center", fontsize=6, color=INK if ok else C2)
    c.set_yticks(y); c.set_yticklabels([f"{s_} (n = {r['n']})" for s_, r in zip(short, rows)], fontsize=6.4)
    c.set_xscale("log"); c.set_xlim(1e-13, 30); c.set_xlabel("largest relative difference (log scale); grey bar = inside the pre-registered margin (tick)")
    c.spines["left"].set_visible(False); c.tick_params(axis="y", length=0)
    title(c, "c", "cuDSS (GPU) against Pardiso (CPU): equal without friction, within 0.33 % tied, not equivalent with friction", x=-0.6)
    save(fig, "F08_cudss.png")


# ------------------------------------------------------------ F9 gpufe speed: same-day three solvers, stages, agreement
def febio_stages(log):
    txt = open(log, errors="ignore").read().split("T I M I N G")[-1]
    g = lambda k: float(re.search(re.escape(k) + r"[ .]*: \S+ \(([\d.]+) sec\)", txt).group(1))
    t = {k: g(k) for k in ["Input time", "Initialization time", "IO-time (plot, dmp, data)", "serialization", "reforming stiffness",
                           "evaluating stiffness", "evaluating residual", "model update", "QN updates", "time in linear solver", "Total elapsed time"]}
    S = {"Linear solve": t["time in linear solver"], "Stiffness (tangent)": t["evaluating stiffness"] + t["reforming stiffness"],
         "Residual + model update": t["evaluating residual"] + t["model update"] + t["QN updates"],
         "Output (plot, restart)": t["IO-time (plot, dmp, data)"] + t["serialization"], "Input + set-up": t["Input time"] + t["Initialization time"]}
    S["Other"] = t["Total elapsed time"] - sum(S.values())
    it = re.findall(r"Total number of equilibrium iterations[ .]*: (\d+)", open(log, errors="ignore").read())
    rf = re.findall(r"Total number of stiffness reformations[ .]*: (\d+)", open(log, errors="ignore").read())
    return S, t["Total elapsed time"], (int(it[-1]) if it else None, int(rf[-1]) if rf else None)


def gpufe_stages(j):
    s = j["solver_timers"]
    S = {"Linear solve": s.get("cuDSS plan", 0) + s.get("cuDSS factorize", 0) + s.get("cuDSS solve", 0),
         "Stiffness (tangent)": s.get("tangent entries", 0) + s.get("tangent reduce", 0), "Residual + model update": s.get("residual", 0),
         "Output (plot, restart)": 0.0, "Input + set-up": j["setup_s"]}
    S["Other"] = j["total_wall_s"] - sum(S.values())
    return S


def F9():
    F1r, F2r = os.path.join(BENCH, "F1_cudss"), os.path.join(BENCH, "F2_pardiso")
    G1, G2 = os.path.join(BENCH, "G1_gpufe.json"), os.path.join(BENCH, "G2_profile.json")
    have = all(os.path.exists(p) for p in [os.path.join(F1r, "resources.json"), os.path.join(F2r, "resources.json"), G1, G2])
    if not have: print("F9: bench runs not complete, skipped"); return None
    sF1, tF1, cF1 = febio_stages(os.path.join(F1r, "case.log")); sF2, tF2, cF2 = febio_stages(os.path.join(F2r, "case.log"))
    # whole-run times: the pre-registered read-out is resources.json wall_s (the TIMING total is used only inside the stage split)
    tF1, tF2 = (json.load(open(os.path.join(r_, "resources.json")))["wall_s"] for r_ in (F1r, F2r))
    g1, g2 = json.load(open(G1)), json.load(open(G2)); sG2 = gpufe_stages(g2)
    # V22 records (FEBio + cuDSS 2026-10-26, gpufe 2026-12-13)
    v22 = {k: json.load(open(os.path.join(EVO, f"results/gpufe_verify/v2/v22_speed_{k}_tied.json"))) for k in ("p062", "p063")}
    fig = plt.figure(figsize=(W_IN, 5.0))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.55], width_ratios=[1.0, 1.55], hspace=0.62, wspace=0.55)
    # a: where each stage runs (drawn natively)
    a = fig.add_subplot(gs[0, 0]); a.set_xlim(0, 4.0); a.set_ylim(-0.1, 3.55); a.axis("off")
    rows = [("Stock FEBio\n(Pardiso)", [0, 0, 0, 0]), ("FEBio +\ncuDSS plugin", [0, 0, 0, 1]), ("gpufe", [1, 1, 1, 1])]
    cols_ = ["Assem-\nbly", "Con-\ntact", "Newton\nloop", "Linear\nsolve"]
    for j_, cn in enumerate(cols_): a.text(1.245 + j_ * 0.69, 3.32, cn, ha="center", va="center", fontsize=5.6, color=INK2, linespacing=0.95)
    for i_, (rn, on) in enumerate(rows):
        y_ = 2.45 - i_ * 1.02
        a.text(0.88, y_, rn, ha="right", va="center", fontsize=6.2)
        for j_, g in enumerate(on):
            a.add_patch(plt.Rectangle((0.93 + j_ * 0.69, y_ - 0.36), 0.63, 0.72, facecolor="#cfe2fb" if g else "#ececec",
                                      edgecolor=C1 if g else "#b5b5b5", lw=0.8))
            a.text(1.245 + j_ * 0.69, y_, "GPU" if g else "CPU", ha="center", va="center", fontsize=6.2,
                   color=C1 if g else INK2, fontweight="bold" if g else "normal")
    title(a, "a", "Where each stage runs", x=-0.02)
    # b: end-to-end, same day
    b = fig.add_subplot(gs[0, 1])
    names = ["FEBio + Pardiso\n(4 CPU cores)", "FEBio + cuDSS\n(4 cores + GPU)", "gpufe\n(all on GPU)"]
    tg = g1["total_wall_s"]; vals = [tF2, tF1, tg]; cols = ["#d4d4d4", BASE, C1]
    yy = np.arange(3)[::-1]
    b.barh(yy, vals, color=cols, height=0.62)
    for y_, v in zip(yy[:2], vals[:2]): b.text(v + 25, y_, f"{v:.0f} s", va="center", fontsize=6.8)
    b.text(tg + 25, yy[2], f"{tg:.0f} s:  {tF1 / tg:.1f}× faster than cuDSS,  {tF2 / tg:.1f}× than Pardiso", va="center", fontsize=6.8, fontweight="bold", color=C1)
    b.set_yticks(yy); b.set_yticklabels(names, fontsize=6.4); b.set_xlabel("wall-clock time, whole run (s)")
    b.set_xlim(0, max(vals) * 1.12)
    title(b, "b", "Whole run: same input, same day, one run each")
    # d: stages, three solvers (merged set-up and other)
    d = fig.add_subplot(gs[1, 1])
    def merge(S): return {"Linear solve": S["Linear solve"], "Stiffness (tangent)": S["Stiffness (tangent)"], "Residual +\nmodel update": S["Residual + model update"],
                          "Output (plot,\nrestart files)": S["Output (plot, restart)"], "Set-up + other": S["Input + set-up"] + S["Other"]}
    m2, m1, mg = merge(sF2), merge(sF1), merge(sG2); st = list(m2)
    yy = np.arange(len(st))[::-1] * 1.0; h = 0.27
    for k, (S, cc, lab_) in enumerate([(m2, "#d4d4d4", "FEBio + Pardiso"), (m1, BASE, "FEBio + cuDSS"), (mg, C1, "gpufe")]):
        d.barh(yy + (1 - k) * h, [S[s] for s in st], h, color=cc, label=lab_)
    for y_, s in zip(yy, st):
        if mg[s] > 0: d.text(mg[s] + 12, y_ - h, f"{mg[s]:.0f} s", va="center", fontsize=5.8, color=C1)
        else: d.text(12, y_ - h, "none", va="center", fontsize=5.8, color=INK2)
    xmax = max(m2.values()) * 1.04; d.set_xlim(0, xmax)
    tr = d.get_yaxis_transform()
    d.text(1.03, yy[0] + 0.72, "gpufe speed-up\nvs Pardiso   vs cuDSS", transform=tr, fontsize=5.9, color=INK2, va="bottom")
    for y_, s in zip(yy, st):
        if mg[s] > 0:
            r2, r1 = m2[s] / mg[s], m1[s] / mg[s]; colr = C1 if r1 >= 1 else INK2
            d.text(1.03, y_, f"{r2:.1f}×", transform=tr, va="center", fontsize=6.8, fontweight="bold" if r1 >= 1 else "normal", color=colr)
            d.text(1.24, y_, f"{r1:.1f}×", transform=tr, va="center", fontsize=6.8, fontweight="bold" if r1 >= 1 else "normal", color=colr)
        else:
            d.text(1.03, y_, "not written", transform=tr, va="center", fontsize=6.2, color=INK2)
    d.set_yticks(yy); d.set_yticklabels(st, fontsize=6.4); d.set_xlabel("time in stage (s)")
    d.legend(fontsize=6, loc="lower right", borderaxespad=0.2)
    title(d, "d", "Time per stage")
    d.text(0.99, 0.60, f"Newton iterations / factorisations:\nFEBio (both) {cF1[0]} / {cF1[1]},  gpufe {g2['iterations']} / {g2['factorizations']}",
           transform=d.transAxes, ha="right", va="center", fontsize=5.8, color=INK2)
    # c: agreement with FEBio (V22 records)
    c = fig.add_subplot(gs[1, 0]); comps = ["x", "y", "z", "thx", "thy", "thz"]; lab = ["$u_x$", "$u_y$", "$u_z$", "$θ_x$", "$θ_y$", "$θ_z$"]
    xx = np.arange(6); w = 0.38
    c.bar(xx - w / 2, [v22["p062"]["agreement_c3"][k]["rel"] * 100 for k in comps], w, color=C1, label="p062")
    c.bar(xx + w / 2, [v22["p063"]["agreement_c3"][k]["rel"] * 100 for k in comps], w, color="#9dc8f7", label="p063 (held out)")
    c.axhline(5, color=INK, ls="--", lw=0.7); c.text(5.6, 5.25, "gate 5 %", ha="right", fontsize=6.2)
    c.set_xticks(xx); c.set_xticklabels(lab); c.set_ylim(0, 6.6); c.set_ylabel("max. difference from FEBio (%)", fontsize=6.6)
    c.legend(fontsize=5.9, loc="upper left", ncol=1, borderaxespad=0.1, frameon=False)
    title(c, "c", "Same answer: C3 motion")
    save(fig, "F09_gpufe_speed.png")
    return dict(tF2=tF2, tF1=tF1, tG1=g1["total_wall_s"], tG2=g2["total_wall_s"], sF2=sF2, sF1=sF1, sG2=sG2, cF1=cF1, cF2=cF2,
                g1=dict(stop=g1["stop"], agr=g1["agreement_c3_max_rel"], it=g1["iterations"], fac=g1["factorizations"], git=g1["git"]),
                g2=dict(stop=g2["stop"], agr=g2["agreement_c3_max_rel"]))


# ------------------------------------------------------------ F10 gpufe verification status, modules and harness
def F10():
    fig = plt.figure(figsize=(W_IN, 3.9))
    import collections
    st = json.load(open(os.path.join(EVO, "results/gpufe_verify/status.json")))["items"]
    cnt = collections.Counter(v["status"] for v in st.values())
    rows = [("Passed", "PASSED", "#0aac23"), ("Part failed", "FAILED_PART", "#fbb315"), ("Failed", "FAILED", "#dc3c3d"),
            ("In development", "DEV", "#257de0"), ("Open (not started)", "OPEN", "#9a9a9a"), ("Not a gpufe item", "NOT_GPUFE", "#d0d0d0")]
    a = fig.add_axes([0.15, 0.66, 0.24, 0.27])
    for i, (lab, k, c) in enumerate(rows):
        a.barh(len(rows) - 1 - i, cnt.get(k, 0), color=c, height=0.7)
        a.text(cnt.get(k, 0) + 0.15, len(rows) - 1 - i, str(cnt.get(k, 0)), va="center", fontsize=7)
    a.set_yticks(range(len(rows))[::-1]); a.set_yticklabels([r[0] for r in rows], fontsize=7)
    a.set_xlim(0, 8.5); a.set_xlabel("items (of %d)" % sum(cnt.values()), fontsize=7)
    for sp in ("top", "right"): a.spines[sp].set_visible(False)
    a.tick_params(axis="x", labelsize=6.5)
    fig.text(0.0, 0.985, "a", fontsize=11, fontweight="bold", va="top"); fig.text(0.025, 0.985, "Verification items, status file", fontsize=10, va="top")
    b = fig.add_axes([0.42, 0.64, 0.58, 0.36]); show(b, os.path.join(PARTS, "fig16_gpufe_harness.png"), "b", "Solver modules (all stages on the GPU)", crop=(0, 0, 2420, 560))
    c = fig.add_axes([0.0, 0.0, 1.0, 0.58]); show(c, os.path.join(PARTS, "fig16_gpufe_harness.png"), "c", "Verification and optimisation harness (documented workflow)", crop=(0, 600, 2420, 1276))
    save(fig, "F10_gpufe_verification.png")


# ------------------------------------------------------------ F11 contour validation composite
def F11():
    fig = plt.figure(figsize=(W_IN, 6.7))
    shots = [("viewer_explode.png", "a", "Parts separated"), ("viewer_zoom.png", "b", "Gap colours, assembled"),
             ("viewer_frontal.png", "c", "Frontal cut"), ("viewer_reference.png", "d", "Flat reference ring")]
    for i, (f, l, t) in enumerate(shots):
        ax = fig.add_axes([0.0 + i * 0.25, 0.795, 0.245, 0.205]); show(ax, os.path.join(OLD, f), l, t)
    f_ = fig.add_axes([0.0, 0.0, 0.47, 0.765]); show(f_, os.path.join(OLD, "fig13a_gap_maps_crop.png"), "f", "Gap maps: contoured, flat face, flat ring")
    e = fig.add_axes([0.49, 0.25, 0.51, 0.515]); show(e, os.path.join(OLD, "fig14_sections_crop.png"), "e", "Sagittal and frontal sections")
    g = fig.add_axes([0.49, 0.0, 0.51, 0.235]); show(g, os.path.join(OLD, "fig13b_gap_hist.png"), "g", "Gap histograms, five models")
    save(fig, "F11_contour.png")


# ------------------------------------------------------------ F12 governance (schematic)
def F12():
    fig = plt.figure(figsize=(W_IN, 2.9)); a = fig.add_axes([0, 0, 1, 1])
    show(a, os.path.join(PARTS, "fig15_governance.png")); save(fig, "F12_governance.png")


if __name__ == "__main__":
    plt.rcParams.update(RC)
    import sys; sys.path.insert(0, HERE)
    old_parts(); plt.rcParams.update(RC)
    F1(); F2(); F3(); F4(); print("classes", F5()); F6(); F7(); F8(); print("bench", F9()); F10(); F11(); F12()
