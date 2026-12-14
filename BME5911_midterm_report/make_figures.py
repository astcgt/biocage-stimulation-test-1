"""Build the figures of the BME 5911 midterm report (simulation section).

Run from the repository root:  python3 BME5911_midterm_report/make_figures.py
Inputs are read-only: result files of this repository and of the sister repositories
(../biocage-evo, ../GPU-FEBio-Converger) and the viewer screenshots in figures/viewer_*.png.
Schematics are labelled "Schematic" in their titles; data panels name their source file and date.
"""
import json, os, shutil
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
EVO = os.path.join(ROOT, "..", "biocage-evo")
GFC = os.path.join(ROOT, "..", "GPU-FEBio-Converger")
OUT = os.path.join(ROOT, "BME5911_midterm_report", "figures")
os.makedirs(OUT, exist_ok=True)

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "savefig.dpi": 220})
INK, MUT = "#1d2329", "#5b6670"
BLUE, ORANGE, GREEN, RED, GREY, PURPLE, GOLD = "#2a6fdb", "#e8711a", "#1a9e6a", "#d64545", "#9aa3ab", "#7b5cd6", "#c99a2e"


def box(ax, x, y, w, h, text, fc="#eef3fb", ec=BLUE, fs=9, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.012,rounding_size=0.02",
                                fc=fc, ec=ec, lw=1.3))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=INK,
            fontweight="bold" if bold else "normal", wrap=True)


def arrow(ax, x0, y0, x1, y1, color=INK, style="-|>", ls="-"):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle=style, mutation_scale=12,
                                 color=color, lw=1.3, linestyle=ls))


def canvas(w, h):
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    return fig, ax


# ---------------------------------------------------------------- Fig 1 workflow (schematic)
def fig_workflow():
    fig, ax = canvas(10, 4.6)
    ax.text(0.01, 0.96, "Schematic: simulation and design-evaluation workflow (documented methods, not data)",
            fontsize=11, fontweight="bold", va="top")
    y = 0.62; h = 0.2; w = 0.135
    steps = [("Herron 2020\nC0-C7 FEBio model", "#f4f6f8", GREY),
             ("Validation\nROM, facet force\nvs literature", "#eaf6f0", GREEN),
             ("C3-C4 FSU\nextracted, re-meshed\nvs full spine", "#eaf6f0", GREEN),
             ("Cage built in\ndisc space\n(per-element PLCL)", "#eef3fb", BLUE),
             ("Distract, insert,\nrelease", "#eef3fb", BLUE),
             ("100 N follower load\n+ 1.5 N·m, six\ndirections", "#eef3fb", BLUE)]
    xs = [0.01 + i * 0.165 for i in range(len(steps))]
    for (t, fc, ec), x in zip(steps, xs):
        box(ax, x, y, w, h, t, fc=fc, ec=ec, fs=8.5)
    for x in xs[:-1]:
        arrow(ax, x + w, y + h / 2, x + 0.165, y + h / 2)
    # two configurations
    box(ax, 0.30, 0.26, 0.2, 0.17, "TIED screening\nbonded interface\n→ friction demand μreq", fc="#fff4ea", ec=ORANGE, fs=8.5)
    box(ax, 0.56, 0.26, 0.2, 0.17, "FRIC verification\nCoulomb contact, μ = 0.3\n→ cage translation (slip)", fc="#fff4ea", ec=ORANGE, fs=8.5)
    arrow(ax, xs[5] + w / 2, y, 0.40, 0.43)
    arrow(ax, 0.50, 0.345, 0.56, 0.345)
    box(ax, 0.81, 0.26, 0.18, 0.17, "Verdict class per design\n(design failure vs\nplatform limitation)", fc="#f3efff", ec=PURPLE, fs=8.5)
    arrow(ax, 0.76, 0.345, 0.81, 0.345)
    box(ax, 0.01, 0.26, 0.24, 0.17, "Active learning\nGaussian-process surrogate\nproposes next designs", fc="#f4f6f8", ec=GREY, fs=8.5)
    arrow(ax, 0.90, 0.26, 0.90, 0.18, color=MUT, style="-"); arrow(ax, 0.90, 0.18, 0.13, 0.18, color=MUT, style="-", ls="--")
    arrow(ax, 0.13, 0.18, 0.13, 0.26, color=MUT, ls="--")
    ax.text(0.52, 0.195, "results feed the surrogate", fontsize=8, color=MUT, ha="center")
    arrow(ax, 0.13, 0.43, xs[3] + w / 2, y, color=MUT, ls="--")
    ax.text(0.5, 0.06, "Capability scorecard (Physics, Numerical, Speed, Observability, Diversity; Generalization, Time) "
            "grades every configuration (TIED, FRIC, GPUFE)", ha="center", fontsize=8.8, color=MUT)
    fig.savefig(os.path.join(OUT, "fig01_workflow.png")); plt.close(fig)


