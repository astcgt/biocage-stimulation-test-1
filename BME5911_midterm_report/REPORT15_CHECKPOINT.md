# 15-page report: resume checkpoint

PI decisions (2026-12-17 chat): ~15 pages incl. references and repo links (links small, clear at first sight);
no figure or table deleted (merge or lay out instead); run both extra computations; update p036 (cut-off 2026-12-17);
Chinese version after the English one is final, same cuts. Base text = ../simulation_mid_report.docx (PI's Word edits:
repo-link block at top, prep pages removed, 1.4 "the contoured cages of Section 2.8"). Never overwrite that file.

| # | Step | Status | Proof |
|---|------|--------|-------|
| 1 | BENCH_P062 prereg + runners committed | done | commits 62998c50, 79d20f4f |
| 2 | gpusched job bench_p062 (F1 cuDSS, G1 gpufe, G2 profiled, F2 Pardiso) | running | bench_p062/runs/*.done, ALL.done |
| 3 | BENCH_P062 conclusion audit, postflight --check | todo | bench_p062/BENCH_P062_CONCLUSION_AUDIT.md |
| 4 | Figures v2 (merged, paper style) | done except F09 (needs F2) | figures_v2/*.png, make_figures15.py |
| 5 | content15.js (EN) + build15.js | done; bench sentences pending | bench_p062/bench_numbers.json |
| 6 | Build EN docx, page estimate | estimate ~15.4 EN / ~14.9 ZH pages (page_estimate.js; no PDF renderer on the server) | out15/ |
| 7 | ZH text in content15.js, build ZH | done (zh15.js + fill from content.js); rebuild after bench | out15/*_ZH.docx |

Node module: NODE_PATH=~/.cache/report_node/node_modules

F1 918.3 s, G1 106.2 s, G2 104.6 s done 01:56; F2 Pardiso running.
