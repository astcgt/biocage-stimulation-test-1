# 修過的錯誤登記表（每一列對應一個屬性測試，或一個「為什麼不能測」的理由）

自動產生 2026-12-13 06:49，`tests/property/ledger.py render`；完整欄位在 `human_study/qa/FIXED_ERRORS.json`，**不要手改本檔**。
測試在 `tests/property/`，執行方式：`python3 tests/property/run.py`（品質檢查 h37 的 R24 每次完整檢查都會跑）。

直覺圖像：每修好一個錯，就在那個位置裝一個警報器。警報器不只認得「上次那一個錯」，而是用程式自動產生幾百種輸入去試同一條規則；
而且每個警報器都先拿「當初的錯誤版本」試過一次，確認它真的會響。

## 總表（共 563 列）

| 狀態 | 列數 | 其中在設計判定路徑上 |
|---|---|---|
| 已有屬性測試 | 177 | 149 |
| 由自動守門檢查涵蓋（守門本身有屬性測試） | 14 | 14 |
| 與另一列是同一個錯誤 | 62 | 50 |
| 無法寫成程式測試（附原因與現行守門） | 218 | 115 |
| 來源沒有記錄修正：仍是洞 | 7 | 4 |
| 可以寫測試，尚未寫 | 85 | 0 |

- 可以寫成程式測試的列（純函式、檔案邏輯、結果檔不變量）：314 列；已有測試 174、判為重複 50、尚未寫 85。
- 已有測試的 177 列中，176 列的測試已證明「拿當初的錯誤版本來跑會失敗」。
- 已有測試的列中，4 列帶有「預期失敗」的測試：測試存在，並顯示當初的修正不完整或問題仍在（仍是洞，見下表）。
- 「無法寫成程式測試」的列是依錯誤類型（求解器／操作程序／文件）歸類的，沒有逐列複核。
- 來源：human_study/DECISIONS.md（FE-101 至 FE-515）；語意稽核報告 11 份、QA_SYSTEM.md、RETRACTED.json、演化倉庫 docs/DECISIONS.md 與 ISSUES.md、兩個倉庫的提交紀錄、工作筆記、AUDIT_TODO、CAPABILITY_GAPS（FE-601 至 FE-792）。

## 測試顯示修正不完整的列（仍是洞）

| 編號 | 路徑 | 標題 | 預期失敗的測試 |
|---|---|---|---|
| FE-121 | 判定 | Seating pins and cage_hold acted on biodisc nodes, not cage | test_v5_h14_decks.py::test_release_hold_acts_on_cage_wall_nodes |
| FE-252 | 判定 | Step-curve dtmax landed before the hold, not in it | test_a4_builders_readers.py::test_time_step_window_gets_its_value |
| FE-258 | 周邊 | Printed 'creep' of the auto-stepper block test is an interpolation artefact | test_a4_builders_readers.py::test_hold_creep_is_zero_for_a_constant_hold_with_the_auto_stepper |
| FE-269 | 周邊 | Hold-test reader was a scratch script; killed arms read as 'running' | test_a4_builders_readers.py::test_every_verification_result_has_its_script_in_the_repository |

## 來源沒有記錄修正的錯誤（仍是洞）

| 編號 | 路徑 | 區域 | 標題 | 來源 |
|---|---|---|---|---|
| FE-621 | 判定 | 判定與指標程式 | T05 lower-bound rule not applied to frictional insertion stops | QA_AUDIT_2026-11-04.md:39 |
| FE-622 | 周邊 | 判定與指標程式 | Pilot-option acceptance rule has no code or result file | QA_AUDIT_2026-11-04.md:55 |
| FE-634 | 判定 | 排程、守門與稽核程式 | PI answers could not be mapped to overwritten option text | QA_AUDIT_2026-11-05.md:33 |
| FE-650 | 判定 | 判定與指標程式 | Analysis files had no generating script and a wrong-clock stamp | QA_AUDIT_2026-11-10.md:70 |
| FE-651 | 周邊 | 排程、守門與稽核程式 | Pilot read-out summaries hand-written, validity flags omitted | QA_AUDIT_2026-11-10.md:74 |
| FE-659 | 判定 | 排程、守門與稽核程式 | 'Dead end' written while pilots were still running | QA_AUDIT_2026-11-11.md:166 |
| FE-740 | 周邊 | 排程、守門與稽核程式 | Evo infrastructure audit findings without recorded fix | E/docs/DECISIONS.md:137 |

## 尚未寫測試的列