# ---------------------------------------------------------------- Fig 3 capability scorecard (data)
def fig_scorecard():
    caps = ["Physics (validation)", "Numerical (verification)", "Speed", "Observability", "Diversity",
            "Generalization (secondary)", "Time (secondary)"]
    cfg = ["TIED\nscreening", "FRIC\nverification", "GPUFE\nGPU solver"]
    # human_study/CAPABILITY_SCORECARD.md section 1, generated 2026-12-14 19:37 (translated labels)
    S = [["NA", "NA", "n/a"], ["CQ", "CQ", "SUSP"], ["CQ", "Q", "n/a"], ["CQ", "NA", "SUSP"],
         ["NQ", "NQ", "SUSP"], ["DEF", "n/a", "n/a"], ["DEF", "n/a", "n/a"]]
    col = {"Q": GREEN, "CQ": "#9fd3b8", "NA": "#f2d27a", "NQ": RED, "DEF": "#d9dde1", "SUSP": "#b9a8e6", "n/a": "#ffffff"}
    lab = {"Q": "Qualified", "CQ": "Conditionally\nqualified", "NA": "Not yet\nassessed", "NQ": "Not\nqualified",
           "DEF": "Deferred", "SUSP": "Suspended", "n/a": "n/a"}
    fig, ax = plt.subplots(figsize=(7.6, 4.6))
    for i, row in enumerate(S):
        for j, s in enumerate(row):
            ax.add_patch(plt.Rectangle((j, len(S) - 1 - i), 0.96, 0.92, fc=col[s], ec="#c7ced5"))
            ax.text(j + 0.48, len(S) - 1 - i + 0.46, lab[s], ha="center", va="center", fontsize=8.3)
    ax.set_xlim(0, 3); ax.set_ylim(0, len(S))
    ax.set_xticks([j + 0.48 for j in range(3)]); ax.set_xticklabels(cfg)
    ax.set_yticks([len(S) - 1 - i + 0.46 for i in range(len(S))]); ax.set_yticklabels(caps)
    ax.tick_params(length=0); [s.set_visible(False) for s in ax.spines.values()]
    ax.xaxis.tick_top()
    ax.set_title("Platform capability verdicts per configuration\n(source: CAPABILITY_SCORECARD.md, generated 2026-12-14 19:37)",
                 fontsize=9.5, pad=34)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig03_scorecard.png")); plt.close(fig)


# ---------------------------------------------------------------- Fig 4 loading protocol (schematic)
def fig_protocol():
    fig, ax = plt.subplots(figsize=(9, 3.4))
    t = [0, 1, 2, 3, 3.5, 4.5]
    ax.axvspan(0, 1, color="#eef3fb"); ax.axvspan(1, 2, color="#fff4ea"); ax.axvspan(2, 3, color="#eaf6f0")
    ax.axvspan(3, 3.5, color="#f4f6f8"); ax.axvspan(3.5, 4.5, color="#f3efff")
    for x0, x1, s in [(0, 1, "Distract C3\nby height d"), (1, 2, "Insert / seat\ncage"), (2, 3, "Release\n(tissue clamps cage)"),
                      (3, 3.5, "100 N\nfollower\nload"), (3.5, 4.5, "Pure moment to\n1.5 N·m, one direction\nper window")]:
        ax.text((x0 + x1) / 2, 0.80, s, ha="center", va="center", fontsize=8.5)
    ax.plot([3.5, 3.75, 4.5], [0, 0.55, 0.55], color=PURPLE, lw=2)
    ax.text(4.52, 0.55, "1.5 N·m", va="center", fontsize=8.5, color=PURPLE)
    ax.set_xlim(0, 5.2); ax.set_ylim(0, 1); ax.set_yticks([])
    ax.set_xticks([0, 1, 2, 3, 3.5, 4.5]); ax.set_xlabel("analysis step (procedure order, not physical time)")
    ax.text(3.86, 0.10, "Six windows: flexion, extension,\nleft / right lateral bending,\nleft / right axial rotation",
            fontsize=8, color=INK)
    ax.set_title("Schematic: implantation procedure and physiological loading protocol (moment control, C3 free to rotate)",
                 fontsize=9.5)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig04_protocol.png")); plt.close(fig)


