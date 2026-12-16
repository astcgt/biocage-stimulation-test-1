# 15-page report: resume checkpoint

PI decisions (2026-12-17 chat): ~15 pages incl. references and repo links (links small, clear at first sight);
no figure or table deleted (merge or lay out instead); run both extra computations; update p036 (cut-off 2026-12-17);
Chinese version after the English one is final, same cuts. Base text = ../simulation_mid_report.docx (PI's Word edits:
repo-link block at top, prep pages removed, 1.4 "the contoured cages of Section 2.8"). Never overwrite that file.

| # | Step | Status | Proof |
|---|------|--------|-------|
| 1 | BENCH_P062 prereg + runners committed | done | commits 62998c50, 79d20f4f |
| 2 | gpusched job bench_p062 (F1 cuDSS, G1 gpufe, G2 profiled, F2 Pardiso) | done 02:24, all gates pass | bench_p062/runs/*.done, ALL.done |
| 3 | BENCH_P062 conclusion audit, postflight --check | passed (commit 7154195c) | bench_p062/BENCH_P062_CONCLUSION_AUDIT.md |
| 4 | Figures v2 (merged, paper style) | done (F03 unused: capability table is a Word table) | figures_v2/*.png, make_figures15.py |
| 5 | content15.js (EN) + build15.js | done | bench_p062/bench_numbers.json |
| 6 | Build EN docx, page estimate | estimate 14.8 EN / 14.8 ZH pages (page_estimate.py; same method gives 35.0 for the long version that Word counts as 36, so read about 15.2); no PDF render yet | out15/ |
| 7 | ZH text in content15.js, build ZH | done (zh15.js + fill from content.js); built | out15/*_ZH.docx |

Node module: NODE_PATH=~/.cache/report_node/node_modules

Bench: F2 Pardiso 1505.6 s, F1 cuDSS 918.3 s, G1 gpufe 106.2 s (G2 profiled 104.6 s). Open: a real PDF page count (no renderer allowed so far).
