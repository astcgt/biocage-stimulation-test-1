// Content of the 15-page version of the BME 5911 midterm report (simulation section), English and Traditional Chinese.
// Base: ../simulation_mid_report.docx (the PI's Word edit of the long version). Evidence cut-off 2026-12-17.
// PI 2026-12-17: about 15 pages including references and repository links; no figure or table deleted (merged or laid out).
// Inline markup: **bold**, {{https://url}} = hyperlink, [[label|url]] = hyperlink with a label. <<F:key>> / <<T:key>> = numbers.
const F = 'figures_v2/';
const URL_VIEWER = 'https://astcgt.github.io/biocage-stimulation-test-1/';
// Same-day timed runs of the tied p062 deck (bench_p062/runs, BENCH_P062_PREREGISTRATION.md); filled from the run records.
const BENCH = require('./bench_p062/bench_numbers.json');

const P = (en, zh) => ({ t: 'p', en, zh });
const H1 = (en, zh) => ({ t: 'h1', en, zh });
const H2 = (en, zh) => ({ t: 'h2', en, zh });
const H3 = (en, zh) => ({ t: 'h3', en, zh });
const ST = (en, zh) => ({ t: 'status', en, zh });
const B = (items) => ({ t: 'bullets', items });
const I = (en, zh) => ({ en, zh });
const C = (en, zh, o = {}) => ({ en, zh, ...o });
const FIG = (file, en, zh, width = 1) => ({ t: 'figure', files: [F + file], en, zh, width });
const TAB = (title, header, rows, widths, note) => ({ t: 'table', title, header, rows, widths, note });
// capability verdict cells (colours as in the scorecard)
const V = {
  Q: C('Qualified', '合格', { fill: '7FD18E', center: true }), CQ: C('Cond. qualified', '有條件合格', { fill: 'CDECCF', center: true }),
  NA: C('Not yet assessed', '尚未評估', { fill: 'FDE3A1', center: true }), NQ: C('Not qualified', '不合格', { fill: 'F4A3A3', center: true }),
  DEF: C('Deferred', '延後', { fill: 'E6E6E6', center: true }), SUSP: C('Suspended', '暫停', { fill: 'D8D0F4', center: true }), NONE: C('–', '–', { center: true }),
};
const b = BENCH;