# ---------------------------------------------------------------- Fig 5 TIED vs FRIC (schematic + data)
def fig_tied_fric():
    d = json.load(open(os.path.join(EVO, "results/method/fric/shortcut_consistency.json")))
    rows = [r for r in d["rows"] if r.get("ext_posterior_mm") is not None and r.get("mu_req_max") is not None and r.get("ext_usable")]
    fig = plt.figure(figsize=(10, 4.2))
    a = fig.add_axes([0.0, 0.0, 0.38, 1]); a.set_xlim(0, 1); a.set_ylim(0, 1); a.axis("off")
    a.text(0.03, 0.95, "(a) Schematic: the two interface models", fontsize=10, fontweight="bold", va="top")
    for yy, title, body, ec in [(0.52, "TIED (screening)", "Cage faces bonded to endplates after\ninsertion. Reads interface forces and\n"
                                 "derives μreq = |tangential| / normal.\nCannot lift off or slide.", ORANGE),
                                (0.10, "FRIC (verification)", "Coulomb contact, μ = 0.3 (adopted).\nFaces may separate, stick and slip.\n"
                                 "Reads cage translation directly.\nSlower, path dependent.", BLUE)]:
        a.add_patch(FancyBboxPatch((0.04, yy), 0.9, 0.33, boxstyle="round,pad=0.01", fc="#ffffff", ec=ec, lw=1.5))
        a.text(0.08, yy + 0.29, title, fontweight="bold", fontsize=9.5, va="top", color=ec)
        a.text(0.08, yy + 0.20, body, fontsize=8.5, va="top")
    b = fig.add_axes([0.47, 0.15, 0.5, 0.72])
    col = {"pass": GREEN, "grey": GOLD, "fail": RED, "open": GREY}
    for v in ["pass", "grey", "fail", "open"]:
        xs = [r["mu_req_max"] for r in rows if r["verdict"] == v]; ys = [r["ext_posterior_mm"] for r in rows if r["verdict"] == v]
        b.scatter(xs, ys, s=22, color=col[v], label=f"{v} (n = {len(xs)})", edgecolor="white", lw=0.5)
    b.axhspan(0.45, 0.55, color=GOLD, alpha=0.15)
    b.axhline(0.5, color=MUT, lw=0.8, ls="--"); b.axvline(d["mu_req_at_0p5mm"], color=MUT, lw=0.8, ls=":")
    b.set_xlabel("TIED friction demand μreq (max over windows)")
    b.set_ylabel("FRIC posterior cage translation,\nextension (mm)")
    b.set_title(f"(b) TIED ranking vs FRIC result, {len(rows)} designs, Spearman ρ = {d['spearman_ext_posterior']:.3f}\n"
                f"(source: shortcut_consistency.json, {d['generated'][:10]}; band = grey zone)", fontsize=9)
    b.legend(fontsize=8, frameon=True, loc="lower right", title="FRIC verdict", title_fontsize=8)
    fig.savefig(os.path.join(OUT, "fig05_tied_fric.png")); plt.close(fig)