| 編號 | 路徑 | 區域 | 標題 | 來源 |
|---|---|---|---|---|
| FE-109 | 周邊 | 模型組裝與重啟程式 | Stiff contact penalty switched on at once over a press-fit overlap | DECISIONS.md:233 |
| FE-110 | 周邊 | 模型組裝與重啟程式 | Friction active during seating caused stick-slip stall | DECISIONS.md:239 |
| FE-111 | 周邊 | 模型組裝與重啟程式 | Per-step cage contacts made runs jump at each step start | DECISIONS.md:245 |
| FE-112 | 周邊 | 模型組裝與重啟程式 | Friction switched on too fast at release start | DECISIONS.md:252 |
| FE-133 | 周邊 | 模型組裝與重啟程式 | Running AL loop kept old settings after a settings change | DECISIONS.md:626 |
| FE-134 | 周邊 | 模型組裝與重啟程式 | Surrogate fit used one torch thread per host core | DECISIONS.md:627 |
| FE-140 | 周邊 | 模型組裝與重啟程式 | AL jobs declared twice the measured memory | DECISIONS.md:657 |
| FE-141 | 周邊 | 模型組裝與重啟程式 | AL proposal blocked although resources were free | DECISIONS.md:658 |
| FE-147 | 周邊 | 模型組裝與重啟程式 | Rigid-prescribed rotation build rejected by FEBio | DECISIONS.md:786 |
| FE-157 | 周邊 | 模型組裝與重啟程式 | Unused unload tail of split windows failed the energy norm | DECISIONS.md:871 |
| FE-207 | 周邊 | 排程、守門與稽核程式 | CMake cache still pointed at the pre-rename repository path | DECISIONS.md:1071 |
| FE-211 | 周邊 | 模型組裝與重啟程式 | Residual jump at t 3 misattributed to the static-dynamic switch | DECISIONS.md:1282; DECISIONS.md:1152; DECISIONS.md:1259 |
| FE-213 | 周邊 | 排程、守門與稽核程式 | Capability-label evidence paths to the evo repository fixed | DECISIONS.md:1377 |
| FE-233 | 周邊 | 模型組裝與重啟程式 | Pilot windows built with an amplitude below the intact ROM | DECISIONS.md:1552; DECISIONS.md:1422 |
| FE-235 | 周邊 | 排程、守門與稽核程式 | Production code existed only in the working tree | DECISIONS.md:1591; DECISIONS.md:1481 |
| FE-309 | 周邊 | 模型組裝與重啟程式 | Restart launches did not record the friction library hash | DECISIONS.md:1778 |
| FE-312 | 周邊 | 排程、守門與稽核程式 | Hold reader showed the extension launch hash on flexion rows | DECISIONS.md:1790 |
| FE-317 | 周邊 | 模型組裝與重啟程式 | h47 stderr was not kept per window | DECISIONS.md:1815 |
| FE-326 | 周邊 | 排程、守門與稽核程式 | h37 R7 production scan did not include physio_fric5 | DECISIONS.md:1832 |
| FE-327 | 周邊 | 模型組裝與重啟程式 | Dead h14 key cage_stick_memory wrote a removed deck parameter | DECISIONS.md:1832 |
| FE-335 | 周邊 | 排程、守門與稽核程式 | h37 full mode crashed in R3 on set-prefixed e07 file names | DECISIONS.md:1873 |
| FE-337 | 周邊 | 模型組裝與重啟程式 | Patch-8 reader library hash was not recorded anywhere | DECISIONS.md:1874; DECISIONS.md:1840; DECISIONS.md:1996 |
| FE-350 | 周邊 | 模型組裝與重啟程式 | h14 gave pilot key physio_dt0 a non-off default | DECISIONS.md:1992 |
| FE-352 | 周邊 | 模型組裝與重啟程式 | Batch worker burned designs on a GPU filled by other users | DECISIONS.md:2000; DECISIONS.md:2008 |
| FE-353 | 周邊 | 排程、守門與稽核程式 | Settings edit invalidated preflights of 17 unstarted batch cases | DECISIONS.md:2009 |
| FE-354 | 周邊 | 排程、守門與稽核程式 | Gate-file rule named files that are not in the fingerprint | DECISIONS.md:2061; DECISIONS.md:2009 |
| FE-362 | 周邊 | 排程、守門與稽核程式 | h37 R17 asserted the withdrawn 't_last >= 3.52' rule | DECISIONS.md:2044; DECISIONS.md:2045 |
| FE-363 | 周邊 | 模型組裝與重啟程式 | h51 batch log showed exit 0 for runs that ended in ERROR | DECISIONS.md:2045; DECISIONS.md:2060 |
| FE-380 | 周邊 | 排程、守門與稽核程式 | qa-auditor scope list missed seven gate files | DECISIONS.md:2136; DECISIONS.md:2135 |
| FE-382 | 周邊 | 模型組裝與重啟程式 | Driver printed DONE with two windows never run (stale preflight) | DECISIONS.md:2181; DECISIONS.md:2210 |
| FE-383 | 周邊 | 模型組裝與重啟程式 | h51 generic mode waited forever on the relG drive gate | DECISIONS.md:2182 |
| FE-384 | 周邊 | 排程、守門與稽核程式 | h37 allow-list matched class prefixes without the trailing slash | DECISIONS.md:2192; DECISIONS.md:2210 |
| FE-391 | 周邊 | 排程、守門與稽核程式 | h37 R10 missed PI-decision entry titles | DECISIONS.md:2210 |
| FE-395 | 周邊 | 排程、守門與稽核程式 | h37 R17 did not know the new superseding set physio_relGr | DECISIONS.md:2229 |
| FE-444 | 周邊 | 模型組裝與重啟程式 | First runner guard (h18 refusal) would block valid insertions | DECISIONS.md:2502; DECISIONS.md:2495 |
| FE-447 | 周邊 | 模型組裝與重啟程式 | Push batch orchestrator rebuilt stale cases with wrong default keys | DECISIONS.md:2529 |
| FE-450 | 周邊 | 模型組裝與重啟程式 | Batch launch serialised by per-run idle-core sampling under a lock | DECISIONS.md:2551; DECISIONS.md:2550 |
| FE-452 | 周邊 | 模型組裝與重啟程式 | Hook decks started with the plate inside the curled finger | DECISIONS.md:2552 |
| FE-453 | 周邊 | 模型組裝與重啟程式 | 'Self-energising ratio' was not a self-locking measure | DECISIONS.md:2552 |
| FE-454 | 周邊 | 模型組裝與重啟程式 | Stage-1b slide direction labels swapped (in = climb) | DECISIONS.md:2555; DECISIONS.md:2559 |
| FE-455 | 周邊 | 排程、守門與稽核程式 | Contact-gap output read 0 on separated facets: 'faces do not open' | DECISIONS.md:2557; DECISIONS.md:2553 |
| FE-456 | 周邊 | 排程、守門與稽核程式 | Endplate rim slope quoted unsigned ('C3 anterior 25 deg') | DECISIONS.md:2558; DECISIONS.md:2554 |
| FE-457 | 周邊 | 模型組裝與重啟程式 | Stage-1b inclined plate lacked the pivot shift | DECISIONS.md:2559; DECISIONS.md:2555 |
| FE-460 | 周邊 | 排程、守門與稽核程式 | Per-endplate slope was the wrong form-fit measure | DECISIONS.md:2562; DECISIONS.md:2558 |
| FE-471 | 周邊 | 排程、守門與稽核程式 | Lane drivers launched without a core-quota check | DECISIONS.md:2628; DECISIONS.md:2604; DECISIONS.md:2680 |
| FE-477 | 周邊 | 排程、守門與稽核程式 | h34 crashed on a window without valid states | DECISIONS.md:2612 |
| FE-488 | 周邊 | 排程、守門與稽核程式 | h59 design-field check did not cover every verdict-source set | DECISIONS.md:2624; DECISIONS.md:2612 |
| FE-494 | 周邊 | 排程、守門與稽核程式 | Push retry rule missed runs that stopped after a few steps | DECISIONS.md:2635; DECISIONS.md:2629 |
| FE-495 | 周邊 | 排程、守門與稽核程式 | Archive tool's 'in use' test misses restart runs | DECISIONS.md:2637 |
| FE-506 | 周邊 | 排程、守門與稽核程式 | Quota check missed a lane between its insertion and window runs | DECISIONS.md:2706 |
| FE-508 | 周邊 | 排程、守門與稽核程式 | Audit part 2: Geometry Compiler void rule fixed (D-38) | DECISIONS.md:2402 |
| FE-510 | 周邊 | 排程、守門與稽核程式 | Audit part 2: mentor selection by lot fixed (D-47) | DECISIONS.md:2402 |
| FE-606 | 周邊 | 排程、守門與稽核程式 | Production build code not committed although log said done | QA_AUDIT_2026-11-04.md:43 |
| FE-609 | 周邊 | 排程、守門與稽核程式 | Invalid wrong-interface e07 outputs left in the live results folder | QA_AUDIT_2026-11-04.md:66 |
| FE-611 | 周邊 | 排程、守門與稽核程式 | Label date was the log-entry time; scripts listed as evidence | QA_AUDIT_2026-11-04.md:78 |
| FE-613 | 周邊 | 排程、守門與稽核程式 | NUM-14 label counts stale; fric3 batch never scanned | QA_AUDIT_2026-11-04.md:80 |
| FE-617 | 周邊 | 排程、守門與稽核程式 | h33 '0 warnings' did not mean labels were current | QA_AUDIT_2026-11-04.md:84 |
| FE-618 | 周邊 | 排程、守門與稽核程式 | Label referenced a check id that did not exist | QA_AUDIT_2026-11-04.md:69 |
| FE-619 | 周邊 | 排程、守門與稽核程式 | Byte-identical rebuild evidence not logged as reconfirmation | QA_AUDIT_2026-11-04.md:85 |
| FE-635 | 周邊 | 排程、守門與稽核程式 | Scorecard stale flags left without reconfirmation for 16 days | QA_AUDIT_2026-11-05.md:108 |
| FE-667 | 周邊 | 模型組裝與重啟程式 | Two validation windows never launched; batch reported DONE | QA_AUDIT_2026-11-13.md:68 |
| FE-668 | 周邊 | 排程、守門與稽核程式 | Class prefix match without slash applied the wrong allow-list | QA_AUDIT_2026-11-13.md:80 |
| FE-669 | 周邊 | 排程、守門與稽核程式 | Audit-due detector missed PI entries whose title lacked 'decision' | QA_AUDIT_2026-11-13.md:83 |
| FE-671 | 周邊 | 判定與指標程式 | Decided constants not yet in code (MU_MAX, grey sub-levels) | QA_AUDIT_2026-11-13.md:92 |
| FE-684 | 周邊 | 排程、守門與稽核程式 | DIV-03 TIED breakdown stale; date stamped ahead of the write | QA_AUDIT_2026-11-17b.md:16 |
| FE-693 | 周邊 | 排程、守門與稽核程式 | Label evidence lists omitted the files their numbers came from | QA_AUDIT_2026-11-17b.md:248 |
| FE-702 | 周邊 | 排程、守門與稽核程式 | Design 'principles' confounded with cage height were stated as independent | QA_AUDIT_2026-11-18.md:102 |
| FE-712 | 周邊 | 排程、守門與稽核程式 | Design-field check covered 1 of 7 tied sets while described as all | QA_AUDIT_2026-11-21.md:91 |
| FE-714 | 周邊 | 排程、守門與稽核程式 | Label cited a log that does not contain the quoted evidence | QA_AUDIT_2026-11-21.md:95 |
| FE-717 | 周邊 | 判定與指標程式 | Silent fallback constant; wrong row count; stale progress note | QA_AUDIT_2026-11-21b.md:25 |
| FE-733 | 周邊 | 排程、守門與稽核程式 | Full QA check crashed unnoticed after result file names changed | h37_qa_check.py:104 (also memory qa-system.md:22; git P 338f01a3) |
| FE-741 | 周邊 | 排程、守門與稽核程式 | Per-family coverage counted replicate rows as independent | E/docs/DECISIONS.md:260 |
| FE-742 | 周邊 | 排程、守門與稽核程式 | Training table held inherited copies of one run | E/docs/DECISIONS.md:251 |
| FE-745 | 周邊 | 排程、守門與稽核程式 | Overhang test accepted 55-degree diagonals against a 45-degree rule | E/docs/DECISIONS.md:315 (overhang) |
| FE-757 | 周邊 | 排程、守門與稽核程式 | Scheduler constants hand-edited in code by an agent | AUDIT_TODO_2026-11-01.md:140 (constants) |
| FE-759 | 周邊 | 排程、守門與稽核程式 | Watchdog restarted a finished loop every 5 minutes | AUDIT_TODO_2026-11-01.md:210 (also CAPABILITY_GAPS_2026-11-02.md:48) |
| FE-760 | 周邊 | 判定與指標程式 | Collector crashed when M_at_target was None | CAPABILITY_GAPS_2026-11-02.md:62 |
| FE-762 | 周邊 | 判定與指標程式 | Result files kept the pre-rename repository path | CAPABILITY_GAPS_2026-11-02.md:61 (also AUDIT_TODO_2026-11-01.md:214) |
| FE-767 | 周邊 | 排程、守門與稽核程式 | Settings edit invalidated 17 unstarted cases; batch driver looped on '0 queued' | memory gate-files-fingerprint.md (a) |
| FE-773 | 周邊 | 排程、守門與稽核程式 | tmux kill-session killed every run that the session's runner had launched | memory sims-autonomous-debug.md (b) |
| FE-774 | 周邊 | 排程、守門與稽核程式 | kill helper's substring match killed the wrong runs | memory sims-autonomous-debug.md (c) |
| FE-779 | 周邊 | 模型組裝與重啟程式 | Batch launcher started jobs on occupied GPUs and lost failed launches | git P 87d3ce0e |
| FE-780 | 周邊 | 模型組裝與重啟程式 | Validation batch waited 36 h behind an unrelated gate | git P 48e33f1a |
| FE-789 | 周邊 | 模型組裝與重啟程式 | Early scheduler / AL fixes (vanished job files, run-dir matching, pre-test stops) | git P b990b358 |
| FE-792 | 周邊 | 排程、守門與稽核程式 | Route-E QA check failed on cases still being built | git P 38cf4a73 (also h37_qa_check.py:439) |

