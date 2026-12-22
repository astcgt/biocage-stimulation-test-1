# QA status 2026-12-23 04:06 — WARN

h37_qa_check.py (layer A, deterministic). PASS = check held; FAIL = drift found, fix before any number is reported; WARN = information or an audit is due. Layer B (meaning of the decisions) = qa-auditor agent, register human_study/qa/QA_SPEC.json.

| check | status | detail |
|---|---|---|
| R1-case-dir | PASS | 682 friction rows; windows without finished log + xplt: 0 [] |
| R1-ambiguous | PASS | designs with several run dirs in one set: 0 [] |
| R2-gate4 | PASS | gate 4 passes without both usable windows: [] |
| R2-shear | PASS | interface-shear passes without both windows: [] |
| R2-merged | PASS | merged passes with a non-pass gate: []; without gate record: [] |
| R3-faces | PASS | skipped (--quick); 678 e07 window files |
| R5-counts | PASS | classes {'friction-check-exceeded': (5, 5), 'interface-shear': (52, 49), 'radial-mix': (28, 26), 'friction-computability': (0, 0)} (all / among tied passes); stale document counts: [] |
| R6-retracted | PASS | 7 retracted claims checked in 4 current documents; hits: [] |
| R7-pilot-keys | PASS | settings/h14: []; production cases scanned 917, with pilot options / extra keys: [] |
| R9-material-blocks | PASS | production: one FEBio block per cage material in 4 cases (p002:3, p036:4, p039:2, p102:2); problems: [] |
| R11-constants | PASS | intact ROM constants: {'scripts/3_cage_case/h14_build_case.py': (0.1009, 0.1286, 0.0713, 0.0717, 0.0905, 0.0907), 'scripts/6_active_learning/h28_physio_prerun.py': (0.1009, 0.1286, 0.0713, 0.0717, 0.0905, 0.0907), '../biocage-evo/ops/fric_compare.py': (0.1009, 0.1286, 0.0713, 0.0717, 0.0905, 0.0907)} |
| R12-file-index | PASS | 922 paths in FILE_INDEX.md; missing [] |
| R14-patch7-logs | PASS | production logs scanned for the patch-7 env switches and the FECore profile guard; hits: [] |
| R15-fric5-law | PASS | physio_fric5 class pinned, superseded sets clean; 86 finished window logs checked; problems: [] |
| R16-relG-law | PASS | physio_relG: class law = fric5 law; 28 finished run dirs checked (insertion + window evidence lines, launch env/lib, stderr); problems: [] |
| R17-relG-fallback | PASS | 17 physio_relG_pl cases, 24 finished windows checked; 0 fallback windows in the verdicts; problems: [] |
| R19-route-E | PASS | route-E classes: 245 cases, 441 finished windows checked (class = base + window_drive_mode, source run, params, deck hash, restart.feb no joint + relative Ry, evidence, lib/env, stderr); problems: [] |
| R20-replicate-agreement | PASS | sets ['physio_fric5r', 'physio_relGr', 'pilot_mu03r', 'pilot_mu03Gr', 'pilot_g56Gr', 'pilot_g56Grdt']: 9 deck groups, 32 windows with >= 2 computed replicates, 0 disagree (> 0.031 mm or mixed evaluation point), worst spread 0.012415672940065736 mm |
| R21-estimator-separation | PASS | usable windows without an existing run directory: 0 []; verdict programs that mention estimator outputs: [] |
| R25-solver-plugin | PASS | live plugin + 382 launch records on /raid (382 with the plugin field; required from 2026-12-09 23:30); problems: [] |
| R23-estimator-validation | PASS | validation_2026-12-23.json: grouped True (nominal 0.9, 132 groups); input tables newer than the report: [] |
| R26-slipout-sheet | WARN | 149 rows rebuilt with the current program; rows that differ from the stored sheet: []; hold-out entries that differ: []; CSV rows that differ (8-cycle source / state / complete): []; not tracked or not committed: ['M results/method/slipout/slipout_sheet.json'] |
| R27-label-stale | PASS | 0 capability cells are stale (pass / partial label older than a component or an evidence file): [] |
| R18-agent-prompts | PASS | agent files vs human_study/agent_prompts: in sync |
| R10-register | PASS | 681 register items; unmapped []; 不符 ['D-20261215-13', 'D-20261217-20', 'D-20261223-18'] (hook mode: reported, not blocking) |
| R10-llm-audit-due | WARN | LLM audit required: last 2026-12-23 03:40; gate files changed since: ['scripts/5_compute/h63_new_design_runner.py', '../biocage-evo/ops/slipout_sheet.py']; decision entries since: [] |