# ---------------------------------------------------------------- Fig 6 design outcomes + principles (data)
def fig_outcomes():
    cls = json.load(open(os.path.join(EVO, "results/method/split/verdict_classes_merged.json")))["classes"]
    n = {k: len(v) for k, v in cls.items()}
    groups = [("Pass", ["PASS"], GREEN),
              ("Grey zone (posterior 0.45-0.55 mm)", ["GREY/friction-posterior-0.45-0.55"], GOLD),
              ("Fixation failure (slip, ratcheting,\ncyclic displacement)", [k for k in n if k.startswith("DESIGN/dislocation") or k.startswith("DESIGN/cyclic")], ORANGE),
              ("Compression failure", [k for k in n if k.startswith("DESIGN/compression")], RED),
              ("Excluded family (radial mix)", ["DESIGN/radial-mix-excluded"], GREY),
              ("Platform limitation\n(not a design verdict)", [k for k in n if k.startswith("[")], PURPLE)]
    vals = [sum(n.get(k, 0) for k in ks) for _, ks, _ in groups]
    assert sum(vals) == sum(n.values()) == 149, (vals, sum(n.values()))
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.8), gridspec_kw={"width_ratios": [1, 1.3]})
    y = list(range(len(groups)))[::-1]
    a.barh(y, vals, color=[g[2] for g in groups])
    for yy, v in zip(y, vals):
        a.text(v + 1, yy, str(v), va="center", fontsize=9)
    a.set_yticks(y); a.set_yticklabels([g[0] for g in groups], fontsize=8.5); a.set_xlabel("number of designs")
    a.set_title("(a) Current verdict class of the 149 simulated designs\n(source: verdict_classes_merged.json, 2026-12-15 01:10)",
                fontsize=9)
    # principles: docs/DESIGN_PRINCIPLES.md (generated 2026-11-18 from results/principles/features_2026-11-18.json)
    labels = ["Height d\n(within family)", "Face stiffness\nsame d, pooled", "Face stiffness\nsame d, axial mix",
              "Face stiffness\nsame d, radial\ninterleave"]
    ext = [-0.97, -0.51, -0.87, -0.10]
    flex = [-0.82, -0.31, -0.73, -0.04]
    x = range(len(labels)); w = 0.26
    b.bar([i - w for i in x], ext, w, color=BLUE, label="posterior translation, extension")
    b.bar(list(x), flex, w, color=ORANGE, label="translation, flexion")
    b.bar([i + w for i in x], [-0.99, 0, 0, 0], w, color=GREEN, label="friction demand μreq")
    b.text(1 + w, 0.03, "no feature\npassed", fontsize=7, ha="center", color=GREEN)
    b.axhline(0, color=INK, lw=0.8); b.axhspan(-0.3, 0.3, color="#eceff2", zorder=0)
    b.set_xticks(list(x)); b.set_xticklabels(labels, fontsize=8); b.set_ylim(-1.05, 0.25)
    b.set_ylabel("rank correlation (Spearman)")
    b.set_title("(b) Which design variable goes with slip? Correlations, not causes\n(source: DESIGN_PRINCIPLES.md, 2026-11-18; "
                "shaded = below the |ρ| 0.3 rule)", fontsize=9)
    b.legend(fontsize=7.8, frameon=True, loc="lower right")
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig06_outcomes.png")); plt.close(fig)
    return dict(zip([g[0] for g in groups], vals))


# ---------------------------------------------------------------- Fig 7 active learning loop (schematic)
def fig_al():
    fig, ax = canvas(8.6, 3.6)
    ax.text(0.01, 0.96, "Schematic: active-learning loop (the surrogate chooses what to simulate; FEBio decides)",
            fontsize=10.5, fontweight="bold", va="top")
    pts = [(0.005, 0.45, "1  Candidate\ndesigns (Sobol start,\nthen proposals)"), (0.205, 0.45, "2  FEBio simulation\n(TIED screen,\nFRIC check)"),
           (0.405, 0.45, "3  Metrics: μreq,\ntranslation,\ncompression, shear"), (0.605, 0.45, "4  Gaussian-process\nsurrogate update\n(grouped validation)"),
           (0.805, 0.45, "5  Next batch: predicted\npass + uncertainty\n(20 % exploration)")]
    for x, yy, t in pts:
        box(ax, x, yy, 0.185, 0.3, t, fs=8)
    for i in range(4):
        arrow(ax, pts[i][0] + 0.185, 0.6, pts[i + 1][0], 0.6)
    arrow(ax, 0.897, 0.45, 0.897, 0.2); arrow(ax, 0.897, 0.2, 0.30, 0.2); arrow(ax, 0.30, 0.2, 0.30, 0.45)
    ax.text(0.58, 0.12, "6-7  High-fidelity runs of the chosen designs; dataset updated", ha="center", fontsize=8.5, color=MUT)
    fig.savefig(os.path.join(OUT, "fig07_active_learning.png")); plt.close(fig)