## 已有測試的列

| 編號 | 路徑 | 標題 | 測試 | 抓得到原錯誤 |
|---|---|---|---|---|
| FE-101 | 判定 | FEBio 4 conversion kept the relative sliding-elastic search_radius | test_v5_guards.py::test_relative_search_radius_becomes_an_absolute_length<br>test_v5_guards.py::test_search_radius_property_catches_the_type_only_conversion | 是 |
| FE-102 | 判定 | Refined bone mesh mapped attachment nodes to isolated gmsh points | test_v5_guards.py::test_refined_fsu_surfaces_reference_only_element_nodes | 是 |
| FE-103 | 周邊 | Scheduler ignored the account cgroup memory cap (OOM kill) | test_a2_scheduler.py::test_one_pass_launches_only_what_fits_the_account<br>test_a2_scheduler.py::test_properties_catch_the_original_bugs | 是 |
| FE-105 | 判定 | Push-out direction labels were reversed in the notes | test_v5_h14_decks.py::test_push_label_names_the_direction_of_cage_motion | 是 |
| FE-116 | 周邊 | No checkpoints: service stop lost all running simulations | test_a2_scheduler.py::test_scheduler_start_requeues_interrupted_jobs<br>test_a2_scheduler.py::test_runner_resumes_only_unfinished_checkpoints<br>test_a2_watchdog.py::test_run_is_stopped_only_and_always_after_45_min_without_advance<br>test_a2_scheduler.py::test_properties_catch_the_original_bugs | 是 |
| FE-118 | 判定 | Runs that stopped before the test were scored as design failures | test_v5_labels_logs.py::test_point_that_stopped_before_the_test_is_invalid_and_unscored<br>test_v5_labels_logs.py::test_collect_property_catches_scoring_every_ended_run | 是 |
| FE-121 | 判定 | Seating pins and cage_hold acted on biodisc nodes, not cage | test_v5_h14_decks.py::test_seating_pins_are_cage_wall_nodes<br>test_v5_h14_decks.py::test_release_hold_acts_on_cage_wall_nodes | 是 |
| FE-122 | 判定 | No launch gate checked a case against current code and settings | test_a2_preflight.py::test_only_cases_of_the_current_code_and_settings_launch<br>test_a2_preflight.py::test_properties_catch_the_original_bugs | 是 |
| FE-123 | 判定 | Biodisc filler elements inverted and ended screening runs | test_v5_h14_decks.py::test_biodisc_free_deck_has_no_biodisc_element_face_or_loose_node | 是 |
| FE-127 | 判定 | Preflight judged mesh currency by file mtime | test_a2_preflight.py::test_mesh_is_judged_by_content_not_by_file_date<br>test_a2_preflight.py::test_properties_catch_the_original_bugs | 是 |
| FE-128 | 判定 | Annulus remnant made axial distraction 50-100x too stiff | test_v5_h14_decks.py::test_remnant_free_deck_has_no_remnant_tie_or_loose_node | 是 |
| FE-129 | 判定 | Wrong C3pot.txt column (Mx) read as distraction force Fz | test_a2_eval_bracket.py::test_c3pot_columns_follow_the_declared_data_order<br>test_a2_eval_bracket.py::test_metrics_at_target_from_the_rigid_body_reaction<br>test_a2_eval_bracket.py::test_properties_catch_the_original_bugs | 是 |
| FE-130 | 周邊 | Hung nvidia-smi call froze scheduler launching | test_a2_scheduler.py::test_gpu_query_carries_timeouts_and_a_timeout_does_not_end_the_loop<br>test_a2_scheduler.py::test_cpu_job_is_launched_while_the_gpu_query_keeps_timing_out<br>test_a2_scheduler.py::test_properties_catch_the_original_bugs | 是 |
| FE-132 | 判定 | ISO screening score measured first element inversion, not slip | test_a2_eval_bracket.py::test_friction_score_grows_with_the_load_without_a_ceiling<br>test_a2_eval_bracket.py::test_properties_catch_the_original_bugs | 是 |
| FE-135 | 周邊 | Vanished job file aborted the whole scheduler pass | test_a2_scheduler.py::test_one_pass_launches_only_what_fits_the_account<br>test_a2_scheduler.py::test_properties_catch_the_original_bugs | 是 |
| FE-136 | 判定 | Cases built before a settings change must not resume | test_a2_preflight.py::test_only_cases_of_the_current_code_and_settings_launch<br>test_a2_preflight.py::test_properties_catch_the_original_bugs | 是 |
| FE-137 | 周邊 | claimed_cores counted all pinned cores as busy | test_a2_scheduler.py::test_only_young_runs_claim_their_pinned_cores<br>test_a2_scheduler.py::test_properties_catch_the_original_bugs | 是 |
| FE-138 | 周邊 | Memory headroom 4 GB over-packed runs (4 OOM kills) | test_a2_scheduler.py::test_one_pass_launches_only_what_fits_the_account<br>test_a2_scheduler.py::test_properties_catch_the_original_bugs | 是 |
| FE-139 | 判定 | Stalled runs held slots; no stall detection | test_a2_watchdog.py::test_run_is_stopped_only_and_always_after_45_min_without_advance<br>test_a2_watchdog.py::test_properties_catch_the_original_bugs | 是 |
| FE-142 | 周邊 | Parallel post-processing caused OOM kills beside simulations | test_a2_scheduler.py::test_summary_post_processes_two_runs_at_a_time<br>test_a2_scheduler.py::test_properties_catch_the_original_bugs | 是 |
| FE-143 | 周邊 | Truncated case.feb from a killed build crashed preflight | test_a2_preflight.py::test_only_cases_of_the_current_code_and_settings_launch<br>test_a2_preflight.py::test_truncated_case_file_is_reported_as_failed<br>test_a2_preflight.py::test_properties_catch_the_original_bugs | 是 |
| FE-144 | 周邊 | OOM-killed jobs with wrapper exit 0 were never requeued | test_a2_watchdog.py::test_requeue_follows_the_termination_line_not_the_exit_code<br>test_a2_watchdog.py::test_properties_catch_the_original_bugs | 是 |
| FE-145 | 判定 | Physio moment curves lacked window-start zero: combined loading (I-001) | test_v5_h14_decks.py::test_physio_moment_curves_load_one_direction_at_a_time | 是 |
| FE-148 | 判定 | Rotation amplitude from intact ROM overshot the target 3x | test_v5_h28_retarget.py::test_amplitude_is_the_designs_own_rotation_or_the_ratio_fallback<br>test_v5_h28_retarget.py::test_retarget_properties_catch_the_original_bugs | 是 |
| FE-150 | 判定 | Symmetric stiffness storage dropped non-symmetric joint and contact terms | test_v5_h14_decks.py::test_joint_and_follower_steps_use_a_nonsymmetric_stiffness | 是 |
| FE-151 | 判定 | drive.txt logged literal 0 in the full model | test_a2_eval_bracket.py::test_zero_or_low_drive_series_never_counts_as_reached<br>test_a2_eval_bracket.py::test_no_existing_window_result_rests_on_a_zero_drive_log<br>test_a2_eval_bracket.py::test_properties_catch_the_original_bugs | 是 |
| FE-152 | 周邊 | Scheduler counted host cores, ignoring the 32-core cgroup quota | test_a2_scheduler.py::test_one_pass_launches_only_what_fits_the_account<br>test_a2_scheduler.py::test_properties_catch_the_original_bugs | 是 |
| FE-153 | 判定 | Fallback amplitude too small: windows ended below the target moment | test_v5_h28_retarget.py::test_windows_below_the_target_get_a_larger_capped_amplitude<br>test_v5_h28_retarget.py::test_retarget_properties_catch_the_original_bugs | 是 |
| FE-156 | 判定 | Split restart did not apply window rotation curves (index vs id) | test_v5_h14_decks.py::test_split_window_drive_acts_inside_the_restart_step | 是 |
| FE-158 | 判定 | Dynamic window failing at its first step had no retry | test_v5_split_run.py::test_dynamic_window_failing_before_its_first_step_gets_one_static_retry<br>test_v5_split_run.py::test_h31_properties_catch_the_original_gaps | 是 |
| FE-159 | 周邊 | Disk filled to 0 MB; no free-space check before launching | test_a2_scheduler.py::test_one_pass_launches_only_what_fits_the_account<br>test_a2_scheduler.py::test_properties_catch_the_original_bugs | 是 |
| FE-160 | 周邊 | Zero-byte state file crashed the watchdog every cycle | test_a2_watchdog.py::test_state_file_of_any_content_loads_without_error<br>test_a2_watchdog.py::test_state_file_is_written_atomically<br>test_a2_watchdog.py::test_requeue_follows_the_termination_line_not_the_exit_code<br>test_a2_watchdog.py::test_stall_check_survives_an_emptied_state_file<br>test_a2_watchdog.py::test_properties_catch_the_original_bugs | 是 |
| FE-161 | 周邊 | Watchdog requeued superseded jobs after state restore | test_a2_watchdog.py::test_job_at_the_retry_limit_is_not_requeued<br>test_a2_watchdog.py::test_job_at_the_retry_limit_stays_out_when_the_state_file_is_lost<br>test_a2_watchdog.py::test_requeue_follows_the_termination_line_not_the_exit_code<br>test_a2_watchdog.py::test_properties_catch_the_original_bugs | 是 |
| FE-162 | 判定 | Metrics taken at first step past target scaled with overshoot | test_a2_eval_bracket.py::test_metrics_interpolated_at_target_for_any_sampling<br>test_a2_eval_bracket.py::test_metrics_at_target_from_the_rigid_body_reaction<br>test_a2_eval_bracket.py::test_lerp_is_linear_between_the_bracket_states<br>test_a2_eval_bracket.py::test_properties_catch_the_original_bugs | 是 |
| FE-163 | 判定 | Evaluation batches globbed only p*_gpu* dirs; CPU runs skipped | test_a2_collect_verdicts.py::test_ended_window_dirs_found_with_or_without_gpu_suffix<br>test_a2_collect_verdicts.py::test_merged_verdicts_follow_the_rule_and_name_their_sources<br>test_a2_collect_verdicts.py::test_properties_catch_the_original_bugs | 是 |
| FE-164 | 判定 | Verdicts were merged into hand-made intermediate files | test_a2_collect_verdicts.py::test_merged_verdicts_follow_the_rule_and_name_their_sources<br>test_a2_collect_verdicts.py::test_properties_catch_the_original_bugs | 是 |
| FE-165 | 周邊 | collect_split crashed on sustained = None | test_a2_collect_verdicts.py::test_merged_verdicts_follow_the_rule_and_name_their_sources<br>test_a2_collect_verdicts.py::test_properties_catch_the_original_bugs | 是 |
| FE-166 | 判定 | Duplicate designs counted as distinct and given different verdicts | test_a2_collect_verdicts.py::test_same_design_under_two_ids_gets_one_verdict<br>test_a2_collect_verdicts.py::test_same_design_same_run_set_gets_one_verdict<br>test_a2_collect_verdicts.py::test_design_signature_ignores_run_settings_only<br>test_a2_collect_verdicts.py::test_merged_table_gives_identical_designs_one_verdict<br>test_a2_collect_verdicts.py::test_properties_catch_the_original_bugs | 是 |
| FE-168 | 判定 | h28 retarget read the never-run build dir, kept amplitudes | test_v5_h28_retarget.py::test_never_run_build_directory_never_decides_the_amplitude<br>test_v5_h28_retarget.py::test_retarget_properties_catch_the_original_bugs | 是 |
| FE-169 | 周邊 | Hard-coded repository paths went stale after the folder rename | test_a2_collect_verdicts.py::test_old_folder_names_map_to_the_current_folder<br>test_a2_collect_verdicts.py::test_merged_verdicts_follow_the_rule_and_name_their_sources<br>test_a2_collect_verdicts.py::test_run_tree_path_in_the_merge_scripts_exists<br>test_a2_collect_verdicts.py::test_properties_catch_the_original_bugs | 是 |
| FE-171 | 判定 | Must-point micro-step accepted as the target evaluation state | test_eval_state_filter.py::test_micro_steps_never_used<br>test_eval_state_filter.py::test_properties_catch_the_original_bugs | 是 |
| FE-173 | 判定 | Isolated moment spikes accepted as evaluation states | test_eval_state_filter.py::test_isolated_spike_removed_without_cascade<br>test_eval_state_filter.py::test_clean_ramp_never_loses_states<br>test_eval_state_filter.py::test_properties_catch_the_original_bugs | 是 |
| FE-174 | 判定 | Windows without valid states were not rejected; no class per design | test_v5_split_run.py::test_window_without_valid_states_is_not_reached<br>test_v5_split_run.py::test_window_check_property_catches_a_reader_without_validity | 是 |
| FE-175 | 周邊 | Watchdog kept restarting the finished AL loop | test_a2_watchdog.py::test_done_marker_stops_the_restart_of_a_daemon<br>test_a2_watchdog.py::test_daemon_table_gives_the_al_loop_a_done_marker<br>test_a2_watchdog.py::test_properties_catch_the_original_bugs | 是 |
| FE-176 | 判定 | Moment spike froze the retargeted amplitude in h28 | test_v5_h28_retarget.py::test_isolated_spike_is_dropped_and_nothing_else<br>test_v5_h28_retarget.py::test_isolated_spike_does_not_move_the_retargeted_amplitude<br>test_v5_h28_retarget.py::test_retarget_properties_catch_the_original_bugs | 是 |
| FE-177 | 判定 | Relative mu tolerance applied to near-zero mu values | test_a2_collect_verdicts.py::test_small_absolute_mu_change_is_inside_the_tolerance<br>test_a2_collect_verdicts.py::test_properties_catch_the_original_bugs | 是 |
| FE-178 | 判定 | Unstable window counted as reached or as a lower bound | test_a2_collect_verdicts.py::test_merged_verdicts_follow_the_rule_and_name_their_sources<br>test_a2_collect_verdicts.py::test_properties_catch_the_original_bugs | 是 |
| FE-179 | 判定 | States with rigid-body inertial residual were used for verdicts | test_eval_state_filter.py::test_unbalanced_states_never_used<br>test_eval_state_filter.py::test_properties_catch_the_original_bugs<br>test_a2_eval_bracket.py::test_c3pot_columns_follow_the_declared_data_order | 是 |
| FE-201 | 判定 | Spurious dynamic-residual states used as verdict evaluation states | test_a4_interface_shear.py::test_unbalanced_states_never_enter_the_bracket<br>test_a4_interface_shear.py::test_bracket_property_catches_the_missing_residual_check | 是 |
| FE-202 | 判定 | Window ending in dropped states was not classed unstable | test_a4_split_classes.py::test_unstable_window_rule<br>test_a4_split_classes.py::test_properties_catch_the_original_bugs<br>test_a4_split_classes.py::test_merged_result_files_keep_the_class_invariants<br>test_a4_split_classes.py::test_merged_file_check_catches_the_original_bugs | 是 |
| FE-203 | 周邊 | Active learning proposed designs identical to existing ones | test_a4_builders_readers.py::test_no_proposal_repeats_a_known_design<br>test_a4_builders_readers.py::test_proposal_property_catches_the_missing_comparison | 是 |
| FE-204 | 判定 | Identical designs received different verdicts | test_a4_split_classes.py::test_identical_designs_are_one_group_with_one_verdict<br>test_a4_split_classes.py::test_identical_designs_in_one_run_set_get_one_verdict<br>test_a4_split_classes.py::test_properties_catch_the_original_bugs<br>test_a4_split_classes.py::test_merged_result_files_keep_the_class_invariants<br>test_a4_split_classes.py::test_merged_file_check_catches_the_original_bugs | 是 |
| FE-205 | 判定 | Element inversions attributed to bone; first inverted element is cage_soft | test_a4_builders_readers.py::test_inversions_are_attributed_to_the_first_inverted_block<br>test_a4_builders_readers.py::test_first_block_property_catches_the_count_reading | 是 |
| FE-208 | 判定 | Tied slip bound is not an upper bound in flexion | test_v5_labels_logs.py::test_tied_bound_exceeded_in_flexion_is_not_labelled_conservative | 是 |
| FE-209 | 判定 | fric_compare evaluated the never-run build directory | test_a4_fric_verdict_chain.py::test_design_verdict_follows_the_rule<br>test_a4_fric_verdict_chain.py::test_verdict_properties_catch_the_original_bugs<br>test_a4_fric_verdict_chain.py::test_result_files_keep_the_verdict_invariants<br>test_a4_fric_verdict_chain.py::test_window_rows_point_to_directories_that_ran<br>test_a4_fric_verdict_chain.py::test_result_file_check_catches_the_original_bugs | 是 |
| FE-212 | 判定 | Design passed gate 4 because a failing window was dropped | test_a4_fric_verdict_chain.py::test_design_verdict_follows_the_rule<br>test_a4_fric_verdict_chain.py::test_no_pass_without_both_required_windows<br>test_a4_fric_verdict_chain.py::test_verdict_properties_catch_the_original_bugs<br>test_a4_fric_verdict_chain.py::test_result_files_keep_the_verdict_invariants<br>test_a4_fric_verdict_chain.py::test_result_file_check_catches_the_original_bugs<br>test_a4_split_classes.py::test_tied_pass_needs_the_friction_check<br>test_a4_split_classes.py::test_properties_catch_the_original_bugs<br>test_a4_split_classes.py::test_merged_result_files_keep_the_class_invariants | 是 |
| FE-214 | 判定 | Windows that ended in ERROR were classed as observation gap | test_a4_fric_verdict_chain.py::test_design_verdict_follows_the_rule<br>test_a4_fric_verdict_chain.py::test_verdict_properties_catch_the_original_bugs<br>test_a4_split_classes.py::test_tied_pass_needs_the_friction_check<br>test_a4_split_classes.py::test_properties_catch_the_original_bugs<br>test_a4_split_classes.py::test_merged_result_files_keep_the_class_invariants | 是 |
| FE-215 | 判定 | e07 interface shear evaluated on faces that are no material interface | test_a4_interface_shear.py::test_interface_faces_lie_between_different_material_blocks<br>test_a4_interface_shear.py::test_interface_property_catches_the_mesh_flag | 是 |
| FE-216 | 判定 | Interface-shear mesh-convergence pass retracted | test_v5_labels_logs.py::test_shear_convergence_label_is_not_pass_while_a_variant_is_outside_tolerance | 是 |
| FE-221 | 判定 | Duplicate detection missed five identical-design groups | test_a4_split_classes.py::test_signature_is_the_design_defining_parameters<br>test_a4_split_classes.py::test_identical_designs_are_one_group_with_one_verdict<br>test_a4_split_classes.py::test_properties_catch_the_original_bugs<br>test_a4_split_classes.py::test_merged_result_files_keep_the_class_invariants<br>test_a4_split_classes.py::test_merged_file_check_catches_the_original_bugs | 是 |
| FE-223 | 判定 | Operator-precedence bug in the fric_compare ROM interpolation | test_a4_fric_verdict_chain.py::test_rom_read_out_is_the_interpolated_state<br>test_a4_fric_verdict_chain.py::test_rom_properties_catch_the_original_bugs | 是 |
| FE-224 | 判定 | All 14 computability stops attributed to the release impact | test_a4_fric_verdict_chain.py::test_insertion_stop_phase_follows_the_stop_time<br>test_a4_fric_verdict_chain.py::test_verdict_properties_catch_the_original_bugs | 是 |
| FE-225 | 判定 | e07 ROM-state shear interpolated over rejected states | test_a4_interface_shear.py::test_rom_shear_is_interpolated_over_valid_states<br>test_a4_interface_shear.py::test_shear_property_catches_interpolation_over_all_states | 是 |
| FE-228 | 判定 | Production friction settings existed only in the h28 EXTRA argument | test_a4_launch_guards.py::test_preflight_enforces_the_class_settings<br>test_a4_launch_guards.py::test_pilot_options_and_stray_keys_fail_in_production<br>test_a4_launch_guards.py::test_production_friction_class_locks_its_defining_settings<br>test_a4_launch_guards.py::test_preflight_properties_catch_the_original_gaps<br>test_a4_launch_guards.py::test_guard_properties_catch_the_state_before_the_guards | 是 |
| FE-229 | 判定 | Intact-ROM constants defined in three files | test_a4_launch_guards.py::test_constants_defined_in_several_files_must_agree<br>test_a4_launch_guards.py::test_intact_rom_constants_agree_today<br>test_a4_launch_guards.py::test_guard_properties_catch_the_state_before_the_guards | 是 |
| FE-232 | 判定 | Gate-file edit commented out the interpolation fraction | test_a4_fric_verdict_chain.py::test_rom_read_out_is_the_interpolated_state<br>test_a4_fric_verdict_chain.py::test_rom_properties_catch_the_original_bugs<br>test_a4_fric_verdict_chain.py::test_result_files_keep_the_verdict_invariants<br>test_a4_fric_verdict_chain.py::test_result_file_check_catches_the_original_bugs | 是 |
| FE-234 | 判定 | Gate 4 applied the intact-ROM point to every window | test_a4_fric_verdict_chain.py::test_design_verdict_follows_the_rule<br>test_a4_fric_verdict_chain.py::test_eval_point_function<br>test_a4_fric_verdict_chain.py::test_verdict_properties_catch_the_original_bugs<br>test_a4_fric_verdict_chain.py::test_result_files_keep_the_verdict_invariants<br>test_a4_fric_verdict_chain.py::test_result_file_check_catches_the_original_bugs | 是 |
| FE-243 | 判定 | h28 skipped the build and left stale window amplitudes | test_a4_launch_guards.py::test_window_amplitude_must_equal_params_and_class<br>test_a4_launch_guards.py::test_preflight_refuses_a_stale_window_amplitude<br>test_a4_launch_guards.py::test_preflight_properties_catch_the_original_gaps<br>test_a4_launch_guards.py::test_guard_properties_catch_the_state_before_the_guards | 是 |
| FE-244 | 判定 | h24 preflight compared case.feb only, not the window restarts | test_a4_launch_guards.py::test_preflight_refuses_any_file_that_differs_from_a_rebuild<br>test_a4_launch_guards.py::test_preflight_refuses_a_stale_window_amplitude<br>test_a4_launch_guards.py::test_preflight_properties_catch_the_original_gaps | 是 |
| FE-245 | 判定 | NUM-17 statement 'only the amplitude differs' was wrong | test_v5_labels_logs.py::test_identical_inputs_are_never_described_as_differing_in_amplitude<br>test_v5_labels_logs.py::test_retraction_check_catches_a_bare_withdrawn_statement | 是 |
| FE-246 | 判定 | NUM-11 claim of 0.1 % agreement does not hold | test_v5_labels_logs.py::test_gpu_cpu_agreement_label_is_not_pass_beyond_its_threshold | 是 |
| FE-247 | 判定 | PHY-01 value not reproducible: 15 of 19, not 18 of 22 | test_v5_labels_logs.py::test_phy01_value_and_state_follow_the_comparison_file | 是 |
| FE-249 | 判定 | Figure showed a duplicate run in the pass zone | test_a4_builders_readers.py::test_figure_shows_identical_inputs_as_one_design_at_its_worst<br>test_a4_builders_readers.py::test_figure_property_catches_per_run_plotting | 是 |
| FE-252 | 判定 | Step-curve dtmax landed before the hold, not in it | test_a4_builders_readers.py::test_time_step_window_gets_its_value<br>test_a4_builders_readers.py::test_time_step_window_property_can_be_met<br>test_a4_builders_readers.py::test_time_step_window_property_catches_the_original_curve<br>test_a4_builders_readers.py::test_solver_logs_follow_the_next_point_reading | 是 |
| FE-253 | 判定 | Conclusion 'density is the cause' retracted: confounded with increments | test_v5_labels_logs.py::test_density_conclusion_appears_only_as_retracted<br>test_v5_labels_logs.py::test_retraction_check_catches_a_bare_withdrawn_statement | 是 |
| FE-254 | 判定 | Count of over-limit windows used the ROM state for flexion | test_a4_fric_verdict_chain.py::test_result_files_keep_the_verdict_invariants<br>test_a4_fric_verdict_chain.py::test_result_file_check_catches_the_original_bugs | 是 |
| FE-258 | 周邊 | Printed 'creep' of the auto-stepper block test is an interpolation artefact | test_a4_builders_readers.py::test_hold_creep_property_can_be_met<br>test_a4_builders_readers.py::test_hold_creep_is_zero_for_a_constant_hold_with_the_auto_stepper | 是 |
| FE-260 | 周邊 | Hold pilots recomputed the insertion and never reached the hold | test_a4_launch_guards.py::test_restart_arms_start_from_one_checkpoint<br>test_a4_launch_guards.py::test_restart_pilot_properties_catch_the_original_gaps | 是 |
| FE-264 | 周邊 | Pilot wave launched on the unfixed library | test_a4_launch_guards.py::test_launch_record_carries_the_library_hash<br>test_a4_launch_guards.py::test_restart_pilot_properties_catch_the_original_gaps | 是 |
| FE-265 | 周邊 | Patch switch log lines were filtered out of the log | test_a4_launch_guards.py::test_production_logs_carry_no_pilot_switch<br>test_a4_launch_guards.py::test_guard_properties_catch_the_state_before_the_guards | 是 |
| FE-269 | 周邊 | Hold-test reader was a scratch script; killed arms read as 'running' | test_a4_builders_readers.py::test_run_status_follows_the_termination_line<br>test_a4_builders_readers.py::test_killed_run_is_not_reported_as_running<br>test_a4_builders_readers.py::test_every_verification_result_has_its_script_in_the_repository<br>test_a4_builders_readers.py::test_writer_check_catches_a_result_from_a_scratch_script | 是 |
| FE-302 | 判定 | Window with dropped stiffness entries was not marked invalid | test_v5_guards.py::test_restart_window_is_valid_iff_no_stiffness_entry_was_dropped<br>test_v5_guards.py::test_window_validity_property_catches_the_unrecorded_drops | 是 |
| FE-315 | 判定 | Rerun scope 142 windows counted checkpoints that do not exist | test_v5_split_run.py::test_restart_sources_are_the_usable_checkpoints_whatever_the_dir_name<br>test_v5_split_run.py::test_restart_source_property_catches_the_original_scans | 是 |
| FE-319 | 判定 | h48 sources() missed 13 runs in bare pNNN directories | test_v5_split_run.py::test_restart_sources_are_the_usable_checkpoints_whatever_the_dir_name<br>test_v5_split_run.py::test_restart_source_property_catches_the_original_scans | 是 |
| FE-322 | 判定 | mu_req field had 94 rows for 149 designs | test_v3_shear_split_field.py::test_field_table_has_one_row_per_design_of_the_merged_verdict<br>test_v3_shear_split_field.py::test_field_design_list_is_the_union_of_every_verdict_source<br>test_v3_shear_split_field.py::test_properties_catch_the_original_bugs | 是 |
| FE-329 | 判定 | Pilot could be launched with the production FEBio binary | test_v5_split_run.py::test_launch_record_names_binary_library_and_switches<br>test_v5_split_run.py::test_h18_properties_catch_the_original_gaps | 是 |
| FE-330 | 判定 | Interface-shear gate e07 scanned only the superseded fric3 windows | test_v3_shear_split_field.py::test_shear_result_files_of_different_sets_never_collide<br>test_v3_shear_split_field.py::test_shear_program_scans_every_verdict_set_in_the_verdict_order<br>test_v3_shear_split_field.py::test_shear_gate_reads_the_window_the_friction_verdict_uses<br>test_v3_shear_split_field.py::test_properties_catch_the_original_bugs | 是 |
| FE-332 | 判定 | Log scan read a kept failed-attempt log, not case.log | test_v3_fric_functions.py::test_window_status_is_read_from_case_log_only<br>test_v3_fric_functions.py::test_properties_catch_the_original_bugs | 是 |
| FE-344 | 判定 | fric_compare let a superseded row win when the new window was missing | test_v3_fric_verdict_data.py::test_verdict_follows_the_windows_on_record<br>test_v3_fric_verdict_data.py::test_no_superseded_row_holds_a_slot_unflagged<br>test_v3_fric_verdict_data.py::test_checks_catch_the_original_errors | 是 |
| FE-345 | 判定 | Summary count '89 windows' counted the same window once per set | test_v3_fric_functions.py::test_summary_counts_never_exceed_the_number_of_windows<br>test_v3_fric_functions.py::test_properties_catch_the_original_bugs | 是 |
| FE-349 | 判定 | Launch gate accepted a process key the settings class does not carry | test_v5_guards.py::test_preflight_refuses_a_pilot_key_the_class_does_not_carry<br>test_v5_guards.py::test_pilot_key_properties_catch_the_original_gaps | 是 |
| FE-351 | 判定 | Law-shift margin file had no generator script | test_v3_readout_methods.py::test_law_shift_margin_is_an_observed_shift<br>test_v3_readout_methods.py::test_fallback_margin_in_use_is_regenerated_from_the_result_files<br>test_v3_readout_methods.py::test_properties_catch_the_original_bugs | 是 |
| FE-355 | 判定 | fric_compare NameError: re imported after its first use | test_v3_fric_functions.py::test_pipeline_scripts_bind_every_module_level_name_before_use<br>test_v3_fric_functions.py::test_properties_catch_the_original_bugs | 是 |
| FE-356 | 判定 | Insertion-stopped scan overwrote designs that had window rows | test_v3_fric_verdict_data.py::test_insertion_stopped_records_never_replace_designs_with_window_rows<br>test_v3_fric_verdict_data.py::test_checks_catch_the_original_errors | 是 |
| FE-357 | 判定 | No record for a process-G insertion that stopped before the windows | test_v3_fric_verdict_data.py::test_insertion_stopped_records_never_replace_designs_with_window_rows<br>test_v3_fric_verdict_data.py::test_stopped_process_g_insertions_have_a_verdict_record<br>test_v3_fric_verdict_data.py::test_checks_catch_the_original_errors | 是 |
| FE-358 | 判定 | Placeholder rows had no case_dir; locking scan read path 'None' | test_v3_fric_functions.py::test_missing_window_log_is_reported_not_read_as_clean<br>test_v3_fric_functions.py::test_first_increment_pattern_is_found_in_the_rows_own_log<br>test_v3_fric_verdict_data.py::test_every_row_names_its_run_directory<br>test_v3_fric_functions.py::test_properties_catch_the_original_bugs<br>test_v3_fric_verdict_data.py::test_checks_catch_the_original_errors | 是 |
| FE-359 | 判定 | Fallback margin measured on one population applied to another | test_v3_fric_functions.py::test_fallback_margin_is_at_least_the_shift_measured_on_its_source<br>test_v3_fric_verdict_data.py::test_fallback_margin_is_the_margin_of_its_source<br>test_v3_fric_functions.py::test_properties_catch_the_original_bugs<br>test_v3_fric_verdict_data.py::test_checks_catch_the_original_errors | 是 |
| FE-360 | 判定 | 'Soft-face locking' design class retracted: failure was run-to-run variability | test_v3_fric_verdict_data.py::test_identical_decks_carry_one_design_level_class<br>test_v3_fric_verdict_data.py::test_checks_catch_the_original_errors | 是 |
| FE-361 | 判定 | First-increment rule vetoed the production-law fallback | test_v3_fric_verdict_data.py::test_fallback_is_decided_by_the_production_law_row_only<br>test_v3_fric_verdict_data.py::test_checks_catch_the_original_errors | 是 |
| FE-376 | 判定 | Scorecard without FAIL was read as 'label values current' | test_v5_labels_logs.py::test_label_whose_evidence_changed_is_stale<br>test_v5_labels_logs.py::test_evidence_staleness_property_catches_a_label_only_reader<br>test_v5_labels_logs.py::test_evidence_staleness_property_can_be_met | 是 |
| FE-378 | 判定 | Read-out took the drive moment from the joint file only | test_v3_readout_methods.py::test_route_e_window_reads_the_drive_moment_from_the_pot_reaction<br>test_v3_readout_methods.py::test_properties_catch_the_original_bugs | 是 |
| FE-381 | 判定 | Byte-identical decks received different verdicts | test_v3_fric_verdict_data.py::test_identical_decks_carry_one_result<br>test_v3_shear_split_field.py::test_replicate_agreement_compares_like_with_like<br>test_v3_fric_verdict_data.py::test_checks_catch_the_original_errors | 是 |
| FE-385 | 判定 | Winner selection ignored whether a row reached an evaluation point | test_v3_fric_verdict_data.py::test_a_row_that_reached_an_evaluation_point_holds_the_slot<br>test_v3_fric_verdict_data.py::test_checks_catch_the_original_errors | 是 |
| FE-386 | 判定 | Inheriting replicate kept its own not-computable keys at top level | test_v3_fric_verdict_data.py::test_identical_decks_carry_one_result<br>test_v3_fric_verdict_data.py::test_checks_catch_the_original_errors | 是 |
| FE-393 | 判定 | Entry wrongly said the force residual still filters under route E | test_v3_readout_methods.py::test_residual_filter_does_what_the_code_text_says<br>test_v3_readout_methods.py::test_properties_catch_the_original_bugs | 是 |
| FE-394 | 判定 | Fallback margin basis did not state its use on route-E windows | test_v3_fric_verdict_data.py::test_fallback_margin_is_the_margin_of_its_source<br>test_v3_fric_verdict_data.py::test_checks_catch_the_original_errors | 是 |
| FE-398 | 判定 | p109 counted in both process populations (insertion_process a list) | test_v3_fric_verdict_data.py::test_insertion_process_comes_from_the_required_windows<br>test_v3_fric_verdict_data.py::test_checks_catch_the_original_errors | 是 |
| FE-400 | 周邊 | collect_split design record lacked window_drive provenance | test_v3_shear_split_field.py::test_design_records_carry_the_window_provenance<br>test_v3_shear_split_field.py::test_properties_catch_the_original_bugs | 是 |
| FE-404 | 判定 | Unified replicate member kept stale grey keys | test_v3_fric_verdict_data.py::test_identical_decks_carry_one_result<br>test_v3_fric_verdict_data.py::test_grey_designs_carry_the_analysis_only_note<br>test_v3_fric_verdict_data.py::test_checks_catch_the_original_errors | 是 |
| FE-405 | 判定 | Fail verdict set by run-to-run noise at the 0.55 limit | test_v3_fric_verdict_data.py::test_identical_decks_carry_one_result<br>test_v3_fric_verdict_data.py::test_checks_catch_the_original_errors | 是 |
| FE-406 | 判定 | Boundary-grey rule could soften a fail on the 1 mm any-direction limit | test_v3_fric_verdict_data.py::test_identical_decks_carry_one_result<br>test_v3_fric_verdict_data.py::test_checks_catch_the_original_errors | 是 |
| FE-407 | 周邊 | h37 R20 only noted a stale replicate-agreement file | test_v3_shear_split_field.py::test_r20_does_not_pass_a_stale_agreement_file<br>test_v3_shear_split_field.py::test_properties_catch_the_original_bugs | 是 |
| FE-408 | 周邊 | e07 shear rows lacked window_drive provenance | test_v3_shear_split_field.py::test_shear_windows_carry_their_window_drive<br>test_v3_shear_split_field.py::test_properties_catch_the_original_bugs | 是 |
| FE-409 | 判定 | replicates.consistent was a tautological True after unification | test_v3_fric_verdict_data.py::test_identical_decks_carry_one_result<br>test_v3_fric_verdict_data.py::test_checks_catch_the_original_errors | 是 |
| FE-413 | 判定 | Boundary-grey list used |posterior| and caught an anterior read-out | test_v3_fric_verdict_data.py::test_identical_decks_carry_one_result<br>test_v3_fric_verdict_data.py::test_checks_catch_the_original_errors | 是 |
| FE-416 | 判定 | e07 max-to-ROM shear left out the ROM state itself | test_v3_shear_split_field.py::test_shear_maximum_up_to_the_rom_includes_the_rom_state<br>test_v3_shear_split_field.py::test_properties_catch_the_original_bugs | 是 |
| FE-420 | 判定 | window_dt did not halve the hold step: half-step test was not one | test_v5_labels_logs.py::test_half_step_arm_takes_half_steps_in_the_hold | 是 |
| FE-422 | 判定 | Shear ranking let a single-window value top the list | test_v3_shear_split_field.py::test_shear_ranking_puts_complete_read_outs_first<br>test_v3_shear_split_field.py::test_properties_catch_the_original_bugs | 是 |
| FE-423 | 判定 | Shear check used the pooled group value; two rankings disagreed | test_v3_shear_split_field.py::test_both_shear_rankings_use_the_designs_own_read_out<br>test_v3_shear_split_field.py::test_properties_catch_the_original_bugs | 是 |
| FE-424 | 判定 | Surrogate flexion target was mislabelled | test_v5_guards.py::test_surrogate_target_is_the_quantity_the_verdict_judges<br>test_v5_guards.py::test_surrogate_target_property_catches_the_posterior_flexion_target | 是 |
| FE-429 | 判定 | Stopped-insertion inventory missed bare run directories | test_v5_split_run.py::test_stopped_inventory_counts_every_design_whatever_the_dir_name<br>test_v5_split_run.py::test_stopped_property_catches_the_one_pattern_scan | 是 |
| FE-436 | 判定 | T19 / e06 friction read-outs taken at the drive-end bracket | test_v3_readout_methods.py::test_secondary_read_outs_use_the_verdict_evaluation_time<br>test_v3_readout_methods.py::test_obs01_rows_are_read_at_the_verdict_evaluation_point<br>test_v3_readout_methods.py::test_properties_catch_the_original_bugs | 是 |
| FE-441 | 判定 | Push-out force from stress recovery under-read the reaction | test_v3_readout_methods.py::test_push_out_force_on_record_is_the_contact_equilibrium<br>test_v3_readout_methods.py::test_properties_catch_the_original_bugs | 是 |
| FE-443 | 判定 | Scheduler path ran route-E classes on the production binary | test_v5_split_run.py::test_route_e_class_gets_no_window_without_its_binary_and_switches<br>test_v5_split_run.py::test_h31_properties_catch_the_original_gaps | 是 |
| FE-445 | 判定 | Cycle read-out baseline was the first window log row (t 3.55) | test_v3_readout_methods.py::test_cycle_baseline_is_the_state_at_the_window_start<br>test_v3_readout_methods.py::test_properties_catch_the_original_bugs | 是 |
| FE-448 | 判定 | h18 could launch a case whose preflight had gone stale | test_v5_split_run.py::test_stale_preflight_is_rechecked_and_a_failing_case_is_not_launched<br>test_v5_split_run.py::test_h18_properties_catch_the_original_gaps | 是 |
| FE-461 | 判定 | Push force of stopped runs reported as peak, not lower bound | test_v3_readout_methods.py::test_push_peak_of_a_stopped_run_is_a_lower_bound<br>test_v3_readout_methods.py::test_properties_catch_the_original_bugs | 是 |
| FE-464 | 判定 | Friction-demand numbers came from an e03 run whose summary failed | test_v3_readout_methods.py::test_friction_demand_document_quotes_the_table_of_record<br>test_v3_readout_methods.py::test_properties_catch_the_original_bugs | 是 |
| FE-466 | 判定 | ASTM stiffness fit swept yielded states in | test_v3_readout_methods.py::test_bench_stiffness_is_the_slope_before_yield<br>test_v3_readout_methods.py::test_bench_stiffness_is_fitted_over_the_linear_states_only<br>test_v3_readout_methods.py::test_properties_catch_the_original_bugs | 是 |
| FE-467 | 判定 | Production friction decks ran mu 0.35; the PI decision says 0.3 | test_v3_fric_functions.py::test_every_window_set_has_one_friction_coefficient_and_one_rank<br>test_v3_fric_verdict_data.py::test_friction_coefficient_is_on_record_per_window_and_flagged_when_not_official<br>test_v3_fric_verdict_data.py::test_window_mu_equals_the_coefficient_of_its_run_directory<br>test_v3_fric_verdict_data.py::test_checks_catch_the_original_errors | 是 |
| FE-468 | 判定 | Unusable mu 0.3 window fell back silently to the mu 0.35 result | test_v3_fric_verdict_data.py::test_friction_coefficient_is_on_record_per_window_and_flagged_when_not_official<br>test_v3_fric_verdict_data.py::test_checks_catch_the_original_errors | 是 |
| FE-469 | 判定 | mu03_not_run test ignored the 1 mm any-direction limit | test_v3_fric_verdict_data.py::test_friction_coefficient_is_on_record_per_window_and_flagged_when_not_official<br>test_v3_fric_verdict_data.py::test_checks_catch_the_original_errors | 是 |
| FE-470 | 判定 | Half-step check arm did not change the steps the solver took | test_v5_labels_logs.py::test_small_step_cycle_arm_takes_smaller_steps_than_the_reference | 是 |
| FE-472 | 判定 | Unusable mu 0.3 row displaced the fallback and turned designs OPEN | test_v3_fric_verdict_data.py::test_a_row_that_reached_an_evaluation_point_holds_the_slot<br>test_v3_fric_verdict_data.py::test_fallback_is_decided_by_the_production_law_row_only<br>test_v3_fric_verdict_data.py::test_checks_catch_the_original_errors | 是 |
| FE-473 | 判定 | obs01 result cache reused mu 0.35 read-outs for mu 0.3 windows | test_v3_readout_methods.py::test_mu03_window_never_reuses_the_cached_read_out_of_another_set<br>test_v3_readout_methods.py::test_two_sources_of_one_window_never_share_a_cached_read_out<br>test_v3_readout_methods.py::test_properties_catch_the_original_bugs | 是 |
| FE-474 | 判定 | Replicate agreement mixed windows of different friction coefficients | test_v3_shear_split_field.py::test_replicate_agreement_knows_the_mu_of_every_set<br>test_v3_shear_split_field.py::test_replicate_agreement_compares_like_with_like<br>test_v3_shear_split_field.py::test_properties_catch_the_original_bugs | 是 |
| FE-475 | 判定 | Friction-FAIL designs stayed in the PASS class with a flag only | test_v3_shear_split_field.py::test_class_pass_needs_a_friction_pass<br>test_v3_shear_split_field.py::test_properties_catch_the_original_bugs | 是 |
| FE-479 | 判定 | Pilot-key guard blind to a falsy value (window_max_ups = 0) | test_v5_guards.py::test_pilot_key_is_set_unless_absent_none_or_false<br>test_v5_guards.py::test_preflight_refuses_a_pilot_key_the_class_does_not_carry<br>test_v5_guards.py::test_r7_flags_a_falsy_pilot_value_in_the_common_settings<br>test_v5_guards.py::test_r7_flags_a_truthy_pilot_value_in_the_common_settings<br>test_v5_guards.py::test_pilot_key_properties_catch_the_original_gaps | 是 |
| FE-482 | 判定 | mu_req_field still used MU_REAL 0.35 after mu 0.3 became official | test_v3_shear_split_field.py::test_field_table_ratio_uses_the_official_friction_coefficient<br>test_v3_shear_split_field.py::test_field_program_reads_the_official_mu_and_warns_when_it_cannot<br>test_v3_shear_split_field.py::test_properties_catch_the_original_bugs | 是 |
| FE-483 | 判定 | propose_round fixation score still used MU_REAL 0.35 | test_v5_guards.py::test_every_scorer_uses_the_official_friction_coefficient | 是 |
| FE-484 | 判定 | mu_req_field fell back silently when mu_official could not be read | test_v3_shear_split_field.py::test_field_program_reads_the_official_mu_and_warns_when_it_cannot<br>test_v3_shear_split_field.py::test_properties_catch_the_original_bugs | 是 |
| FE-489 | 判定 | Verdict windows did not all carry the mu of their own set | test_v3_fric_functions.py::test_every_window_set_has_one_friction_coefficient_and_one_rank<br>test_v3_fric_verdict_data.py::test_verdict_follows_the_windows_on_record<br>test_v3_fric_verdict_data.py::test_friction_coefficient_is_on_record_per_window_and_flagged_when_not_official<br>test_v3_fric_verdict_data.py::test_window_mu_equals_the_coefficient_of_its_run_directory<br>test_v3_fric_verdict_data.py::test_checks_catch_the_original_errors | 是 |
| FE-490 | 判定 | h37 R19 did not check the mu 0.3 verdict-source sets | test_v5_guards.py::test_every_verdict_source_with_route_e_law_is_checked_by_r19 | 是 |
| FE-497 | 周邊 | Edit turned 'RANK = {...}' into a comment: pipeline NameError | test_v3_fric_functions.py::test_pipeline_scripts_bind_every_module_level_name_before_use<br>test_v3_fric_functions.py::test_no_statement_is_hidden_behind_a_comment<br>test_v3_fric_functions.py::test_properties_catch_the_original_bugs | 是 |
| FE-501 | 判定 | Cycle peak read at nearest state, with a too-small noise floor | test_v3_readout_methods.py::test_cycle_peak_is_the_extreme_and_does_not_depend_on_the_time_steps<br>test_v3_readout_methods.py::test_properties_catch_the_original_bugs | 是 |
| FE-504 | 判定 | Fine-mesh shear check compared two different material layouts | test_v3_readout_methods.py::test_mesh_check_counts_only_pairs_of_the_same_material_layout<br>test_v3_readout_methods.py::test_properties_catch_the_original_bugs | 是 |
| FE-505 | 判定 | Shear mesh check read the horizontal interface class only | test_v3_readout_methods.py::test_mesh_check_counts_only_pairs_of_the_same_material_layout<br>test_v3_readout_methods.py::test_properties_catch_the_original_bugs | 是 |
| FE-507 | 判定 | Stale scorecard rows hid partial states | test_v5_labels_logs.py::test_date_only_reconfirmation_hides_a_same_day_edit<br>test_v5_labels_logs.py::test_every_reconfirmed_date_is_a_full_timestamp | 是 |
| FE-511 | 判定 | h37 R21 did not cover label-side programs | test_v5_guards.py::test_r21_flags_estimator_outputs_in_any_verdict_or_label_program<br>test_v5_guards.py::test_r21_property_catches_the_ops_only_check | 是 |
| FE-608 | 判定 | Radial-mix exclusion applied last, not regardless of other gates | test_x4_verdict_chain.py::test_exclusion_is_the_first_cause_after_the_tied_screening<br>test_x4_verdict_chain.py::test_exclusion_property_catches_the_exclusion_applied_last<br>test_x4_verdict_chain.py::test_merged_file_puts_every_excluded_design_in_the_exclusion_class | 是 |
| FE-616 | 判定 | Restriction R03 still in force while friction results eliminated designs | test_x4_verdict_chain.py::test_superseded_restriction_cites_its_decision_and_friction_verdicts_are_provisional | 是 |
| FE-633 | 判定 | R13 passed silently when the params file was missing | test_x4_h37_guards.py::test_missing_params_file_is_a_failure_and_the_property_catches_the_silent_pass<br>test_x4_h37_guards.py::test_material_map_is_never_homogenised | 是 |
| FE-653 | 判定 | PHY-05 label not regenerated after verdict rerun (hand-typed window counts) | test_x4_capability_labels.py::test_label_is_stale_when_its_evidence_file_is_newer<br>test_x4_capability_labels.py::test_evidence_staleness_property_can_be_met | 是 |
| FE-662 | 判定 | Inherited verdict kept the donor-less 'not computable' flags | test_x4_verdict_chain.py::test_no_decided_design_carries_a_not_computable_flag<br>test_v3_fric_verdict_data.py::test_identical_decks_carry_one_result | 是 |
| FE-666 | 判定 | Drive provenance and snap disclosure missing from verdict file | test_x4_verdict_chain.py::test_every_verdict_window_row_carries_its_provenance | 是 |
| FE-676 | 判定 | DIV-03 TIED label stale; h33 compares component mtime only | test_x4_capability_labels.py::test_label_is_stale_when_its_evidence_file_is_newer<br>test_x4_capability_labels.py::test_evidence_staleness_property_can_be_met<br>test_x4_capability_labels.py::test_evidence_staleness_property_catches_the_component_only_rule | 是 |
| FE-701 | 判定 | Compiler void rule tested total void, not the through-void | test_x4_design_tools.py::test_void_rule_is_evaluated_on_the_connected_through_region<br>test_x4_design_tools.py::test_void_property_catches_the_total_void_rule | 是 |
| FE-704 | 判定 | Check stamped 'pass' while its evidence run was still computing | test_x4_capability_labels.py::test_pass_labels_rest_on_runs_that_had_ended | 是 |
| FE-708 | 判定 | Official friction coefficient not propagated to dependent constants | test_x4_design_tools.py::test_official_friction_coefficient_is_used_everywhere_it_is_restated<br>test_v3_shear_split_field.py::test_field_program_reads_the_official_mu_and_warns_when_it_cannot<br>test_v3_shear_split_field.py::test_field_table_ratio_uses_the_official_friction_coefficient | 是 |
| FE-715 | 判定 | Integrity checks skipped the official sets because their names say 'pilot' | test_x4_h37_guards.py::test_every_verdict_set_is_scanned_whatever_its_name | 是 |
| FE-721 | 判定 | Insertion value read from the t = 0 state | test_x4_verdict_chain.py::test_insertion_value_property_catches_the_t0_state<br>test_a4_interface_shear.py::test_rom_shear_is_interpolated_over_valid_states | 是 |
| FE-727 | 判定 | Estimator fitted |posterior| in flexion against the posterior limits | test_x4_design_tools.py::test_estimator_targets_are_the_quantities_the_verdict_compares<br>test_x4_design_tools.py::test_target_property_catches_the_absolute_posterior<br>test_x4_design_tools.py::test_latest_estimator_targets_equal_the_signed_verdict_read_outs | 是 |
| FE-729 | 判定 | Guard: builder edits could change production decks unnoticed | test_x4_h37_guards.py::test_builder_edit_that_changes_the_golden_deck_fails<br>test_x4_h37_guards.py::test_golden_property_catches_a_builder_nobody_rebuilds | 是 |
| FE-730 | 判定 | Guard: cage material map must not be homogenised | test_x4_h37_guards.py::test_material_map_is_never_homogenised<br>test_x4_h37_guards.py::test_block_property_catches_a_deck_nobody_checks<br>test_x4_h37_guards.py::test_production_samples_keep_one_block_per_material | 是 |
| FE-731 | 判定 | Decision written, code not changed (evaluation point) | test_x4_h37_guards.py::test_audit_is_due_after_any_decision_or_gate_change<br>test_x4_h37_guards.py::test_due_property_catches_a_decision_without_a_code_check | 是 |
| FE-737 | 判定 | Flat-face assumption under-estimated required friction up to 7.5x | test_x4_curved_face_friction.py::test_flat_face_of_any_orientation_gives_the_traction_ratio<br>test_x4_curved_face_friction.py::test_curved_cylinder_patch_gives_the_shear_to_pressure_ratio<br>test_x4_curved_face_friction.py::test_property_catches_the_flat_face_assumption | 是 |
| FE-758 | 判定 | No per-window integrity record: silent errors found days later | test_x4_runners.py::test_window_record_mirrors_the_log_and_counts_only_valid_states<br>test_x4_runners.py::test_window_record_property_catches_a_raw_reached_flag<br>test_x4_runners.py::test_window_records_exist_for_every_verdict_window_and_sampled_split_run | 是 |
| FE-761 | 判定 | Amplitude re-targeting froze on a spike read as 'reached' | test_x4_runners.py::test_retarget_reads_the_run_directory_and_ignores_spikes<br>test_x4_runners.py::test_despike_drops_an_isolated_spike_and_nothing_else<br>test_x4_runners.py::test_retarget_property_catches_the_build_dir_and_the_spike | 是 |
| FE-776 | 判定 | Amplitude re-targeting read the never-run build directory | test_x4_runners.py::test_retarget_reads_the_run_directory_and_ignores_spikes<br>test_x4_runners.py::test_retarget_property_catches_the_build_dir_and_the_spike | 是 |
| FE-793 | 判定 | Shift check skipped on mu 0.3 windows that did not compute | test_v6_fric_flags.py::test_not_computable_windows_carry_the_shift_flag<br>test_v6_fric_flags.py::test_shift_flag_property_catches_the_old_rule | 是 |
| FE-794 | 判定 | Same-day PI decision with an approximate heading time not flagged for audit | test_x4_h37_guards.py::test_decision_heading_with_an_approximate_time_counts<br>test_x4_h37_guards.py::test_approximate_time_property_catches_the_date_only_reading | 是 |
| FE-795 | 判定 | Pooled same-set results ordered by moment, not by the most conservative mu_squeeze | test_a2_collect_verdicts.py::test_pooled_same_set_pick_is_most_conservative<br>test_a2_collect_verdicts.py::test_most_conservative_pick_property_catches_the_moment_order | 是 |
| FE-796 | 判定 | Tied compression read-outs of whole runs never read again after the read-out rule changed | test_a2_collect_verdicts.py::test_tied_caches_are_not_older_than_their_read_program<br>test_a2_collect_verdicts.py::test_merge_stops_on_a_read_out_older_than_its_read_program<br>test_a2_collect_verdicts.py::test_cache_age_property_catches_a_cache_read_before_the_rule | 是 |
| FE-797 | 周邊 | Window step-size override shortened the window (step count kept) | test_v5_h14_decks.py::test_window_step_override_keeps_the_window_length | 是 |
| FE-798 | 周邊 | Ledger 'blocks' entry written as text, not as a [check, configuration] pair | test_capability_registry.py::test_blocks_entry_written_as_text_is_caught<br>test_capability_registry.py::test_no_row_behind_an_open_finding_is_marked_pass | 未證明 |
| FE-799 | 判定 | The pass list and the computable-rate label ignored the 8-cycle necessary condition | test_x6_cycle_gate.py::test_pass_needs_steady_or_settling_8_cycles<br>test_x6_cycle_gate.py::test_cycle_gate_property_catches_the_original_bug<br>test_x6_cycle_gate.py::test_merged_pass_list_applies_the_8_cycle_condition<br>test_x6_cycle_gate.py::test_merged_cycle_check_catches_the_original_bug | 是 |
| FE-800 | 判定 | Pass list checked the compression limits on the tied model only | test_x9_compression_under_friction.py::test_pass_needs_compression_to_hold_under_friction<br>test_x9_compression_under_friction.py::test_compression_gate_property_catches_the_original_bug<br>test_x9_compression_under_friction.py::test_identical_designs_fail_together<br>test_x9_compression_under_friction.py::test_merged_file_has_no_pass_that_fails_compression_under_friction<br>test_x9_compression_under_friction.py::test_merged_file_check_catches_a_wrong_pass | 是 |