const BLOCKS = [
  { t: 'linkbox', head: I('Code and data (all public)', '程式與資料（皆公開）'), cols: 3, items: [
    { label: I('Simulation platform', '模擬平台'), url: 'https://github.com/astcgt/biocage-stimulation-test-1', show: 'github.com/astcgt/biocage-stimulation-test-1' },
    { label: I('Design evolution', '設計演化'), url: 'https://github.com/astcgt/biocage-evo', show: 'github.com/astcgt/biocage-evo' },
    { label: I('Dataset', '資料集'), url: 'https://huggingface.co/ast-atp/biocage_evo', show: 'huggingface.co/ast-atp/biocage_evo' },
    { label: I('FEBio + GPU solver', 'FEBio + GPU 求解器'), url: 'https://github.com/astcgt/GPU-FEBio-Converger', show: 'github.com/astcgt/GPU-FEBio-Converger' },
    { label: I('Full-GPU solver', '全 GPU 求解器'), url: 'https://github.com/astcgt/FEBio_all_on_GPU', show: 'github.com/astcgt/FEBio_all_on_GPU' },
    { label: I('Spine segmentation', '脊椎分割'), url: 'https://github.com/astcgt/seg-for-spine', show: 'github.com/astcgt/seg-for-spine' },
  ] },

  // =================================================================== Part 1
  H1('Part 1. Key Immersion Findings', '第一部分：關鍵沉浸發現'),
  H2('1.1 Why a Reliable Computational Model Is Necessary', '1.1 為什麼需要可靠的計算模型'),
  P('The BIOCAGE design space has at least four interacting dimensions: cage geometry, the layout of hard and soft poly(L-lactide-co-ε-caprolactone) (PLCL 85:15 and PLCL 50:50), the stiffness of each phase, and the state of the cage-bone contact. The first active-learning round alone spanned hard moduli of 250-900 MPa, soft moduli of 1.5-12 MPa and cage heights of 0.5-1.5 mm above the natural disc space [9]. Printing and testing every combination in cadaveric or animal spines is not feasible.',
    ''),
  P('Bench tests alone can also mislead. In earlier work of our lab, polylactic acid (PLA) cages printed by fused deposition modelling (FDM) fractured in minipigs at two posterior sites loaded by a bony process, although a uniform platen compression test (134 MPa without failure) had predicted success [18]. Finite-element (FE) simulation keeps the anatomy, the procedure and the loading constant and changes one design variable at a time, so a difference in the output belongs to the design, not to specimen variability (<<F:flow>>a). Simulation does not replace physical tests; it ranks and filters candidates so that physical tests go to the most informative designs.',
    ''),
  FIG('F01_workflow_protocol.png',
    '**Figure <<F:flow>>.** Schematics of the documented methods (not data). (a) Simulation and design-evaluation workflow: validation (green) comes before every implant run; the TIED screen and the FRIC verification lead to a verdict class that separates design failures from platform limitations. (b) Implantation procedure and loading protocol in analysis-step order; each design runs six separate windows, one moment direction each. Sources: [9], [12].',
    '', 0.94),

  H2('1.2 Anatomical Model and Baseline Validation', '1.2 解剖模型與基準驗證'),
  P('I built the anatomy on the open FEBio cervical spine model of Herron et al.: a 26-year-old female C0-C7 spine with deformable vertebrae, facet contact, ligaments and a fibre-reinforced annulus [1], solved in FEBio [2]. Before adding any implant, I reproduced the published intact behaviour (<<T:val>>, <<F:val>>). The conversion to FEBio 4 needed one correction: the sliding-elastic search radius is relative in FEBio 3 and absolute in FEBio 4; without it the facets never engaged [9]. The first comparison recorded 18 of 22 range-of-motion (ROM) values within 10 % of the digitised Herron data; a recheck counted 15 of 19, because three C3-C4 items have no reference value. The study lead accepted 15 of 19 on 2026-11-09. The largest deviations are at C0-C2 and in C3-C7 axial rotation (+12 %), away from the C3-C4 level. The extracted C3-C4 functional spinal unit (FSU) matched the same level of the full model in all six directions [9]. Every cage verdict is a difference relative to this intact baseline, so validation must come first.',
    ''),
  TAB(C('**Table <<T:val>>.** Baseline validation of the anatomical model', ''),
    [C('Check', ''), C('Reference', ''), C('Result', ''), C('Status (date)', '')],
    [
      [C('C0-C7 ROM, 26-year-old model', ''), C('Herron 2020 [1], digitised', ''), C('18 of 22 within 10 % (first record); 15 of 19 comparable items (recheck)', ''), C('Accepted by the study lead, 2026-11-09 [9]', '')],
      [C('C3-C4 facet force (Ext / LB / AR)', ''), C('Herron 2020 [1]', ''), C('56.4 / 27.5 / 45.0 N against 57 / 27 / 45 N (≤ 2 %)', ''), C('Pass, 2026-10-20 [9]', '')],
      [C('C3-C4 FSU against full spine', ''), C('Same level in C0-C7', ''), C('FE 13.07° vs 13.21°; six directions within 10 %', ''), C('Pass, 2026-10-20 [9]', '')],
    ], [2.2, 1.6, 3.4, 2.0]),
  FIG('F02_validation.png',
    '**Figure <<F:val>>.** Validation against Herron et al. 2020 at 1.5 N·m: (a) C0-C7 rotation, (b) ROM per level for lateral bending (LB) and axial rotation (AR), (c) C3-C4 facet force with percent difference. Source: biocage-evo paper/figures/F1_validation.png; data in human_study/validation/results/ [9], [12].',
    '', 0.9),

  H2('1.3 Development of a Design-Inclusive Simulation Platform', '1.3 可容納多樣設計的模擬平台'),
  P('A typical FE study analyses a few predefined implants. This project needs the opposite: active learning and design evolution produce unconventional geometries and steep hard-soft stiffness contrasts, and every candidate must reach a verdict under the same conditions. I therefore graded the platform on seven capabilities, separately for each configuration (<<T:cap>>) [9]. The configurations are TIED (bonded-interface screening), FRIC (Coulomb friction, used for verification) and GPUFE (the in-house solver for the graphics processing unit, GPU).',
    ''),
  P('**Central principle.** When a run fails, the first question is whether the failure belongs to the design or to the platform. A run that stops because the Newton iteration diverged says nothing about whether the cage would slip in a patient. The verdict pipeline therefore keeps design failures (for example compression or translation beyond a limit) apart from platform limitations (for example "not computable with either friction law"), and only design failures eliminate a design [9]. This follows the risk-informed credibility logic of ASME V&V 40 and the guidance of the U.S. Food and Drug Administration (FDA) [3], [4]. The scorecard shows that the platform is not fully qualified: Physics is not yet assessed for TIED and FRIC, Diversity is not qualified because the computability rate misses its threshold, and GPUFE is suspended. These gaps set how far each verdict in Part 2 can be trusted.',
    ''),
  TAB(C('**Table <<T:cap>>.** The seven platform capabilities and their verdicts per configuration (scorecard generated 2026-12-14 19:37) [9]', ''),
    [C('Capability', ''), C('Question it answers', ''), C('Type', ''), C('TIED', ''), C('FRIC', ''), C('GPUFE', '')],
    [
      [C('Physics', ''), C('Do the equations describe a real C3-C4 segment with a PLCL cage? (validation)', ''), C('Primary', ''), V.NA, V.NA, V.NONE],
      [C('Numerical', ''), C('Are the equations solved correctly: mesh, time step, contact, solver consistency? (verification)', ''), C('Primary', ''), V.CQ, V.CQ, V.SUSP],
      [C('Speed', ''), C('Is the same answer reached with the least machine time, storage and supervision?', ''), C('Primary', ''), V.CQ, V.Q, V.NONE],
      [C('Observability', ''), C('Do we measure exactly the quantities a design decision needs, completely and traceably?', ''), C('Primary', ''), V.CQ, V.NA, V.SUSP],
      [C('Diversity', ''), C('Can any design be computed to a verdict without homogenisation or design-specific tuning?', ''), C('Primary', ''), V.NQ, V.NQ, V.SUSP],
      [C('Generalization', ''), C('Would verdicts flip under plausible uncertainty in anatomy, material, friction or placement?', ''), C('Secondary, deferred', ''), V.DEF, V.NONE, V.NONE],
      [C('Time', ''), C('Does the evidence cover the support period (creep, degradation)?', ''), C('Secondary, deferred', ''), V.DEF, V.NONE, V.NONE],
    ], [1.25, 4.3, 1.05, 1.0, 1.0, 1.0]),

  H2('1.4 Missing Material and Interface Data', '1.4 缺少的材料與界面數據'),
  P('The model uses literature values for wet PLCL at 37 °C in a Gent hyperelastic law: hard PLCL 85:15 at about 250-900 MPa and soft PLCL 50:50 at about 1.5-12 MPa [9], [12]. The ranges are wide because FDM printing changes porosity, layer bonding and anisotropy, while datasheets describe moulded specimens, often at room temperature. The PLCL-bone friction coefficient has not been measured; the platform adopted μ = 0.3 on 2026-11-20, with 0.2 and 0.45 as sensitivity cases. This uncertainty reaches the verdicts directly: for design p062 the posterior translation in extension was 0.443 mm at μ = 0.35 and 0.456 mm at μ = 0.30, which moves it from "pass" into the 0.45-0.55 mm grey zone [9].',
    ''),
  P('Division of responsibility: I developed the simulation framework and defined which inputs it needs. The physical experiments, including coupon tests of printed PLCL and friction tests of PLCL against bone, are designed and carried out by Adam, Synica and me, and they are reported in the experimental part of this midterm report. The first designs exported by the platform have already been sent for printing: the C3 and C4 models with test blocks and the contoured cages of Section 2.8 [9], [14]. The platform will take the measured values as inputs when they are available.',
    ''),

  // =================================================================== Part 2
  H1('Part 2. Key Experiments or Engineering Analysis', '第二部分：關鍵實驗或工程分析'),
  H2('2.1 Validated C3-C4 Finite-Element Simulation and Physiological Loading', '2.1 經驗證的 C3-C4 有限元素模擬與生理負載'),
  ST('Status: completed (model, procedure, protocol). Ongoing: recomputation of 45 designs after a release-step finding.', ''),
  P('The implant model keeps deformable C3 and C4 bone, facet cartilage contact and ligaments. As in disc arthroplasty, the disc is removed and the bony endplates are kept. The cage is meshed with 0.2 mm hexahedra, and each element carries its own local hard fraction, so the material layout stays resolved; homogenisation was ruled out on purpose because the evolution study needs this detail [9]. Every design passes the same sequence (<<F:flow>>b): distract C3 by the design height d, insert and seat the cage, release so that the stretched tissues clamp it, apply a 100 N follower load, then a 1.5 N·m pure moment in one direction per window (flexion, extension, left and right lateral bending, left and right axial rotation). Loading is moment controlled, with C3 free to rotate and translate. Since 2026-11-11 the rotation is applied as a relative prescribed rigid rotation, which removed a pull-back artefact of the earlier windows [9].',
    ''),
  P('**Basis of the protocol.** No standard prescribes a test for a bioresorbable cage that only supports a maturing biodisc, so I built the test set from two sources (<<T:tests>>). The physiological windows follow in-vitro spine-testing conventions: the 1.5 N·m pure moment follows Wilke et al. [19] and matches the Herron validation [1], and the 100 N follower load follows Patwardhan et al. [20]. The protocol is physiologically motivated and traceable to the literature; it is **not** a motion sequence mandated by a medical-device regulation. The nearest device standards are the FDA guidance for interbody fusion cages [21] and ASTM F2077 and F2267 [22], [23]. They test the device in rigid fixtures, not the bone-cage interface, and the FDA guidance excludes devices used with biologic scaffolds. I simulated them as secondary "F2077-like" checks, because the licensed standard text was not available. ISO 18192-1 was the earlier candidate, but it is a wear-test standard for total disc prostheses, so it was replaced on 2026-10-23 [5], [9].',
    ''),
  TAB(C('**Table <<T:tests>>.** Simulated tests and the standards or literature behind them', ''),
    [C('Test in this project', ''), C('Basis', ''), C('Use', ''), C('State (date)', '')],
    [
      [C('Six physiological windows: 100 N follower load, then 1.5 N·m pure moment, one direction each', ''), C('Wilke [19]; Patwardhan [20]; Herron [1]', ''), C('Main fixation test: slip, friction demand, compression, ROM', ''), C('In production; Section 2.2', '')],
      [C('Repeated cycles at normal ROM (up to 8)', ''), C('Repeated windows; no standard', ''), C('Ratcheting and cyclic displacement', ''), C('In use; classes of Section 2.3', '')],
      [C('F2077-like static compression and compression-shear', ''), C('FDA [21]; ASTM F2077-24 [22]', ''), C('Cage stiffness and global yield; ranking', ''), C('43 of 43 designs; yield on a provisional 15 MPa (2026-11-21)', '')],
      [C('Bone subsidence read-out', ''), C('Concept of ASTM F2267-24 [23]', ''), C('Ranking and flag only', ''), C('43 of 43; rule confirmed 2026-12-14', '')],
      [C('Push-out with 100 N preload', ''), C('FDA [21]; F2077-24 X1.10 [22]', ''), C('Ranking only; 135 N gate dropped 2026-11-19', ''), C('Method revised 2026-11-21; not a verdict', '')],
      [C('ISO 18192-1 wear-test kinematics', ''), C('ISO 18192-1 [5]', ''), C('Replaced as main test 2026-10-23', ''), C('Not used for verdicts', '')],
      [C('Credibility of the model itself', ''), C('ASME V&V 40 [4]; FDA 2023 [3]', ''), C('Evidence scaled to the decision', ''), C('Capability scorecard (<<T:cap>>)', '')],
    ], [3.2, 2.2, 2.4, 2.2]),
  P('Consistency across designs is enforced by code. A pre-flight program must pass before any run: the input deck, the settings and the FEBio library must match the registered configuration. Evaluation states are discarded when the time step falls below 1e-4, when the moment residual exceeds 2 % of the target, or at an isolated moment spike; metrics are interpolated at 1.5 N·m [9]. **Ongoing:** a pre-registered check found that flexion read-outs of designs inserted with the original stepwise release were not converged in the release increment. Their recomputation with the alternative insertion process G passed its first gate on 2026-12-17 (5 of 6 comparisons computable, all within tolerance) and is now running for 45 designs; their verdicts may change [9], [12].',
    ''),

  H2('2.2 TIED versus FRIC: Fixation and Friction-Demand Analysis', '2.2 TIED 與 FRIC：固定與摩擦需求分析'),
  ST('Status: completed for 73 designs with frictional verdicts; root-cause analysis completed 2026-12-14; open questions in Part 4.', ''),
  P('**TIED** bonds the cage faces to the endplates after insertion. From the interface forces the post-processor derives μreq, the friction coefficient needed to prevent sliding (tangential over normal force). TIED is cheap and robust: a median of 0.94 GPU-hours per design for six windows. **FRIC** uses Coulomb contact with μ = 0.3: the faces may stick, slip, open and close, and the read-out is the cage translation itself. Posterior translation up to 0.45 mm passes, 0.45-0.55 mm is the grey zone, and more fails. FRIC costs about 1.1 hours for insertion plus 0.35 hours per window on six central processing unit (CPU) cores, and frictional runs are path dependent [9], [10]. Bonding suppresses lift-off and edge separation, so TIED can overstate stability. The evidence is mixed (<<F:tf>>):',
    ''),
  B([
    I('**Ranking agrees for extension:** Spearman ρ = 0.918 between TIED μreq and FRIC posterior translation (72 designs). μreq = 0.137 corresponds to 0.5 mm; all five FRIC failures lie above it and no design below it failed [12].', ''),
    I('**Ranking does not transfer to flexion:** ρ = 0.459 (71 designs) [12].', ''),
    I('**The TIED value is not the slip-onset coefficient:** in a friction-ramp test on six designs only 3 of 20 resolved windows matched; in flexion and extension onset exceeded the TIED value by 0.14-0.28. The root cause: in 9 of 10 flexion and extension windows slip started on **one face only**. The one-face demand was 0.12-0.56, but the tangential forces of the two faces largely cancel, leaving a two-face TIED value of 0.001-0.026 (<<F:tf>>d) [12].', ''),
  ]),
  P('**Engineering use:** TIED is a ranking and screening tool, strongest for extension; FRIC is the verifier and the only source of slip verdicts. The FRIC verdicts for 73 designs at μ = 0.3 are 46 pass, 19 grey, 5 fail and 3 open (2026-12-17) [12].',
    ''),
  FIG('F04_tied_fric.png',
    '**Figure <<F:tf>>.** TIED screening against FRIC verification. (a) Schematic of the two interface models. (b) TIED friction demand against FRIC posterior translation in extension (colour = FRIC verdict; band = grey zone; dashed = 0.5 mm; dotted = μreq 0.137). (c) The same for flexion translation: the ranking does not transfer. (d) Friction-ramp root cause for the resolved flexion and extension windows: the two-face TIED value (orange) lies far below the slip-onset coefficient (black tick), while the larger one-face demand (blue) is of the same order. Sources: biocage-evo results/method/fric/shortcut_consistency.json and muroot.json (2026-12-17) [12].',
    '', 0.94),

  H2('2.3 Design Exploration and Geometry-versus-Material Effects', '2.3 設計探索：幾何與材料的影響'),
  ST('Status: completed for the first-round families; interpretation ongoing.', ''),
  P('All 149 first-round designs shared one contour-matched outer shape and differed in height d, hard-soft layout family (axial or radial gradient, mixed or interleaved) and the two moduli. Their current classes (<<F:out>>a, 2026-12-17) are: 2 pass every check (p094 and p110), 13 grey zone, 21 fixation failures (slip under friction, cyclic ratcheting or cyclic displacement), 73 compression failures, 28 in the excluded radial-mix family, and 12 platform limitations without a design verdict [12]. Design p036, which passed on 2026-12-15, left the pass list on 2026-12-17: its 8-cycle peak translation (0.62-0.64 mm, far below the 1.0 mm limit) was not reproduced within the registered tolerance when the run was repeated with another thread count (difference 0.032 mm against 0.031 mm). It is now "pending, pass not reproduced", and a small-step repeat is running [12]. The classes combine every check, so they differ from the FRIC counts of Section 2.2.',
    ''),
  P('**Geometry dominates fixation.** Within a family, height d dominates: rank correlation -0.97 with posterior translation in extension, -0.82 with flexion translation and -0.99 with μreq (<<F:out>>b, c). A taller cage is squeezed harder by the stretched tissues (about 9 N at 0.5 mm, 24 N at 0.8 mm and 94 N at 1.4 mm) and needs less friction. After controlling for height, no material feature passed the pre-declared |ρ| ≥ 0.3 rule for μreq. Contact-face stiffness did go with translation in the axial-mix family (-0.87) but hardly in radial interleave (-0.10), the family that holds most passing designs. At a height of 0.5 mm every candidate of the usable families is predicted at 0.43-0.53 mm, close to the limit, so better fixation must come from new shapes rather than new stiffness values [12]. Compression is the largest failure class (73 of 149); the soft modulus alone did not explain it across cage types, so its driver is not yet isolated [9].',
    ''),
  P('**Engineering implication and strategy.** Within the tested families, fixation follows geometry (height and fit to the endplate) far more than material choice. The working rule is: (1) address fixation and migration through geometry and contact conformity; (2) tune stiffness and the hard-soft distribution (PLCL 85:15 for support, PLCL 50:50 for compliance) separately for compression and bone protection. Slip-out is the first platform question (study lead, 2026-12-13); by 2026-12-14 the platform gave a minimum-friction entry for 134 of 149 designs [9]. If a geometry holds but fails compression, the planned fix is a stiffer phase or more hard material in the loaded region, with the geometry kept. This fallback is a plan, not a result: every stiffness change is re-checked for slip, and a stiffness sweep with the geometry fixed is the test that would confirm it. These are correlations across families with one outer shape; they are hypotheses for the next round, not causal laws.',
    ''),
  FIG('F05_outcomes.png',
    '**Figure <<F:out>>.** (a) Verdict classes of the 149 simulated designs (verdict_classes_merged.json, 2026-12-17 01:27); "platform limitation" covers numerical, computability and observation classes and includes p036 (pass not reproduced). (b) TIED friction demand against cage height by layout family (hollow = lower bound). (c) Rank correlations from the principle extraction of 2026-11-18 (docs/DESIGN_PRINCIPLES.md; n = 70, 68 and 79 runs); "same d" = after controlling for height. Correlations, not causes [12].',
    '', 0.92),

  H2('2.4 Active Learning and Simulation-Driven Design Exploration', '2.4 主動學習與模擬驅動的設計探索'),
  ST('Status: completed for round 1 (149 designs); surrogate validated 2026-12-07 and re-run 2026-12-14; round 2 prepared but not run.', ''),
  P('Each design costs hours of FEBio time, so the next design to simulate must be chosen with care. The loop (<<F:al>>a) runs: (1) generate candidates, starting from a Sobol sample; (2) run the FEBio simulations; (3) collect μreq, translations, compression, interface shear and completion; (4) update Gaussian-process surrogates with automatic relevance determination (ARD) Matérn-5/2 kernels; (5) choose the next batch by predicted pass probability plus uncertainty, with 20 % exploration; (6) run high-fidelity simulations of the chosen designs; (7) add them to the dataset [9], [12]. The sampled ranges were d 0.5-1.5 mm, hard modulus 250-900 MPa, soft modulus 1.5-12 MPa and a blend threshold of 0.20-0.40; the 149-row training table is public [13]. Similar loops have worked with automated printing [28] and with FE-designed orthopaedic materials [29]. I use a Gaussian process because the data set is small and the process reports its own uncertainty.',
    ''),
  P('<<T:sur>> shows that the surrogate is useful inside known families. When a whole family is held out, the flexion-translation coverage falls to 0.35 (same in the 2026-12-14 re-run), so the surrogate cannot predict a family it has not seen. Simulation therefore stays the final evaluator: the surrogate only decides what to simulate next and never certifies a design. The two further exploration layers of Part 3 (<<F:al>>b) address this limit.',
    ''),
  TAB(C('**Table <<T:sur>>.** Surrogate validation (grouped leave-one-design-out, nominal 90 % intervals, 2026-12-07) [9], [12]', ''),
    [C('Target', ''), C('Rows / groups', ''), C('Calibrated coverage', ''), C('Mean abs. error', ''), C('Better than family mean', ''), C('Use', '')],
    [
      [C('Posterior translation, extension (mm)', ''), C('72 / 59', ''), C('0.90', ''), C('0.0165', ''), C('73 %', ''), C('May steer', '')],
      [C('Translation, flexion (mm)', ''), C('71 / 58', ''), C('0.90', ''), C('0.0316', ''), C('74 %', ''), C('May steer', '')],
      [C('Friction demand μreq', ''), C('79 / 64', ''), C('0.91', ''), C('0.0029', ''), C('79 %', ''), C('May steer (under-covers radial interleave)', '')],
      [C('Interface shear (MPa)', ''), C('72 / 59', ''), C('0.90', ''), C('2.37', ''), C('Worse', ''), C('Exploration only', '')],
    ], [3.0, 1.1, 1.2, 1.1, 1.3, 2.3]),
  FIG('F06_active_learning_layers.png',
    '**Figure <<F:al>>.** Schematics of documented methods (not data). (a) Active-learning loop; steps 1-7 follow the text. (b) The three exploration layers around the validated simulation: layer 1 refines inside known families, layer 2 turns results into rules that change the sampler and the constraints, layer 3 injects outside ideas through a naive proposer and a mentor (Section 3.2). Solid = implemented and run; dashed = prepared, not run. Sources: scripts/6_active_learning/ in [9]; docs/ROUND2_ARCHITECTURE.md and docs/DESIGN_PRINCIPLES.md in [12].',
    '', 0.82),

  H2('2.5 FEBio Numerical Reliability and Convergence Engineering', '2.5 FEBio 數值可靠度與收斂工程'),
  ST('Status: eight source patches completed and verified; computability across the design space still below target (ongoing).', ''),
  P('The nonlinear problem is hard for several reasons at once. Within one cage the modulus contrast reaches about 600 to 1. The soft Gent phase can approach its locking stretch, where its tangent stiffness grows without bound [25]. Contact opens, closes and switches between stick and slip under large deformation. Above all, active learning and evolution generate designs that nobody has tuned by hand, so numerical stability cannot be assumed across the design space. Stock FEBio 4.13 has five limitations that matter here; <<T:num>> lists each with what it did in our runs, the source patch or model setting that addressed it, and what is still open. No single root cause explains all failures. The patches are verified and public [10]; the stick-memory patch removes the artificial drift of a held body (<<F:creep>>).',
    ''),
  TAB(C('**Table <<T:num>>.** Limitations of stock FEBio, the documented mechanisms, the fixes and the evidence', ''),
    [C('Problem', ''), C('Mechanism and effect in our runs', ''), C('Fix (source patch or setting)', ''), C('Evidence; open points', '')],
    [
      [C('Stick-slip transitions [24]', ''), C('Near the transition the line search returned a zero step and rejected converged states; friction switched on at once stopped runs; contacts re-created each step made the residual jump to 9e6', ''), C('Patch 2: accept a zero step once |R| < 1e-6 |R0|; friction ramped over t 2.0-2.3; one persistent cage contact; full-Newton retry', ''), C('Results unchanged to 5e-8 mm; C0-C7 extension completes; frictional windows 89 of 94 computed. Open: path dependence up to 33 %', '')],
      [C('Artificial drift while sticking', ''), C('Stick anchor reset every increment, so a held body crept with the increment count: block 0.076 → 0.604 mm (10 → 80 increments); cage 0.035-0.30 mm in a 0.5 s hold', ''), C('Patches 6-7: stick memory with return mapping onto the friction cone [27]', ''), C('Block < 2e-6 mm in all 24 runs; cage 0.0001-0.002 mm (<<F:creep>>) [10]', '')],
      [C('Large deformation [25], [26]', ''), C('25 %-hard layer reached about -40 % strain under the insertion clamp; a diverged trial state then inverted bone elements (15 of 15 runs) - a solver, not a bone, problem', ''), C('Uncoupled cage law, so FEBio uses the three-field hexahedron; insertion by prestrain "expand" (patch 5 fixes its volume change); envelope cases classed as platform limitations', ''), C('Same clamp force (148.9 vs 150.3 N); one-hex test 0.800 (was 0.862). Open: thick soft-faced radial designs cannot start a window', '')],
      [C('Poor conditioning [27]', ''), C('Penalty stiffness scales with E/h on a 600:1 modulus contrast; clamp force 23.9 / 45.2 / 78.1 / 115.0 N at penalty 0.1 / 0.3 / 1 / 3; penalty 20 failed', ''), C('Penalty 10 ramped during seating, compared with 5 and extrapolated; sparse direct solvers with iterative refinement; patch 7c stops a hang on a missing column', ''), C('Condition number not measured. Open: penalty 10 is about 11 % low on clamp force', '')],
      [C('Bad initial guess', ''), C('Step-start jumps (residual 9e6; 1.19e6 when a moment was dumped at once); the static-to-dynamic switch stopped thick radial designs (12 of 12)', ''), C('Ramps for every new load (patch 8 restores the moment ramp type); smaller first steps; restart from checkpoints (patch 4 fixes the restart crash); process G (slow dynamics from t = 0)', ''), C('Restarted run equals uninterrupted run to 4e-7; process G inserted every design given; 45-design recomputation running', '')],
      [C('Other documented faults', ''), C('NaN in a load-curve lookup gave an out-of-bounds read; completion depends on the CPU core count at the convergence edge', ''), C('Patch 1 raises FEBio\'s NaN exception so the step is retried; a pass is confirmed by a replicate with another core count', ''), C('One window: 6 and 2 cores finished, 4 and 1 stopped (2026-12-13)', '')],
    ], [1.5, 3.3, 3.0, 2.4],
    C('Sources: [9], [10]; BONE_INVERSION_ANALYSIS_2026-11-03.md in [9]. Even with the patches, the Diversity capability fails its computability threshold and 12 of 149 designs end as platform limitations.', '')),
  FIG('F07_stick_creep.png',
    '**Figure <<F:creep>>.** Block test of the artificial stick creep: a block held at half the friction limit must not move. The stock contact law drifts in proportion to the number of load increments; stick memory keeps the drift below 2e-6 mm. Source: GPU-FEBio-Converger validation/figures/stick_creep.png (2026-12-02) [10].',
    '', 0.72),

  H2('2.6 GPU Acceleration of FEBio', '2.6 FEBio 的 GPU 加速'),
  ST('Status: completed and in production use; limits documented.', ''),
  P('FEBio does most of its work on the CPU, and in our large nonlinear runs the Pardiso sparse direct solver dominates the wall time. I wrote a linear-solver plugin that implements FEBio\'s solver interface with NVIDIA cuDSS (CUDA direct sparse solver) [17]. The plugin factorises and solves on the GPU and leaves FEBio\'s assembly, contact search and Newton iteration unchanged: the production line stays the same and only its slowest machine is replaced [10]. The two logged benchmarks answer different questions and are not mixed (<<F:cudss>>a, b): one factorisation and solve of a 201,720-equation linear model ran 3.8× faster; a whole nonlinear run of the 218,000-equation frictional cage model ran 2.2× faster end to end and 2.7× in the solver, because assembly and contact stay on the CPU. These are single logged runs on a shared node (AMD EPYC 7742, NVIDIA A100 40 GB), not a controlled suite.',
    ''),
  P('CPU-GPU agreement depends on the physics (<<F:cudss>>c). Without friction, results agree to round-off (7.9e-12); with tied contact within 0.33 %. With real friction they are not equivalent: cage slip differs by up to 26 % between GPU and CPU, but also by up to 33 % between two GPU runs, because threaded sparse solvers are not bit-reproducible and the adaptive stepper turns last-digit differences into different retry paths. The GPU is not the cause; frictional problems are path dependent, so verdicts rely on replicate runs [10]. Other limits: the hybrid host-device memory mode has no successful large run, and a 1.55-million-equation model exceeded the 40 GB device memory. At the pipeline level the bottleneck has moved from the GPUs to the account limit of 32 CPU cores [9].',
    ''),
  FIG('F08_cudss.png',
    '**Figure <<F:cudss>>.** The cuDSS plugin. (a) Benchmark A: one factorisation and solve, 16 CPU cores against one A100. (b) Benchmark B: whole nonlinear run, split into linear-solver time and the rest that stays on the CPU. (c) Agreement of cuDSS with Pardiso against pre-registered margins; frictional rows are marked not equivalent, and GPU-GPU repeats differ as much as GPU-CPU. Sources: GPU-FEBio-Converger validation/results/speed_logged_runs.json and gpu_vs_cpu_equivalence.csv [10].',
    '', 0.95),

  H2('2.7 Full-GPU Implicit Finite-Element Solver', '2.7 全 GPU 隱式有限元素求解器'),
  ST('Status: ongoing research code; speed gate V22 passed on 2026-12-13 for tied cases. Not used for design ranking or verdicts.', ''),
  P('gpufe (repository FEBio_all_on_GPU) is an independent implicit nonlinear FE solver written in Python with PyTorch, CuPy and cuDSS. It reads FEBio-format models and copies FEBio\'s formulations where stated, so results can be compared line by line, but it is not FEBio and not a GPU build of the FEBio executable [11]. Its goal is to move every major stage to the GPU: element assembly, contact, Newton iteration and the sparse direct solve (<<F:gpu>>a). The cuDSS plugin of Section 2.6 accelerates only the linear solve and inherits FEBio\'s credibility; gpufe re-implements the whole pipeline and must earn its credibility item by item.',
    ''),
  P('**Speed.** On 2026-11-05 gpufe was at least 2.6 times slower than FEBio with cuDSS and did not finish the tied p062 run, and the GPUFE configuration was suspended. After optimisation, gate V22 passed on 2026-12-13: on the tied cage model of p062 and on the held-out design p063 (run once), gpufe finished in 91.0 s and 93.1 s, against 844.6 s and 871.3 s for FEBio with cuDSS (**9.3× and 9.4×**), with the C3 rigid-body motion within 2.7 % and 2.3 % of FEBio (gate 5 %, <<F:gpu>>c) [11]. To compare with stock FEBio and to show where the time goes, I repeated the run on the same day, one solver after the other, with GPU-synchronised stage timers (pre-registered as BENCH_P062): ' + b.sentence_en,
    ''),
  P('Two changes gave most of the gain: closed-form element tangents in place of automatic differentiation (0.52 → 0.02 s per evaluation, largest difference 6e-15) and quasi-Newton reuse of the factorisation (fewer factorisations than FEBio, <<F:gpu>>d) [11]. The limits are stated with the result: tied contact only, not the frictional production decks; single timed runs; and only p063 is an independent case. FEBio also spends time writing its plot and restart files, which gpufe does not write; ' + b.no_output_en,
    ''),
  FIG('F09_gpufe_speed.png',
    '**Figure <<F:gpu>>.** Speed of the full-GPU solver on the tied p062 cage model. (a) Schematic of where each stage runs in stock FEBio, FEBio with the cuDSS plugin, and gpufe. (b) Same-day, sequential, single runs of the same input: FEBio with Pardiso (4 CPU cores), FEBio with cuDSS (4 cores + one A100) and gpufe (one A100). (c) C3 rigid-body motion of gpufe against FEBio in the V22 gate runs (p063 held out). (d) Time per stage from the FEBio timing table and the GPU-synchronised gpufe timers, with the gpufe speed-up against each FEBio variant; gpufe writes no plot or restart file, and its model set-up is slower. Single timed runs on a shared node; tied contact only. Sources: bench_p062/runs ([9], BENCH_P062 pre-registration and audit); GPUFE_V22 audit [11].',
    ''),
  P('**Verification.** A new solver earns trust only if every speed-up is shown not to change the answer. The verification plan has 23 numbered items; as of 2026-12-14, 7 passed in full (V3, V4, V7, V11, V15, V19, V22; V7 only with the deterministic option on) and one sub-item passed (V5b); six failed in part, one failed (V8, uniform pressure transfer), two are in development, six are open, including the full-segment six-direction gate V18, and one (V17) is not a gpufe item (<<F:gv>>a) [11]. Restriction R04 stays: gpufe results are not used to rank a design or to give a verdict. I built the work around a harness (<<F:gv>>c): development runs are free; each check is then pre-registered and committed; a run wrapper refuses a run when the registration is not committed, when the solver code differs from the commit, or when the run name was used before; a seven-part conclusion audit checks the step from numbers to sentences; and FEBio is the oracle. Small-model gate tests against FEBio and the bit-identical rule for optimisations are listed in <<F:gv>>c. In short, the harness keeps "fast" and "right" apart [11].',
    ''),
  FIG('F10_gpufe_verification.png',
    '**Figure <<F:gv>>.** gpufe verification. (a) Status of the 23 numbered verification items (results/gpufe_verify/status.json, 2026-12-14). (b) Schematic of the solver modules: every stage runs on the GPU; input and output use FEBio formats. (c) Schematic of the verification and optimisation harness (documented workflow, not data). Sources: README.md and harness/WORKFLOW.md of [11]; gate list in [12].',
    '', 0.92),

  H2('2.8 Anatomical Contour Validation', '2.8 解剖輪廓驗證'),
  ST('Status: completed for the geometry of the exported STL (stereolithography triangle-mesh) files. Loaded performance of these exported models has not been simulated.', ''),
  P('Surgeons and medical-device industry representatives at the MISS (minimally invasive spine surgery) conference stressed that the cage must match the endplate. In the modelled anterior procedure, the disc and the cartilaginous endplate are removed and the bony endplate is kept, so the cage meets a concave bony surface: the native C3-C4 gap in the cage footprint is 2.95-5.30 mm, tallest in the middle [9]. Conformity is therefore a design requirement, not a cosmetic one. I wrote a check (h65) that works on the exported print files, not on the design intent. It exports the cage and the C3 and C4 geometries, reads the STL files back, samples 20,000 area-weighted points on each cage face, and measures the vertical gap to the bone. It reports the 95th-percentile (p95) gap, the maximum penetration, the overlap volume and the fraction of points within 0.05 mm, and it builds gap maps, sections and an interactive 3D viewer [9], [14]. A face fits when its p95 gap and its maximum penetration are both at most 0.1 mm, half a 0.2 mm print layer.',
    ''),
  P('For the classic contoured cage, the p95 absolute gap is 0.0269 mm on the C3 face and 0.0214 mm on the C4 face, 100 % of the sampled points lie within 0.05 mm on both faces, and the maximum penetration is 0.0438 and 0.0341 mm (<<T:fit>>, <<F:fit>>). The variant with side pores and the simple cage also fit. The flat-face control (p95 0.91 and 1.89 mm) and the flat reference ring (7.02 and 4.63 mm) fail, which shows that the method detects a poor fit. The interactive viewer is hosted at [[astcgt.github.io/biocage-stimulation-test-1|' + URL_VIEWER + ']] (byte-identical to print_models/C3C4_Cage_Contour_3D.html, built from scripts/9_print/h65_viewer.html on the default branch main, checked 2026-12-15). This is a geometric validation of exported design files. It does not show the accuracy of a printed part, the loaded performance or clinical safety. The classic cage has the outer geometry of designs p105 and p062; p062 is in the friction grey zone [9], [12].',
    ''),
  TAB(C('**Table <<T:fit>>.** Contour fit of the exported STL models (print_models/validation/contour_check.md) [9]', ''),
    [C('Model and face', ''), C('p95 |gap| (mm)', ''), C('Max penetration (mm)', ''), C('Points within 0.05 mm', ''), C('Overlap volume (mm³)', ''), C('Fits', '')],
    [
      [C('Classic contoured cage, top vs C3', ''), C('0.0269', ''), C('0.0438', ''), C('100 %', ''), C('0.2616', ''), C('Yes', '', { fill: 'CDECCF' })],
      [C('Classic contoured cage, bottom vs C4', ''), C('0.0214', ''), C('0.0341', ''), C('100 %', ''), C('0.1328', ''), C('Yes', '', { fill: 'CDECCF' })],
      [C('Flat-face control, top vs C3', ''), C('0.9056', ''), C('0.0047', ''), C('2.7 %', ''), C('0.0001', ''), C('No', '', { fill: 'F4C7C7' })],
      [C('Flat-face control, bottom vs C4', ''), C('1.8916', ''), C('0.0393', ''), C('1.2 %', ''), C('0.0024', ''), C('No', '', { fill: 'F4C7C7' })],
      [C('Flat reference ring, top vs C3', ''), C('7.0179', ''), C('0.0069', ''), C('0.8 %', ''), C('0.0001', ''), C('No', '', { fill: 'F4C7C7' })],
      [C('Flat reference ring, bottom vs C4', ''), C('4.6298', ''), C('0.0098', ''), C('0.7 %', ''), C('0.0007', ''), C('No', '', { fill: 'F4C7C7' })],
    ], [3.2, 1.3, 1.4, 1.4, 1.4, 0.8]),
  FIG('F11_contour.png',
    '**Figure <<F:fit>>.** Contour validation of the exported STL files. (a-d) Screenshots of the interactive viewer (captured 2026-12-15): classic contoured cage between C3 (tan) and C4 (blue) with the parts separated, assembled with the cage faces coloured by gap, frontal cut, and the flat reference ring. Live viewer: [[' + URL_VIEWER + '|' + URL_VIEWER + ']] [14]. (e) Sagittal and frontal cuts: the contoured cage follows the concave endplates; the flat ring touches only at the highest points. (f) Gap maps (blue = open gap, red = cage inside bone, clipped at ±0.2 mm). (g) Gap histograms of all five models (log scale): the contoured cages sit near 0.01 mm, two orders of magnitude below the controls. Source: print_models/validation/ [9].',
    '', 0.9),

  // =================================================================== Part 3
  H1('Part 3. Selected Concept Direction', '第三部分：選定的概念方向'),
  P('The simulation work supports one primary direction: an anatomically contoured cage that conforms to the C3-C4 endplates. Each element of the concept is tied to evidence from Part 2: (1) **contour matching** rather than a flat interface - the contoured cage fits within 0.03 mm in the exported files, flat faces leave 0.9-7 mm gaps, and the planar design B could not complete a window (cause unresolved; not a proven design failure); (2) **a central window** that keeps one connected void touching both endplates, at least 50 % of the disc-space volume (rule S4) [12]; (3) **heterogeneous PLCL**, hard 85:15 for support and soft 50:50 for compliance, resolved element by element; (4) **geometry-driven fixation**, because height and fit dominate slip; (5) **separate stiffness optimisation** for compression and endplate protection, still to be tested. Put simply, geometry holds the cage in place, and stiffness decides how much it carries and how hard it presses on bone.',
    ''),
  H2('3.1 Simulation-Informed Design Selection', '3.1 以模擬為依據的設計選擇'),
  P('<<T:sel>> lists the selection criteria and the current evidence. Contour validation, contact analysis and design exploration each cover different criteria; no single analysis selects a design. The concept is not finalised: the project records contain no decision that fixes a design, and the two designs that currently pass every check, p094 and p110, are candidates under verification, not a selection [9], [12].',
    ''),
  TAB(C('**Table <<T:sel>>.** Selection criteria and current evidence (2026-12-17)', ''),
    [C('Criterion', ''), C('How it is assessed', ''), C('Current evidence', ''), C('State', '')],
    [
      [C('Conforms to the endplates', ''), C('STL contour check (h65)', ''), C('Classic cage p95 ≤ 0.027 mm on both faces', ''), C('Met (geometry only)', '')],
      [C('Space for the biodisc', ''), C('Rule S4 in the Geometry Compiler', ''), C('Rule coded and applied to compiled designs', ''), C('Implemented', '')],
      [C('Fixation and migration', ''), C('FRIC translation limits; 8-cycle stability', ''), C('2 of 149 pass every check (p094, p110); p036 pending (pass not reproduced)', ''), C('Partly met; 45 designs being recomputed', '')],
      [C('Compression', ''), C('Sustained and peak limits, also under friction', ''), C('73 of 149 fail', ''), C('Main open problem', '')],
      [C('Bone penetration and endplate loading', ''), C('STL overlap; contact-pressure limit S8', ''), C('Overlap ≤ 0.044 mm in the files; S8 not yet calibrated', ''), C('Open', '')],
    ], [2.2, 2.6, 3.4, 2.0]),

  H2('3.2 Future Direction: Autonomous Design Evolution', '3.2 未來方向：自主設計演化'),
  ST('Status: tools implemented; no free-form or round-2 design simulated as of 2026-12-17.', ''),
  P('The first round showed that the "wall around a central window" family is narrow and that fixation sits close to the 0.5 mm limit. The sister repository biocage-evo therefore grows designs on a 0.2 mm voxel grid inside the disc space, where each voxel is void or PLCL with a local hard fraction [12]. The exploration has three layers, and each answers a limit of the layer before (<<F:al>>b, <<T:evo>>). Active learning works only inside the space it knows; principle extraction turns results into explicit rules; a naive proposer with a mentor brings ideas from outside our assumptions: surprising, high-impact combinations most often come from outsiders [33], and ideas from a large language model (LLM) made each story more creative but all stories more alike [34], so a model prompted as a spine expert is likely to repeat our own habits. D\'Ambrosio et al. kept a model ignorant of the topic and let a mentor refine its seeds, and novelty and usefulness rose (preprint) [7]. The mentor makes an idea buildable without removing its mechanism, and the code, not the mentor, draws 5-7 specifications by lot. With 7 designs per arm only a 4-of-7 against 0-of-7 difference is detectable, so the first round will be descriptive. In every layer the validated simulation, not a language model, judges the result.',
    ''),
  TAB(C('**Table <<T:evo>>.** Exploration layers and design-evolution components: evidence, use and state', ''),
    [C('Layer or component', ''), C('Evidence or idea (source)', ''), C('Why and how we use it', ''), C('State (2026-12-17)', '')],
    [
      [C('1. Active learning with a surrogate', ''), C('Bayesian optimisation with automated testing, about 60× fewer experiments [28]; FE-driven active learning for orthopaedic architected implants [29]', ''), C('Gaussian process picks the next batch by pass probability plus uncertainty, 20 % exploration', ''), C('Used for round 1 (149 designs); cannot predict unseen families', '')],
      [C('2a. World model', ''), C('One-configuration world-model agent beat specialised methods on 150+ tasks [30]; biomedical AI should simulate state, action, next state [6]', ''), C('The validated FE platform is a physics-based world model (design + load → response); the surrogate is its fast copy', ''), C('Platform in use; copy valid only inside known families', '')],
      [C('2b. Principle extraction', ''), C('Symbolic regression recovered 100 of 100 Feynman equations [31]; LLM + automatic evaluator beat best known results [32]; Principia [8]', ''), C('Features proposed in words and scored in code become explicit, testable rules that change the sampler', ''), C('First principle table 2026-11-18; rules become tests in round 2', '')],
      [C('3. Naive proposer and mentor', ''), C('Outsiders produce surprising combinations [33]; AI ideas reduce collective diversity [34]; naive models gave more original seeds [7]', ''), C('Ten proposers see only the lay task; a mentor makes ideas buildable and keeps the mechanism', ''), C('Prompts and pre-registration ready; not run', '')],
      [C('Quality-diversity archive', ''), C('MAP-Elites map let a damaged robot adapt in about two minutes [35], [15]', ''), C('Best design per cell (biodisc space × hard fraction × structure)', ''), C('Concept; not yet coded', '')],
      [C('Encodings', ''), C('CPPN [16]; evolved design programs after FunSearch [32]; growth and erosion moves', ''), C('Represent free-form geometry and layout', ''), C('Concept; not yet coded', '')],
      [C('Geometry Compiler and Design Grammar', ''), C('Written specification → mesh, or refusal with a rule id', ''), C('Makes every proposal checkable against rules S1-S10', ''), C('v0 working: 78 of 78 archive meshes reproduced; random sampler builds 20 of 56 draws', '')],
      [C('Comparison arms', ''), C('Surrogate arm A, ideation arm B with ablation twins, random-grammar control R', ''), C('Primary metric: "new AND passing"', ''), C('Pre-registered; not run', '')],
    ], [1.9, 3.3, 2.8, 2.2]),

  H2('3.3 World Models and Principle Extraction', '3.3 世界模型與原理萃取'),
  ST('Status: conceptual framing; a first code-scored principle table exists (2026-11-18).', ''),
  P('Biomedical AI should move from single-step prediction to models that represent a state, accept an action and simulate the next state [6], [30]. Our validated FE platform is a narrow, physics-based instance: the action is a design plus a load, and the next state is the mechanical response of the segment. Principle extraction is the more specific step [8]. The intended loop is: simulation results → numerical patterns → candidate design principles → new hypotheses → new simulations → refined principles. Our version proposes features in words, scores them in code (partial rank correlation within each family, controlling for height) and writes plain rules; it already found that face stiffness went with slip in the axial-mix family (-0.87) but hardly in radial interleave (-0.10) [12]. Extraction works when an automatic evaluator checks every candidate [31], [32]; here the evaluator is the validated simulation. A rule found this way changes the sampler or the constraints of the next round; it starts as an association and is never used as a verdict. (The repository cites arXiv 2609.04303 for this step; Principia is a conceptual comparison.)',
    ''),

  H2('3.4 Multi-Agent Safety and Quality Governance', '3.4 多代理安全與品質治理'),
  ST('Status: verifier, safety guard and red team ran three rounds (2026-10-26 to 28); quality-assurance (QA) auditor and foreman in use; designer and round-2 roles have prompts only.', ''),
  P('Each role has one job and a limited power (<<T:roles>>, <<F:gov>>). The hard constraints S1-S10 protect the spinal cord, nerve roots, vertebral artery and vertebral bone, and keep the implant insertable in one piece and the biodisc space open; changing them needs the study lead [12]. The governance already earned its keep: in round 1 the red team found a load-curve bug in the parent study (lateral-bending and axial-rotation moments ramped during flexion and extension, so loading was combined instead of pure), which was confirmed and fixed. A known weakness is that role isolation is partly agreed rather than enforced, because an agent that may run Python can write anywhere as the shared user (finding F-0008) [12]. Novelty does not equal feasibility or safety: no language model scores novelty or quality, and the final judgement rests on executable rules and validated simulation results.',
    ''),
  TAB(C('**Table <<T:roles>>.** Roles, powers and implementation state', ''),
    [C('Role', ''), C('Job', ''), C('Power', ''), C('State', '')],
    [
      [C('Designer', ''), C('Generates unconventional candidates', ''), C('Proposes only', ''), C('Prompts only', '')],
      [C('Verifier', ''), C('Numerical correctness, reproducibility, provenance; blinded to the designer\'s reasoning', ''), C('Can HOLD a round', ''), C('Ran 3 rounds', '')],
      [C('Safety guard', ''), C('Enforces hard constraints S1-S10', ''), C('Can VETO a design', ''), C('Ran 3 rounds', '')],
      [C('Red team', ''), C('Searches for overlooked failures and loopholes', ''), C('Escalates with evidence', ''), C('Ran 3 rounds', '')],
      [C('Independent QA / audit', ''), C('Code, results and conclusions match the recorded decisions', ''), C('A failing check blocks a commit', ''), C('In use', '')],
      [C('Foreman', ''), C('Scheduling and resource management', ''), C('None on the science', ''), C('In use', '')],
    ], [1.8, 4.2, 2.2, 1.6]),
  FIG('F12_governance.png',
    '**Figure <<F:gov>>.** Schematic of the closed design loop with independent checks (documented architecture, not data). Solid = implemented and run; dashed = planned or prepared, not run. Sources: docs/GOVERNANCE.md and docs/ROUND2_ARCHITECTURE.md in [12].',
    '', 0.85),

  // =================================================================== Part 4
  H1('Part 4. Unresolved Risks and Questions', '第四部分：未解決的風險與問題'),
  H3('4.1 Material and interface uncertainty', '4.1 材料與界面的不確定性'),
  B([
    I('Printed PLCL moduli are not measured (model ranges 250-900 and 1.5-12 MPa); behaviour at 37 °C in wet conditions must be checked, since the lab\'s PLA cages softened at 37 °C [18].', ''),
    I('The PLCL-bone friction coefficient is unknown; μ = 0.3 is adopted, and a 0.05 change already moved one design into the grey zone. Interface shear is flagged above a provisional 3 MPa (52 designs exceed it); no bond-strength test exists yet [12]. No measured value has entered the model yet.', ''),
  ]),
  H3('4.2 Contact-model limitations', '4.2 接觸模型的限制'),
  B([
    I('The TIED absolute value is not the slip-onset coefficient (3 of 20 windows matched), and its ranking is weak for flexion (ρ 0.459). Flexion and extension slip starts on one face, and no single-face predictor has been found (2 of 20 matched).', ''),
    I('Frictional runs are path dependent (up to 33 % between repeats), so every verdict near a limit needs replicates; reproducing 8-cycle results within tolerance is itself an open question (p036). Release-step convergence is under recomputation for 45 designs.', ''),
  ]),
  H3('4.3 Numerical reliability and GPU solver verification', '4.3 數值可靠度與 GPU 求解器驗證'),
  B([
    I('Some geometries and material combinations remain unsolvable (12 of 149 designs are platform limitations; Diversity fails its threshold). Soft-phase locking and contact transitions can still make Newton diverge; completion can depend on the CPU core count; contact results depend on the penalty (clamp force about 11 % low), and conditioning has not been measured.', ''),
    I('gpufe has passed 7 of 23 verification items; V18 (full segment, six directions) has not started. Its speed-up holds for tied cases only, and accuracy against FEBio must be shown before any GPUFE result supports a design decision (restriction R04). The cuDSS gain is 2.2× end to end, and the production bottleneck is the 32-core CPU limit.', ''),
  ]),
  H3('4.4 Generalization, design evolution, anatomy and long-term behaviour', '4.4 泛化、設計演化、解剖與長期行為'),
  B([
    I('The surrogate does not generalise to unseen families (coverage 0.35); the design principles come from one outer shape and must be tested in the next round. The random grammar sampler builds only 20 of 56 draws, and novel designs may be unbuildable, unstable or anatomically infeasible.', ''),
    I('The stiffer-material fallback for compression is untested. Conformity trades against insertability: a cage that fills the endplate concavity needs about 2.35 mm of extra distraction to slide in, or 35-41 % compression of its tallest part, while hard PLCL yields at about 5 % strain; the "expand" insertion is a numerical convenience, not a surgical method [9], [12].', ''),
    I('All results use one anatomy (a 26-year-old female model); the 59- and 64-year-old models have not been examined. Device-style tests are only F2077-like; creep, fatigue, degradation and the 16-week support period are not covered (the Time capability is deferred; cyclic checks reach 8 cycles).', ''),
  ]),
  H3('Priorities for the next phase', '下一階段的優先事項'),
  B([
    I('Bring in the measured PLCL moduli and PLCL-bone friction coefficient from the experiments of Adam, Synica and me, then rerun the verdicts that depend on them.', ''),
    I('Finish the 45-design recomputation, the friction verification of grey-zone designs, the replicate runs of the passing designs and the p036 small-step repeat.', ''),
    I('Raise computability across the design space so that Diversity can qualify; build the insertion-from-scratch runner and simulate the first round-2 and free-form designs.', ''),
    I('Isolate the driver of compression failure and resolve the conformity-insertability trade-off with surgeons; keep gpufe off the decision path until its verification plan passes.', ''),
  ]),

  // =================================================================== References
  { t: 'refshead', en: 'References', zh: '參考文獻' },
  { t: 'refs', items: require('./refs15.js') },
];