# ---------------------------------------------------------------- Fig 11 GPU pipelines + gpufe status
def fig_gpu_pipelines():
    st = json.load(open(os.path.join(EVO, "results/gpufe_verify/status.json")))
    fig = plt.figure(figsize=(10, 4.4))
    a = fig.add_axes([0, 0, 0.46, 1]); a.set_xlim(0, 1); a.set_ylim(0, 1); a.axis("off")
    a.text(0.02, 0.96, "(a) Schematic: where each stage runs", fontsize=10, fontweight="bold", va="top")
    stages = ["Assembly", "Contact", "Newton loop", "Linear solve"]
    for row, (name, devs) in enumerate([("Stock FEBio 4.13", ["CPU"] * 4),
                                         ("GPU-FEBio-Converger\n(cuDSS plugin)", ["CPU", "CPU", "CPU", "GPU"]),
                                         ("gpufe\n(FEBio_all_on_GPU)", ["GPU"] * 4)]):
        yy = 0.68 - row * 0.25
        a.text(0.02, yy + 0.06, name, fontsize=8.5, va="center")
        for k, (s, dv) in enumerate(zip(stages, devs)):
            x = 0.33 + k * 0.165
            a.add_patch(FancyBboxPatch((x, yy), 0.15, 0.12, boxstyle="round,pad=0.005",
                                       fc=("#d7e6fb" if dv == "GPU" else "#eceff2"), ec=(BLUE if dv == "GPU" else GREY)))
            a.text(x + 0.075, yy + 0.06, f"{s}\n{dv}", ha="center", va="center", fontsize=7.5)
    b = fig.add_axes([0.645, 0.14, 0.33, 0.72])
    items = st["items"]
    keys = sorted(items, key=lambda k: int("".join(c for c in k if c.isdigit()) or 0))
    def norm(s):
        s = (s or "").upper()
        if s.startswith("PASSED"): return "Passed"
        if "FAILED_PART" in s or s.startswith("PART"): return "Part failed"
        if s.startswith("FAILED"): return "Failed"
        if s.startswith("NOT_GPUFE"): return "Not a gpufe item"
        if s.startswith("DEV"): return "In development"
        return "Open (not started)"
    cnt = {}
    for k in keys:
        v = items[k]; s = v.get("status") if isinstance(v, dict) else v
        cnt[norm(s)] = cnt.get(norm(s), 0) + 1
    order = ["Passed", "Part failed", "Failed", "In development", "Open (not started)", "Not a gpufe item"]
    colors = [GREEN, GOLD, RED, "#8fb3e8", GREY, "#d9dde1"]
    vals = [cnt.get(o, 0) for o in order]
    b.barh(range(len(order))[::-1], vals, color=colors)
    for i, v in zip(range(len(order))[::-1], vals):
        b.text(v + 0.15, i, str(v), va="center", fontsize=9)
    b.set_yticks(range(len(order))[::-1]); b.set_yticklabels(order, fontsize=8.5)
    b.set_xlabel("numbered verification items (of %d)" % sum(vals))
    b.set_title("(b) gpufe verification plan status\n(source: results/gpufe_verify/status.json, 2026-12-14)", fontsize=9)
    fig.savefig(os.path.join(OUT, "fig11_gpu_pipelines.png")); plt.close(fig)
    return dict(zip(order, vals))


# ---------------------------------------------------------------- Fig 15 governance (schematic)
def fig_governance():
    fig, ax = canvas(10, 4.4)
    ax.text(0.01, 0.97, "Schematic: closed design loop with independent checks (solid = implemented and run; dashed = planned)",
            fontsize=10.5, fontweight="bold", va="top")
    def b2(x, y, w, h, t, done, ec):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.01", fc="#ffffff", ec=ec, lw=1.5,
                                    linestyle="-" if done else "--"))
        ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=8.2)
    b2(0.02, 0.60, 0.17, 0.22, "Naive proposers +\nmentor (round 2)\nprompts written", False, ORANGE)
    b2(0.23, 0.60, 0.17, 0.22, "Designer\n(free-form encodings:\nCPPN, programs, growth)", False, ORANGE)
    b2(0.44, 0.60, 0.17, 0.22, "Geometry Compiler +\nrule checks S1-S10\n(code, implemented)", True, BLUE)
    b2(0.65, 0.60, 0.15, 0.22, "FEBio simulation\n(validated\nreference)", True, BLUE)
    b2(0.84, 0.60, 0.14, 0.22, "Archive\nMAP-Elites\n(planned, not coded)", False, BLUE)
    for x0, x1 in [(0.19, 0.23), (0.40, 0.44), (0.61, 0.65), (0.80, 0.84)]:
        arrow(ax, x0, 0.71, x1, 0.71)
    gy = 0.22
    for i, (t, done) in enumerate([("Verifier\ncan HOLD a round\n(ran 3 rounds)", True), ("Safety guard\ncan VETO a design\n(ran 3 rounds)", True),
                                   ("Red team\nfindings register\n(ran 3 rounds)", True), ("Independent QA\nauditor + h37 checks\n(in use)", True),
                                   ("Foreman\nscheduling only\n(in use)", True), ("Principle extraction\n(correlations, code-scored;\nfirst table 2026-11-18)", True)]):
        b2(0.02 + i * 0.163, gy, 0.15, 0.22, t, done, PURPLE if i < 5 else GREEN)
    arrow(ax, 0.72, 0.60, 0.72, 0.45, color=MUT); arrow(ax, 0.20, 0.45, 0.20, 0.60, color=MUT, ls="--")
    ax.text(0.5, 0.07, "Verdicts come from executable rules and FEBio results; no language model scores novelty or safety.",
            ha="center", fontsize=8.8, color=MUT)
    fig.savefig(os.path.join(OUT, "fig15_governance.png")); plt.close(fig)


# ---------------------------------------------------------------- Fig gpufe solver modules + verification harness (schematic)
def fig_gpufe_harness():
    fig = plt.figure(figsize=(11, 5.8))
    W, STEP, X0 = 0.098, 0.1405, 0.016
    def row(ax, items, y, h, fs):
        for i, (t, fc, ec) in enumerate(items):
            x = X0 + i * STEP
            box(ax, x, y, W, h, t, fc=fc, ec=ec, fs=fs)
            if i < len(items) - 1:
                arrow(ax, x + W + 0.012, y + h / 2, x + STEP - 0.012, y + h / 2)
    a = fig.add_axes([0, 0.55, 1, 0.45]); a.set_xlim(0, 1); a.set_ylim(0, 1); a.axis("off")
    a.text(0.01, 0.97, "(a) Schematic: gpufe solver modules (every stage on the GPU; FEBio formats in and out)",
           fontsize=10.5, fontweight="bold", va="top")
    mods = [("Input\nFEBio 2.5\n.feb reader\n(unknown\nkeyword = error)", "#f4f6f8", GREY),
            ("Model as\nGPU tensors\nelements, rigid\nbodies, loads,\ncontacts", "#eef3fb", BLUE),
            ("Elements +\nmaterials\nhex8 three-field,\nGent, closed-\nform tangents", "#eef3fb", BLUE),
            ("Contact\nnode-to-facet\npenalty,\nCoulomb +\nstick memory", "#eef3fb", BLUE),
            ("Newton solver\nline search,\nrigid-body\nfreedoms,\nquasi-Newton\nfactor reuse", "#eef3fb", BLUE),
            ("Sparse direct\nsolve\nNVIDIA cuDSS\n(nvmath-\npython)", "#eef3fb", BLUE),
            ("Output\nFEBio .xplt\nwriter (study\nread-outs\nunchanged)", "#f4f6f8", GREY)]
    row(a, mods, 0.20, 0.58, 7.8)
    a.text(0.5, 0.04, "Newton loop repeats elements -> contact -> solve until the residual converges; steps static or dynamic (generalized-alpha)",
           ha="center", fontsize=8.3, color=MUT)

    b = fig.add_axes([0, 0, 1, 0.54]); b.set_xlim(0, 1); b.set_ylim(0, 1); b.axis("off")
    b.text(0.01, 0.98, "(b) Schematic: verification and optimisation harness (documented workflow, not data)",
           fontsize=10.5, fontweight="bold", va="top")
    flow = [("1  Development\nruns\nfree; find decks,\ntolerances,\nrun time", "#f4f6f8", GREY),
            ("2  Pre-\nregistration\nquestion, pass\nrule, controls,\nprediction;\ncommitted first", "#fff6e8", ORANGE),
            ("3  Run wrapper\nrefuses:\nuncommitted\nregistration,\nchanged code,\nreused name", "#fdecec", RED),
            ("4  Registered\nrun\nonce per name;\ncode state\nlogged before\nand after", "#eef3fb", BLUE),
            ("5  Conclusion\naudit, seven\nparts: claim,\nmethod, data,\nbackground,\nlogic, scale,\nlimits", "#f1ecfb", PURPLE),
            ("6  Status file\ngenerates\nevery count\nsentence;\n--check", "#eaf6f0", GREEN),
            ("7  Scan gate\nfiles +\ncommits\nchecked\nbefore push", "#f4f6f8", GREY)]
    row(b, flow, 0.42, 0.46, 7.6)
    box(b, 0.03, 0.05, 0.44, 0.20,
        "FEBio oracle gates (small models)\npatch tests < 1e-8 | equilibrium < 2e-6 |\nsliding block vs Coulomb <= 1.1 %",
        fc="#eaf6f0", ec=GREEN, fs=8)
    box(b, 0.53, 0.05, 0.44, 0.20,
        "Optimisation rule\nnew option keeps the old default, bit-identical on the gates;\na changed default reruns every gate (V22: all gates rerun)",
        fc="#fff6e8", ec=ORANGE, fs=8)
    xr = X0 + 3 * STEP + W / 2
    arrow(b, 0.30, 0.265, xr - 0.02, 0.405, color=GREEN)
    arrow(b, 0.70, 0.265, xr + 0.02, 0.405, color=ORANGE, ls="--")
    fig.savefig(os.path.join(OUT, "fig16_gpufe_harness.png")); plt.close(fig)