// Fill the Chinese text: first from zh15.js (matched by the start of the English string), then from exact matches in the long version.
const ZH = require('./zh15.js')(b);
const OLD = new Map();
(function walk(o) { if (Array.isArray(o)) return o.forEach(walk); if (o && typeof o === 'object') { if (typeof o.en === 'string' && o.zh) OLD.set(o.en, o.zh); Object.values(o).forEach(walk); } })(require('./content.js'));
const missing = [];
(function fill(o) {
  if (Array.isArray(o)) return o.forEach(fill);
  if (o && typeof o === 'object') {
    if (typeof o.en === 'string' && o.zh === '') {
      const hits = ZH.filter(([k]) => (k.length < 8 ? o.en === k : o.en.startsWith(k)));
      const best = hits.sort((x, y) => y[0].length - x[0].length)[0];
      if (best) o.zh = best[1]; else if (OLD.has(o.en)) o.zh = OLD.get(o.en); else missing.push(o.en.slice(0, 80));
    }
    for (const [k, v] of Object.entries(o)) if (k !== 'en' && k !== 'zh') fill(v);
  }
})(BLOCKS);
if (missing.length && process.env.ZH_STRICT) throw new Error('Chinese text missing for:\n' + missing.join('\n'));
module.exports = BLOCKS;
module.exports.missingZh = missing;