# ---------------------------------------------------------------- Fig three exploration layers (schematic)
def fig_explore_layers():
    fig, ax = canvas(11, 5.6)
    ax.text(0.01, 0.97, "Schematic: three exploration layers around the validated simulation (solid = implemented and run; dashed = prepared, not run)",
            fontsize=10.2, fontweight="bold", va="top")
    def b2(x, y, w, h, t, done, ec, fc="#ffffff", fs=8.4):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.01", fc=fc, ec=ec, lw=1.6,
                                    linestyle="-" if done else "--"))
        ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=fs, color=INK)
    # centre: validated simulation (judge)
    b2(0.39, 0.40, 0.22, 0.20, "Validated FEBio simulation\n(the judge of every layer)\nslip, friction demand,\ncompression, completion", True, BLUE, "#eef3fb", 8.6)
    # layer 1
    b2(0.02, 0.62, 0.30, 0.25, "Layer 1  Active learning\nGaussian-process surrogate picks the\nnext batch (pass probability +\nuncertainty, 20 % exploration)\nround 1: 149 designs", True, GREEN)
    # layer 2
    b2(0.68, 0.62, 0.30, 0.25, "Layer 2  World model + principle extraction\nfeatures proposed in words, scored in code\n(within-family partial rank correlation);\nrules change sampler and constraints\nfirst table 2026-11-18", True, PURPLE)
    # layer 3
    b2(0.02, 0.10, 0.30, 0.25, "Layer 3  Naive proposer + mentor\nten proposers see only the lay task;\nmentor makes ideas buildable and keeps\nthe mechanism; code draws 5-7 by lot", False, ORANGE)
    b2(0.68, 0.10, 0.30, 0.25, "Geometry Compiler + rules S1-S10\nwritten specification -> mesh,\nor refusal with a rule id\n(78 of 78 archive meshes reproduced)", True, BLUE)
    arrow(ax, 0.32, 0.72, 0.39, 0.56, color=GREEN); arrow(ax, 0.39, 0.50, 0.32, 0.66, color=GREEN)
    arrow(ax, 0.61, 0.52, 0.68, 0.70, color=PURPLE); arrow(ax, 0.68, 0.64, 0.61, 0.47, color=PURPLE, ls="--")
    arrow(ax, 0.32, 0.22, 0.68, 0.22, color=ORANGE, ls="--")
    arrow(ax, 0.74, 0.365, 0.56, 0.39, color=BLUE)
    ax.text(0.50, 0.25, "ideas -> specifications", ha="center", fontsize=8, color=MUT)
    ax.text(0.17, 0.585, "limit: interpolates only inside known families", ha="center", fontsize=8, color=MUT)
    ax.text(0.83, 0.585, "limit: correlations, not causes; tested next round", ha="center", fontsize=8, color=MUT)
    ax.text(0.17, 0.065, "purpose: novelty from outside our design habits", ha="center", fontsize=8, color=MUT)
    ax.text(0.5, 0.015, "No language model scores novelty, quality or safety; verdicts come from executable rules and FEBio results.",
            ha="center", fontsize=8.6, color=MUT)
    fig.savefig(os.path.join(OUT, "fig17_explore_layers.png")); plt.close(fig)


# ---------------------------------------------------------------- copied / cropped repository figures
def repo_figs():
    shutil.copy(os.path.join(EVO, "paper/figures/F1_validation.png"), os.path.join(OUT, "fig02_validation.png"))
    shutil.copy(os.path.join(GFC, "validation/figures/stick_creep.png"), os.path.join(OUT, "fig08_stick_creep.png"))
    shutil.copy(os.path.join(GFC, "validation/figures/speed.png"), os.path.join(OUT, "fig09_speed.png"))
    shutil.copy(os.path.join(GFC, "validation/figures/gpu_vs_cpu_agreement.png"), os.path.join(OUT, "fig10_gpu_cpu.png"))
    val = os.path.join(ROOT, "print_models/validation")
    # gap maps: keep the classic-cage row and the two control rows (rows of 1440 x 3150 image; title + colour bar kept)
    g = Image.open(os.path.join(val, "gap_maps.png")).convert("RGB"); W, H = g.size
    # cut points = middle of the white bands between panel rows (found by scanning for all-white pixel rows)
    gb = [58, 636, 1214, 1793, 2371, 2905]
    def row(i): return g.crop((0, gb[i], W, gb[i + 1]))
    parts = [g.crop((0, 0, W, gb[0])), row(1), row(4), row(3), g.crop((0, gb[5], W, H))]
    out = Image.new("RGB", (W, sum(p.size[1] for p in parts)), "white"); yy = 0
    for p in parts:
        out.paste(p, (0, yy)); yy += p.size[1]
    out.save(os.path.join(OUT, "fig13a_gap_maps_crop.png"))
    shutil.copy(os.path.join(val, "gap_hist.png"), os.path.join(OUT, "fig13b_gap_hist.png"))
    s = Image.open(os.path.join(val, "assembly_sections.png")).convert("RGB"); W, H = s.size
    sb = [45, 778, 1512, 2246, H]
    parts = [s.crop((0, 0, W, sb[0])), s.crop((0, sb[1], W, sb[2])), s.crop((0, sb[3], W, sb[4]))]
    out = Image.new("RGB", (W, sum(p.size[1] for p in parts)), "white"); yy = 0
    for p in parts:
        out.paste(p, (0, yy)); yy += p.size[1]
    out.save(os.path.join(OUT, "fig14_sections_crop.png"))


def viewer_panel():
    shots = [("viewer_explode.png", "(a) Classic contoured cage, parts separated (explode 8 mm)"),
             ("viewer_zoom.png", "(b) Assembled, bone semi-transparent, cage coloured by gap"),
             ("viewer_frontal.png", "(c) Frontal cut through the assembly"),
             ("viewer_reference.png", "(d) Flat reference ring for comparison (C3 lifted to touch)")]
    fig, axs = plt.subplots(2, 2, figsize=(10, 7.4))
    for a, (f, t) in zip(axs.flat, shots):
        a.imshow(Image.open(os.path.join(OUT, f))); a.set_title(t, fontsize=9); a.axis("off")
    fig.suptitle("Screenshots of the interactive contour viewer (static captures; the live viewer is linked in the caption)",
                 fontsize=10)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig12_viewer.png")); plt.close(fig)


if __name__ == "__main__":
    fig_workflow(); fig_scorecard(); fig_protocol(); fig_tied_fric()
    print("outcome groups", fig_outcomes())
    fig_al(); print("gpufe status", fig_gpu_pipelines()); fig_governance(); fig_gpufe_harness(); fig_explore_layers(); repo_figs()
    if os.path.exists(os.path.join(OUT, "viewer_explode.png")):
        viewer_panel()
    print("done", sorted(os.listdir(OUT)))
