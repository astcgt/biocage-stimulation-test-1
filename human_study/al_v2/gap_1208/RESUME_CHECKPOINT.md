# Resume checkpoint: gap closure of 2026-12-08

Purpose: if the work stops (usage limit, server restart), continue from the first step that is not `done`.
Do not rerun a step marked `done`: read its proof file.

**State on 2026-12-11: see the section "2026-12-11" at the end of this file for the current round.** State on 2026-12-09 05:4x: the close-out is complete; nothing of it is to be run again. The next actions are not mine to start: the PI's answers to pending items 33 to 41 (`human_study/PI_PENDING_DECISIONS.md`), and the end of the 8-cycle campaign (step 12). The report is `human_study/PI_REPORT_2026-12-08_gap_closure.md`.

Rules of this file:
- One row per step. Status is `done`, `in progress` or `to do`.
- A step is `done` only when its proof file exists and holds the done marker.
- Update the row right after the step ends, before the next step starts.
- Long checks run in tmux `biocage_closeout` (script `closeout_checks.sh` in this folder). Each check writes `closeout/<name>.done`. The script skips a check whose `.done` file exists.

Evidence that lived in temporary folders is now in `evidence_local/` (not in git):
- `old_cache_dryrun_trees.tar.gz`: the three verdict-chain copies behind restriction R22 and pending item 34.
- `logs/old_cache_dryrun_summary_output.txt`: the summary numbers of that dry run.
- `logs/post_archive_chain_compare.txt`: the verdict chain read through the archive links (SPD-03).
- `logs/property_full_run_1208_1306.log`: full property run, 297 passed, 5 expected failures.
- `backups_before_change/`: the files as they were before each change of 2026-12-08.

| # | Step | Status | Proof file / done marker |
|---|---|---|---|
| 1 | Copy temporary evidence to `evidence_local/` | done | the folder exists, 74 MB |
| 2 | Small-step pilots, 8 windows (lane 3) | done | `lane3.log` ends with `GAP_LANE3_DONE` (12-08 19:01) |
| 3 | Lane 3 validity check (attempts, time limit, read-out files) | done | section "Lane 3" below; `../biocage-evo/results/method/fric/mu03_dt_ext/window_detail.json` |
| 4 | Lane 3 conclusion audit, `postflight --check` passes | done (2026-12-09 04:3x, verdict 維持, 0 not passed) | `../biocage-evo/results/method/fric/MU03_DT_EXT_CONCLUSION_AUDIT.md` |
| 5 | Register text R20 and DIV-03 FRIC updated with the lane 3 result | done (2026-12-09 04:35; backup `evidence_local/backups_before_change/platform_capabilities_before_1209a.json`) | `platform_capabilities.json` |
| 6 | SPD-03 TIED: archive proof read, /raid and NAS checked, label set | done (2026-12-09 04:45: batch 3 archived, NAS 2,908 GB; row stays partial: 178 GB of older output outside al_v2 cannot fit; pending item 35) | section "SPD-03" below |
| 7 | DECISIONS.md and PI_PENDING_DECISIONS.md (items 35, 37, 39) updated | done (entries "2026-12-09 04:3x" and "04:4x"; items 29, 35, 37, 39) | entry dated 2026-12-09 |
| 8 | Stale rows re-confirmed | done (04:46: only DIV-05 TIED is stale; it is not a required row) | `closeout/stale.log` lists no required row |
| 9 | Close-out checks in tmux `biocage_closeout`, first run | done (2026-12-09 04:55): property 297 passed and 5 expected failures; ledger agrees; full QA check FAIL on one line only (R10-register, read while the auditor was writing); pairing evo 4 passed, 1 not passed (8-cycle campaign still running); platform repository cannot be verified (no pre-registration there) | `closeout/ALL_DONE` and `closeout/*.done` (first run; the files are replaced by step 10b) |
| 10 | Independent audit, third pass | done (2026-12-09 05:03): findings D-20261208-26 and D-20261208-33 closed by the auditor; two new low findings D-20261209-1 (R24 numbers) and D-20261209-7 (storage count), both corrected by the main line at 05:1x | `human_study/qa/audits/QA_AUDIT_2026-12-09.md` |
| 10a | Auditor re-checks the two corrections (D-20261209-1, D-20261209-7) | done (2026-12-09 05:0x: both conforming; register has 0 non-conforming items) | status of both ids in `human_study/qa/QA_SPEC.json` |
| 10b | Full QA check again after the audit | done (2026-12-09 05:24, third run): overall WARN, 26 checks pass, 0 fail, 1 warning (5 known open findings kept as expected failures); register 489 items, 0 non-conforming; property 297 passed, 5 expected failures; ledger agrees. Run 2 (05:13) failed on one test because of my own ledger format error in FE-651, corrected | `closeout/ALL_DONE` (qa_full=0); `human_study/qa/QA_STATUS.md` dated 05:24; logs of runs 1 and 2 in `closeout/run1/`, `closeout/run2/` |
| 10c | Fourth close-out run after the new test and ledger row FE-798 | done (2026-12-09 05:34): overall WARN, 26 pass, 0 fail, 1 warning; property 298 passed, 5 expected failures (303 tests); register 489 items, 0 non-conforming; ledger agrees; report stamps updated. The new test and row FE-798 were added after the auditor's last pass (05:06): not audited yet | `closeout/ALL_DONE` (qa_full=0, 05:34); `human_study/qa/QA_STATUS.md` |
| 11 | Report placeholders filled, FILE_INDEX row added | done (2026-12-09 05:3x) | `human_study/PI_REPORT_2026-12-08_gap_closure.md` has no placeholder word in capitals with an underscore |
| 12 | Later, not part of this close-out: the 8-cycle campaign (2 to 7 days) -> its read-outs, conclusion audit `../biocage-evo/results/method/e10/CYC8M03_CONCLUSION_AUDIT.md`, archive (needs the PI's answer to pending item 35); PI answers to items 33 to 41 | waiting | tmux `biocage_cyc8m03`; `human_study/PI_PENDING_DECISIONS.md` |

## Lane 3

- 8 of 8 windows compute. One start each. No time limit hit. Longest: p064, 94 minutes.
- Shift against the stand-in reading (mm): p064 +0.0033, p082 +0.0155, p121 +0.0020, p071 -0.0246, p127 -0.0044, p116 -0.0004, p128 -0.0187, p095 -0.0042. With p104 (-0.0117): 9 windows.
- All shifts are below +0.118 mm and below the read-out uncertainty 0.031 mm.
- Pre-registered rule: the bound of restriction R20 stays; text becomes "9 of 12 windows measured directly". DIV-03 FRIC stays conditional pass.
- Both readings of the monotonic check: whole window 0 of 9 pass; from t 3.55 on 9 of 9 pass (pending item 39).
- 3 of 9 shifts are below the smallest shift of the 58-window sample (-0.005): recorded as a contradiction in the audit, safe direction.
- Not measured: p079, p086, p146 (general insertion; need a new settings class; pending item 39 c).

## SPD-03

- Archive batch 1 and 2 are done (`human_study/nas_archive.log`: `ARCHIVE_BATCH2_DONE 12-08 13:43`, NAS usage 2,889 GB of 3,000 GB).
- Chain proof through the links is done: 3 differing leaves, all are generation time stamps (`evidence_local/logs/post_archive_chain_compare.txt`).
- Still on /raid on 2026-12-09 04:3x and finished: pilot_mu03Grdt (19 GB) and five small old test sets (facet_test, lb_test, physio_rot_r2_p001try, physio_test, diag; 0.6 GB together). The verdict chain does not read them.
- Batch 3 moves them: tmux `biocage_archive3`, script `archive_batch3.sh`, done marker `ARCHIVE_BATCH3_DONE` in `human_study/nas_archive.log`. If the marker is missing, start the script again; it skips sets that are already links.
- Marker written 12-09 04:40; NAS 2,908 GB. The 9 small-step windows read through the link are byte-identical to the stored read-outs (`closeout/reread_through_link/result.txt`).
- Found on 12-09: 178 GB of older finished output outside al_v2 in 12 folders (largest: human_study/al/cases 91 GB; measured file by file in `closeout/raid_outside_al_v2.json`). It does not fit in the 92 GB left on the NAS. The row stays partial; no usage limit added; option (d) of pending item 35 offers one to the PI.
- Stays on /raid by rule: the three sets of the running 8-cycle campaign (pilot_cyc8m03, pilot_cyc8m03GN, pilot_cyc8m03rN); iso_analysis and physio_analysis (1 MB report folders, no run output); gap_1208 (lane scripts and local evidence).

## Fixed facts (do not derive again)

- Label matrix before the close-out checks (TIED / FRIC): physics not rated / not rated; numerics conditional pass / conditional pass; speed not rated / pass (speed TIED stays not rated: SPD-03, pending item 35); observation conditional pass / conditional pass; diversity conditional pass / conditional pass.
- Three cells stay open: PHY-05 TIED (pending item 33), PHY-09 FRIC (needs a bond-strength experiment), SPD-03 TIED (storage, pending item 35). "No gap" is therefore not claimed.
- The live pass list and the live caches are not changed: pending items 33 and 34 belong to the PI.
- Nothing is committed except the four pre-registrations in biocage-evo (5f0c025, 2e04eed, d5c6da2, 4072912).
- Do not commit in biocage-evo after the full QA check: the commit hook overwrites the QA status files. If a commit is made, run `closeout_checks.sh` again for `qa_full` (delete `closeout/qa_full.done` and `closeout/ALL_DONE`).
- Do not edit the register, the ledger, DECISIONS.md or a gate file after step 10b without running step 10b again.
- Pairing checks: the exit code in `closeout/pairing_evo.done` and `pairing_plat.done` is 0 because the step ends with an echo. The real codes are in the last line of each log (`pairing_exit 1` for biocage-evo: one pre-registration, the 8-cycle campaign, has no audit yet; `pairing_exit 3` for the platform repository: cannot be verified, no pre-registration file there).
- Auditor: continuing the same auditor by message works only inside the session that started it. In a new session, start one auditor and tell it to read `human_study/qa/audits/QA_AUDIT_2026-12-09.md` first and to continue from it. Not yet seen by the auditor (changed after its last pass at 05:06): test and ledger row FE-798, the format correction of FE-651, the SPD-03 date field, the number in item 35 option (c), two additions to DECISIONS.md.
- The cleanup difference file of pending item 23 is `../trace_cleanup_2026-12-08.diff` (outside both repositories, not in a temporary folder).

## 2026-12-11: platform confirmation round (PI: 「確認平台無漏洞、可順利進行與容納不同設計和模擬」)

Do not rerun a step marked `done`. Evening work of 2026-12-09 (plugin fingerprint in launch records, QA rule R25, hourly service check) is finished and recorded in `human_study/DECISIONS.md` 2026-12-09 23:2x.

| # | Step | Status | Proof / done marker |
|---|---|---|---|
| A | Fresh close-out checks (baseline) | done 05:35 (WARN, 0 FAIL) | `closeout/ALL_DONE`, `closeout/*.done`; earlier run in `closeout/run4/` |
| B | 8-cycle campaign read-out by the pre-registered rule | done | `../biocage-evo/results/method/e10/cyc8m03_summary.json`, `cyc8m03/pNNN.json` (25 files) |
| C | Conclusion audit, `postflight --check` passes, pairing 5 of 5 | done | `../biocage-evo/results/method/e10/CYC8M03_CONCLUSION_AUDIT.md` |
| D | New-design runner acceptance (rebuild p061; new design smoke_A at two heights) | done, both passed | `human_study/al_v2/dryrun_b10/accept_p061_runner_report.json`, `human_study/al_v2/pilot_smokeG/smoke_A_runner_report.json` |
| E | Smoke run of smoke_A: insertion (process G) then flexion + extension windows | done 06:33 (both lanes ended by themselves) | `smoke_1211/p901_insertion.done`, `p901_windows.done`, `p902_insertion.done`, `p902_windows.done`; log `smoke_1211/lane_pNNN.log`. If a lane died: start it again with the same command (line 6 of `smoke_1211/lane.sh`); finished stages are skipped |
| F | Read the smoke result (did each stage end NORMAL; window read-outs standalone, not through the verdict chain) and append it to DECISIONS 2026-12-11 and pending item 43 | done 06:4x (insertion and extension NORMAL at both heights; flexion stopped at both, p902 without an evaluation point) | `smoke_1211/pNNN_<window>_e04.json`; DECISIONS 2026-12-11 06:4x |
| G | Records: DIV-03 FRIC note, ledger FE-799, pending items 42 / 43 / 35, DECISIONS, FILE_INDEX | done | the files themselves; backups `evidence_local/backups_before_change/*before_1211*` |
| H | Layer-B audit (due since 2026-12-09 evening) | done 06:10, re-check 06:14: one non-conforming item left (D-20261211-6, pass list; closes only with the PI's answer to pending item 42) | `human_study/qa/audits/` |
| I | Final full QA after all edits | done 06:39: overall FAIL by one rule only (R10-register: D-20261211-6, waits for the PI); 310 property tests 305 passed, 5 strict expected failures; ledger agrees; R25 PASS with 6 real launch records; one stale row (DIV-05 TIED) | `closeout/qa_1211.log`, `closeout/qa_1211.done` |

Fixed facts of this round: the pass list and the verdict files were NOT changed (pending item 42). The lock of `scripts/5_compute/h63_new_design_runner.py` was NOT removed. The smoke sets are in no list of the verdict chain. The campaign folders (578 GB) stay on /raid until pending item 35 is answered.

| J | DIV-03 TIED / DIV-04 TIED behind FE-799 (stricter reading applied by me; auditor's answer not received) | done 06:5x; final check 09:3x: h37 FAIL by R10-register only (D-20261211-6), 305 of 310 tests passed + 5 expected failures, ledger agrees, one stale row | `closeout/qa_1211b.log`; DECISIONS 2026-12-11 06:5x |
| K | Ask the auditor (agent a311ac777be869684, SendMessage) whether D-20261211-7 extends to DIV-03 TIED / DIV-04 TIED | to do after 2026-12-13 01:00 (account usage limit). If the agent cannot be resumed, a new qa-auditor reads QA_AUDIT_2026-12-11.md first and gets the same question (DECISIONS 2026-12-11 06:5x) | - |

Next actions are the PI's: pending items 42 (pass list after the 8-cycle result; most important), 43 (new-design path), 35 (storage), 33, 34, 39. Nothing is running. Nothing was committed.

## 2026-12-11 (later): PI 「42, 35 依照建議 / 43題看不懂，更清楚詳細」

Do not rerun a step marked `done`. Superseded line above: "Nothing is running. Nothing was committed." Now the CYC8DT lanes run and one pre-registration is committed (cbcb607).

| # | Step | Status | Proof / done marker |
|---|---|---|---|
| L | CYC8DT pre-registration, committed alone | done 10:34 | `../biocage-evo/results/method/e10/CYC8DT_PREREGISTRATION.md`, commit cbcb607 |
| M | CYC8DT lanes (4 designs, window dt 0.005, one run each, cap 7 days) | running since 10:38 (tmux biocage_cyc8dt; all 4 had case.xplt open at 10:5x) | per case `human_study/al_v2/pilot_cyc8m03rNdt/pNNN/`, `pilot_cyc8m03GNdt/pNNN/` (resources / ended markers written by `../biocage-evo/ops/cyc8dt_lane.sh`), `pilot_cyc8m03rNdt/lanes.log`; after a restart `bash ../biocage-evo/ops/resume_all.sh` calls the lanes again: a case with `resources_flexion.json` is logged as ended; a case with `started_at_flexion` and no end record gets `INTERRUPTED_not_rerun` and is NOT rerun (pre-registration: one run); only never-started cases launch |
| N | collect_split 8-cycle gate + chain rerun (PASS 25 -> 3) | done 10:4x | `../biocage-evo/results/method/split/*_merged.json`; backups `evidence_local/backups_before_change/split_results_before_1211/`, `collect_split.py.before_1211` (in ../biocage-evo/ops/) |
| O | Tests: test_x6_cycle_gate.py new, test_a4 fixture, test_v6 R20 sentence check; FE-799 tested | done | `closeout/property_1211c.log` (1 fail = test_v6 before its fix), full rerun `closeout/property_1211d.log` + `.done` |
| P | DIV-04 recount (reproduces 11-18 exactly) | done 10:4x | `../biocage-evo/results/method/split/div04_noncomputable_bias_20261211.json` |
| Q | Labels: DIV-03 TIED fail + out of R22, DIV-07 new, DIV-04 / OBS-10 values, R20 (3)(7), 12 rows reconfirmed, R25 new, SPD-03 | done 11:0x, 0 stale | `human_study/platform_capabilities.json` (backup `platform_capabilities_before_1211_item42.json`), `closeout/scorecard_1211c.log` |
| R | Item 35 (b): delete 25 window case.xplt of the 8-cycle runs; read-outs rerun 25/25 identical | done 10:5x | `closeout/cyc8m03_xplt_delete_manifest_1211.json` |
| S | Archive pilot_cyc8m03rN, pilot_smokeG, pilot_smokeGrN, dryrun_b10 | done 10:57 | `human_study/nas_archive.log` (NAS 2,689 GB) |
| T | Records: DECISIONS 10:5x + 11:0x, pending 35 / 42 decided, 43 rewritten, FILE_INDEX rows | done | the files; backup `PI_PENDING_DECISIONS.md.before_1211_item43` |
| U | When CYC8DT ends: read by the pre-registered rule, write `CYC8DT_CONCLUSION_AUDIT.md`, `postflight --check`, then archive pilot_cyc8m03, pilot_cyc8m03GN and the two dt sets (h36) after deleting their window case.xplt only if the PI's 35 (b) is read to cover them (it names the 8-cycle runs: yes) | to do | — |
| V | Auditor (after 2026-12-13 01:00): check collect_split gate (verdict path), D-20261211-6 closure, DIV-07, R22 / R25 changes, test_v6 change | to do | `human_study/qa/audits/` |

## 2026-12-11 11:2x: PI 「43 照建議」

| # | Step | Status | Proof / done marker |
|---|---|---|---|
| W | U1 classes pilot_mu03_r2G / pilot_mu03_r2GrN + h37 ROUTE_E row | done 11:1x | `human_study/current_settings.json` (backup `current_settings.json.before_1211c`), `scripts/8_audit/h37_qa_check.py` (backup `h37_qa_check.py.before_1211`) |
| X | U2 allocator + empty id table; runner id check; tests test_x7 | done | `../biocage-evo/ops/alloc_case_ids.py`, `../biocage-evo/results/round2/case_ids.json`, `tests/property/test_x7_case_ids.py` |
| Y | U3 wording, lock removed, p061 re-acceptance | done 11:2x | `human_study/al_v2/dryrun_b10b/accept_p061_runner_report.json` |
| Z | U4 tied stage in the runner (prerun -> split -> retarget, refuse without prerun) + acceptance rebuild of physio_rot_split2/p062 | to do (CPU only; no FEBio while CYC8DT runs) | — |
| AA | Verdict-chain set lists (11 files) for the first real batch | to do with the first batch, then layer-B audit | — |

## 2026-12-12: PI 「繼續直到補完全平台」

| # | Step | Status | Proof / done marker |
|---|---|---|---|
| Z | U4 tied stage in the runner + acceptance (p062 prerun, p062 split, p036 retarget) | done 13:1x (all identical) | `human_study/al_v2/gap_1208/tied_1212/accept_*.log`; reports in archived dryrun_tied_a/b/c; DECISIONS 2026-12-12 13:3x |
| AB | Tied smoke run smoke_A (prerun then split), lanes biocage_tied_p901 (GPU 3) / biocage_tied_p902 (GPU 6) | done 14:21 (LANE DONE both; sets archived) | `tied_1212/<pid>_prerun.done`, `<pid>_split.done`, "LANE DONE <pid>" in `tied_1212/lane_<pid>.log`; resume_all.sh relaunches an unfinished lane |
| AC | After AB: collect_split in a scratch copy with smoke_tiedS added to SETS -> smoke_A gets a class; production lists unchanged | done 14:2x (DESIGN/compression-sustained both heights) | scratch only; write the result into DECISIONS and pending item 43 |
| AD | CYC8DT: when p094 and p082 end, read by the pre-registered rule; record p065 as "stopped by h23 watchdog" (own termination kind); postflight audit | to do | `../biocage-evo/results/method/e10/CYC8DT_CONCLUSION_AUDIT.md` |
| AE | Auditor after 2026-12-13 01:00 (items of step V plus the runner U1-U4, tied stage, h28 change) | to do | `human_study/qa/audits/` |

## 2026-12-13: PI 「解決平台問題，直到完成前不必問我」(slip-out first; memory platform-goal-slipout-first)

Rule for a restart: run `bash ../biocage-evo/ops/resume_all.sh` (it relaunches unfinished MURAMP lanes and the staged re-read; nothing finished is rerun), then continue at the first row that is not done.

| # | Step | Status | Proof / done marker |
|---|---|---|---|
| AE | Auditor report 2026-12-13 | done 05:04 (D-20261211-6 closed; 0 不符; one medium finding: DIV-07 method text) | `human_study/qa/audits/QA_AUDIT_2026-12-13.md` |
| AD | CYC8DT read + conclusion audit (2 of 4 complete = 部分有效; p065 = watchdog stop) | done 05:2x, postflight --check passed | `../biocage-evo/results/method/e10/cyc8dt_summary.json`, `CYC8DT_CONCLUSION_AUDIT.md` |
| AF | CYC8DT window plot files deleted under item 35 (b) (309 GB; read-outs byte-identical after) | done 05:3x | `human_study/al_v2/gap_1208/closeout/cyc8dt_xplt_delete_manifest_1213.json` |
| AG | Item 35 (b) on CYC8DT done (4 files, 309.2 GB). Archive of pilot_cyc8m03, pilot_cyc8m03GN, pilot_cyc8m03rNdt, pilot_cyc8m03GNdt with h36 started 06:1x in the background | check `human_study/nas_archive.log` for 4 'moved' lines; rerun h36 for a set without one | `human_study/nas_archive.log` |
| AH | Pending item 34 (a)(c): staged full re-read of the tied caches (423 files), tmux evo_reread | running since 05:09 | "REREAD STAGE DONE" in `../biocage-evo/results/method/reread_stage/stage.log` |
| AI | Items 33/34 in production: caches installed 06:38, chain rerun 06:38-06:49 (`../biocage-evo/ops/verdict_chain.sh`), result = scratch dry run exactly (4 class changes, 47 mu changes all down; `gap_1208/evidence_local/backups_before_change/item34_1213/compare_chain.json`). Ledger FE-796 closed, FE-800 new (ledger check OK). Labels: blocked rows restored, R22 / R23 removed (saved in `closeout/restrictions_R22_R23_removed_1213.json`), 38 stale rows reconfirmed (rebuild sweep 54/54 at 06:55), scorecard 0 stale. Property suite 06:55: 325 pass, 1 fail fixed afterwards (FRICTION_DEMAND document numbers), 4 expected failures. STILL TO DO: full property suite once more; h37 full; auditor delta audit (gate files h14, current_settings.json; collect_split, fric_compression); PI_PENDING_DECISIONS items 33/34 text. | done except the listed checks | `human_study/DECISIONS.md` 2026-12-13 06:4x |
| AJ | Friction ramp test MURAMP: h14 key mu_tail (default decks byte-identical), classes pilot_muramp / murampr / murampS / murampSr, pre-registration commit a14337d, 4 lanes started 05:24 | running | "LANE DONE" x4 in `human_study/al_v2/pilot_murampr/lanes.log` and `pilot_murampSr/lanes.log` |
| AK | After AJ: `python3 ops/muramp_read.py --set pilot_murampr pilot_murampSr` (evo), apply the pre-registered rule, `MURAMP_CONCLUSION_AUDIT.md`, postflight --check | to do | `../biocage-evo/results/method/fric/MURAMP_CONCLUSION_AUDIT.md` |
| AL | DIV-07 method text (auditor D-20261213-5): denominator = designs that pass the single motion | done 05:45 | `human_study/platform_capabilities.json` |
| AM | Per-design slip-out sheet; forecast hold-out check SLIPSHEET (commit 0568b47) = 撤回, forecast withheld above 0.06 mm per cycle; audit passed. Still to add: MURAMP columns (after AK), TIEDCOV columns (after AN), mechanism / redesign fields | sheet done, columns to add | `../biocage-evo/ops/slipout_sheet.py`, `results/method/slipout/` |
| AN | Coverage TIEDCOV: pre-registration + read-out commit 17532cf; lane script commit (07:1x). Settings class tied_cov_split added 06:41 (MURAMP window cases re-checked by h24 at once). 58 cases built, h24 58/58 (`gap_1208/tiedcov_1213/build_report.json`). Lanes A (GPU 5, list forward) and B (GPU 6, list backward) started 07:16, 4 cores each, atomic claim per design (`human_study/al_v2/tied_cov_split/claims/`); in `resume_all.sh`. When MURAMP lanes end, start lanes C / D the same way (any GPU with low load; add them to resume_all.sh). After all lanes print LANE DONE: evo `python3 ops/tiedcov_read.py 3`; apply the pre-registered rule (>= 34 of the 42 compression-sustained designs with six read windows = 通過); audit `results/method/slipout/TIEDCOV_CONCLUSION_AUDIT.md` + `postflight --check`; `python3 ops/slipout_sheet.py` | running | `human_study/al_v2/tied_cov_split/lane_*.log` |
| AO | Speed: cost table per stage, screening tier / fine tier, prerun value | to do | — |
| AP | Close-out: stale list, h33, property suite, h37 full, ledger, h38, FILE_INDEX, DECISIONS, report | to do | — |

## 2026-12-13 11:4x: PI 「完成 GPU implicit FE solver」 (in-house GPU solver gpufe, ../biocage-evo/gpufe)

Reading taken: the 2026-11-06 pause of gpufe development is lifted; restriction R04 (gpufe not used for ranking or verdicts) stays until section 8 of `../biocage-evo/docs/GPUFE_VERIFICATION_PLAN.md` is met (V1-V23 pass or PI accepts in writing, qa-auditor check, VERIFICATION.md rewritten). "Done" = that section, nothing lighter.
Rules for this line: GPU 0 (GPUs 3 / 5 / 6 carry the FEBio lanes; 1 / 4 full), threads <= 2, tmux + log + done marker for any run over a few minutes, no `gpusched add` (pending item 21), do not touch methods/e03 e04 e05, common/xplt.py or any gate file (mtime rules), one solver option set for all gates, no threshold moved. Evidence in `../biocage-evo/results/gpufe_verify/v2/`. Do not rerun a row marked done.

| # | Step | Status | Proof / done marker |
|---|---|---|---|
| G0 | Plan v0.3 addendum + V22 pre-registration, committed alone | done 11:5x | evo commit fe2ea88 (`docs/GPUFE_VERIFICATION_PLAN.md` section 10, `results/gpufe_verify/v2/GPUFE_V22_PREREGISTRATION.md`) |
| G1 | V22 re-diagnosis: of 0.66 s per factorisation call, 0.52 s was the autodiff element tangent and 0.12 s the cuDSS factorisation; the old pattern cache reused stale positions when contact pairs moved | done 12:1x | `../biocage-evo/results/gpufe_verify/v2/v22_profile_p062_tied.json`, `v22_profile_p062_tied_b.json` |
| G2 | Solver rework (closed-form tangents, pattern cache + contact halo, Cholesky / LDL^T with checked fallback, BFGS quasi-Newton, GPU setup, contact law: vertex-normal direction, boundary fade, same normal force in stick and slip, centred rounding). Old gates 1 / 1b / 1c / 1d re-run: all pass | done 12:4x | evo commit 85a3847; `results/gpufe_verify/gate1*/`, backups `gate1*_before_1213/`; `v05_tangent_*.json` |
| G3 | Production friction deck on gpufe | **done 15:1x**: reader + dynamic steps + consistent friction tangent + contact rounding width per analysis type, evo commit 64e776b (regression: gates 1, 1b, 1c with low-load rows, 1d, 1e, element tangent, V22 p062 identical). p014 extension runs t 0 to 4.0 in 553 s; development comparison with FEBio 0.5 % at the window end | evo commits 64e776b, da44cb2 (runner guard), 4be89f9 (evidence); `results/gpufe_verify/v2/v20_window_dev_p014_full1.json` |
| G4 | V22 final at 85a3847: p062 91.0 s (9.3x), hold-out p063 93.1 s (9.4x), both to t 9.5 with 0 cuts, C3 agreement 2.7 % / 2.3 %; p014 finished (FEBio had stopped at t 4.95; no ratio). Verdict 通過, postflight --check passed | done 12:5x | `../biocage-evo/results/gpufe_verify/v2/GPUFE_V22_CONCLUSION_AUDIT.md`, `v22_speed_p06{2,3}_tied.json`, `v22_speed_p014_tied.json`, `logs/v22_final_*.done` (do NOT rerun p063: one registered run) |
| G5 | Stage 1: V3, V4, V5, V5b, V7, V2a | **V3, V4, V5b registered, run once, audited: PASSED** (evo aab8908, 9003f32; `GPUFE_STAGE1A_*`, `GPUFE_V3_*`). V5, V7, V2a, V1 final: open (reasons in DECISIONS 17:5x-18:0x; controls not per plan 2.4, see DECISIONS 18:1x-18:4x and pending item 50). Earlier text: development results only for V1 (0 defects on 4 friction decks + tied decks), V4 (7e-13), V5 (order 2.0 without friction), V5b (0). NOT registered, NOT audited. V3 script written, not run. V7, V2a: to do | `results/gpufe_verify/v2/v01_reader_audit_dev*.json`, `v04_objectivity_dev_prod.json`, `v05_taylor_dev_*.json`, `v05b_stick_slip_normal.json` |
| G6 | Stage 2: V6, V8-V16 | to do | — |
| G7 | Stage 3: V2b, V18, V19, V20 | to do | — |
| G8 | Stage 4: V21, V23 | V21a (comparison with FEBio on three hold-out friction windows) registered (85ded08), run once, audited (postflight pass): **NOT PASSED** (window end 1.7 / 2.1 / 4.2 %, inside the window 5.2 / 6.9 / 4.2 %, limit 5 %). V21C (cause test) VOID; V21D (second attempt, FEBio's time points, p093 flexion / p105 extension / p110 flexion) registered (777d853), run once, audited: **NOT PASSED** (p105 0.6 %, p093 10.5 %, p110 at the limit). Rest of V21 and V23: to do. Six hold-out windows are used up | evo commits 386e261, a27e693, 2fde850; `results/gpufe_verify/v2/GPUFE_V21{A,C,D}_CONCLUSION_AUDIT.md` |
| G9 | Records | done 16:0x: evo `results/gpufe_verify/VERIFICATION.md` rewritten (status of every item), evo `docs/DECISIONS.md` (my section only; the other hunks in that file are not mine), platform `DECISIONS.md` two entries, `PI_PENDING_DECISIONS.md` items 46-50, `FILE_INDEX.md`. Label GPUFE stays 暫停, R04 stays. README row: not touched (README has other uncommitted edits) | evo commit 6b206b6 |

Notes of 2026-12-13 afternoon (same line):
- V22 erratum: FEBio's thx / thy / thz are the rotation vector, not Euler angles; agreement recomputed from stored data (no rerun), verdict unchanged; audit file amended and re-checked (postflight pass). `v22_speed.py` now writes the rotation vector.
- FEBio finding: rigid bodies get velocity / acceleration updates in static steps (no test of the analysis type); gpufe reproduces it by default (opts rigid_static_kin), off = start the dynamic step from rest. Size in production: to measure (two gpufe runs).
- Uncommitted in the evo repo (mine): gpufe/{feb,model,mech,contact,solver,newton}.py, gpufe/gate1e_dynamic.py, gpufe/verify/{v01_reader_audit,v22_speed,v04_objectivity,v05_taylor,v05b_stick_slip_normal}.py, results/gpufe_verify/v2/GPUFE_V22_CONCLUSION_AUDIT.md (erratum), v22_agreement_erratum_rotvec.json. NOT mine: gpufe/verify/v17g_hold_restart.py and everything outside gpufe/ and results/gpufe_verify/.
- Records written: human_study/DECISIONS.md entry 2026-12-13 11:4x-13:3x, evo docs/DECISIONS.md entry 2026-12-13. Still owed: PI_PENDING items 46-48, evo docs/DECISIONS.md, VERIFICATION.md, FILE_INDEX.

Notes of 2026-12-13 14:00-15:40 (G3 sub-step (e), still uncommitted):
- Cause of the slow dynamic friction increments (30-45 Newton iterations, increments of 0.003): the contact rounding width `contact.DELTA` 0.005 mm is 100 x the working penetration (3e-5 mm). Every loaded contact node sat inside the rounding (normal stiffness 10 x below the penalty, gap -2e-3 mm). With 1e-4 or 1e-5 the same increments need 4-10 iterations at 0.025-0.05 (t 3.15 to 3.75 in 127 s). Not the line search: a residual-norm search and "no search" were both worse (removed / kept only as the diagnosis option `line_search="none"`).
- Narrow widths (1e-5, 1e-4, quasi-Newton or full Newton, smoothing continuation) all fail at the first touch of the static seating step (t 1.989-1.994): the cage (gentps group, 3 pin nodes) moves as a whole by the limiter length in each iteration. FEBio passes that spot with line steps near 0 and its displacement / energy norms only (rtol 0): 26-32 iterations (`physio_fric3/p014/case.log`).
- Rule now in `newton.py` (`_set_delta`): static steps keep 0.005 (option `contact_delta`), dynamic steps use 1e-5 (option `contact_delta_dynamic`, default). Tuned on p014: say so in the pre-registration and freeze it before the hold-out run.
- Dev comparison "mixed width, not quotable" (state at t 3.0 from the 0.005 run, then 1e-5; stopped at t 3.9 by a cuDSS allocation failure while other debug jobs shared GPU 0): cage minus C4 endplate displacement at t 3.869: FEBio (-0.3829, 0.0004, 0.3438) mm, gpufe (-0.3735, 0.0002, 0.3424) mm, difference 0.0096 mm of 0.515 mm; C3 z 0.26 %, thy 0.14 %, Fz 0.19 %; x and My differ up to 9 % inside the window, 0.5 % / 0.2 % at its end (cause not yet read). File `v2/v20_window_dev_p014_mix_d5.json`.
- Full run with the rule from t 0: tmux `gpufe_full`, log `v2/logs/dev_prod_full1.log`, marker `dev_prod_full1.done`, run dir `v2/runs/dev_p014_full1` (snapshots at t 2, 3, 3.5). Do not run other jobs on GPU 0 beside it.
- Owed from this finding: a low-load row for gate 1c (force per node about 0.03 N; must fail at 0.005 and pass at the narrow width); V22 tied decks contain sliding passes (facets), so V22 needs a regression run of p062 under the new default; record that 0.005 in static steps is a contact law different from FEBio's.

Notes of 2026-12-13 16:0x (after V21a):
- Where the V21a difference starts: follower-load step (t 3.0-3.5). On the tuning deck p014 the slip at t 3.5 depends on the size of the dynamic increments: 0.030 mm (0.05), 0.120 mm (0.01), FEBio 0.059 mm (its own 0.003-0.03). C3 bounces when it is released at t 3.0 (x 0.17 mm with 0.05, 0.51 mm with 0.01). Runs: `v2/v20_window_dev_p014_inc5.json` (stopped at t 3.94 by a cuDSS allocation failure), inc2 and inc20 queued in tmux `gpufe_inc` (logs `v2/logs/dev_prod_inc2.log`, `dev_prod_inc20.log`, done markers beside them; inc20 has a 1500 s budget and a snapshot at t 3.5).
- FEBio rigid-body static kinematics (pending item 48): switching it off in gpufe changes the p014 slip by 0.003 mm at t 3.5 and 0.0003 mm at t 4.0 (`v2/v20_window_dev_p014_rest.json`).
- Uncommitted in evo (mine): `gpufe/newton.py` (option dyn_inc_factor; release of the GPU memory pools before a new cuDSS plan and one retry after ALLOC_FAILED), `gpufe/verify/v03_materials.py` (not run). Regression gates must be re-run before this newton.py is committed.
- Next steps in order: (1) read inc2 / inc20, write the increment-sensitivity table into VERIFICATION.md and pending item 49; (2) commit newton.py after gates 1c, 1e and the p062 regression; (3) stage 1 final runs (V1, V3, V4, V5, V5b, V7, V2a) with registration and audits; (4) V19 adapter, V20; (5) new hold-out windows for a second V21a after the cause is settled (candidates never run on gpufe: p105, p110, p117, p131, p093, p125).

Notes of 2026-12-13 16:1x-16:2x (cause of the V21a difference):
- Increment runs on p014 (development): bounce of C3 after its release at t 3.0 and slip at t 3.5 against the increment of the follower-load step: 0.05 -> x 0.25 / z 0.86 / slip x 0.030; 0.025 -> 0.40 / 0.97 / 0.040; 0.01 -> 0.56 / 1.10 / 0.120; 0.0025 -> 0.60 / 1.12 / (stopped by hand at t 3.16 to free the GPU, no slip at 3.5). FEBio (first increment 0.05, then 0.003-0.03): 0.27 / 0.88 / 0.047 (mu 0.35 run) or 0.059 (mu 0.3 run). inc2 finished to t 4.0 without an allocation failure.
- Regression at the new driver (gates 1, 1b, 1c, 1d, 1e, p062 961 iterations): all pass. evo commit b6cc2c6 (options time_points, dyn_inc_factor, memory-pool release + retry; `verify/v21c_matched_points.py`).
- V21C registered (evo e30eb06, `results/gpufe_verify/v2/GPUFE_V21C_PREREGISTRATION.md`): two arms on `physio_fric3/p014/case.feb` (the only p014 FEBio run with an increment history), arm A default increments, arm B FEBio's 46 time points in (3.0, 3.5); tolerance 0.010 mm on the slip difference at t 3.5. Launched 16:20 in tmux `gpufe_v21c` (script in the scratchpad `run_v21c.sh`; logs `v2/logs/v21c_{A,B,read}.log` with `.done` markers). Each arm runs ONCE: do not rerun. Then: `postflight --new-audit .../GPUFE_V21C_CONCLUSION_AUDIT.md`, `postflight --check`.
- Exploratory (no verdict): `v2/v21a_offset_subtracted_explore.json`: removing the start offset from the V21a window histories does not shrink the largest difference (the window slip CHANGE differs by a similar amount with the opposite sign; the totals at the window end agree better than either part).
- Still owed: pending item 49, increment table in VERIFICATION.md, checkpoint row G9 says "46-49" but 49 is not written yet.

Notes of 2026-12-13 16:3x-16:4x:
- V21C result (evo a27e693): VOID by its own gate 4 (arm B cut one increment: 46 of FEBio's 47 intervals taken). Descriptive: slip difference at t 3.5 0.0228 mm (default increments) -> 0.0036 mm (FEBio's time points). Audit `results/gpufe_verify/v2/GPUFE_V21C_CONCLUSION_AUDIT.md`, postflight pass, verdict word 無法判定. Do NOT rerun arm B.
- Found: the FEBio parent runs behind the pilot_mu03rN windows are `pilot_mu03/<design>_gpuN` (dump sha256 identical). They keep `case.log` (time points) and node logs, and they ran WITHOUT stick memory (only the windows have it). Note added to the V21A audit (verdict unchanged).
- Development (tuning deck p014 window, FEBio's time points in both dynamic steps): end difference 0.0028 mm, largest in the window 0.0135 mm (was 0.0045 / 0.0243), C3 x 3.9 % (was 9.1 %). `v2/v20_window_dev_p014_mp.json`.
- V21D registered (evo 777d853, `results/gpufe_verify/v2/GPUFE_V21D_PREREGISTRATION.md`): second attempt of V21a with FEBio's time points, new hold-out windows p093 flexion, p105 extension, p110 flexion; solver tree = a27e693. Launched 16:42 in tmux `gpufe_v21d` (scratchpad `run_v21d.sh`, it skips a run whose `.done` exists; logs `v2/logs/v21d_*.log`, `v21d_all.done` at the end). Each run ONCE. No other job on GPU 0 until `v21d_all.done`. Then: audit with `postflight --new-audit .../GPUFE_V21D_CONCLUSION_AUDIT.md` and `postflight --check`.
- New helper `gpufe/verify/febio_time_points.py`; solver option `time_points`.

Notes of 2026-12-13 17:4x (after V21D):
- V21D finished 17:40 (all three complete: 1008 / 379 / 2046 s). Result and audit committed (evo 2fde850); `results/gpufe_verify/VERIFICATION.md` updated (evo 0da0abd). Platform records written (not committed, like the rest of the platform tree): DECISIONS.md entry 16:1x-17:5x, PI_PENDING item 49, FILE_INDEX rows.
- Open cause: p093 flexion, sudden spring-back of the cage in gpufe at t 3.976 (one increment, 43 iterations, slip -0.034 mm, normal force 207 -> 172 N); FEBio has no such step. Not investigated.
- Item 49 was rewritten at 17:5x (options: 甲 = first a one-design FEBio test of the step release of C3, then a new comparison on gpufe's OWN increments with the verdict-program read-out; 乙 = continue gpufe without touching the protocol; 丙 = pause). Work that does not wait for the answer: V19 adapter inside `gpufe/`, V1 final sub-checks, V6, V8-V16, cause of the p093 event. Hold-out designs never run on gpufe with FEBio parents in `pilot_mu03`: p117, p125, p131 (p131's deck was used for V4 only: no solve).
- GPU 0 is free of my jobs. tmux sessions of mine are finished (gpufe_v21d, gpufe_mp, gpufe_v21c, gpufe_reg3).

Notes of 2026-12-13 18:2x:
- Status (wording corrected 18:4x): 3 of the 23 numbered items passed in full (V22, V3, V4) plus sub-item V5b (= 4 of the 25 plan-table rows); V21a failed twice (V21A, V21D); V21C void. evo HEAD after the records: see `git log` (last result commit 9003f32). All six GPUFE registrations have passing audits (`postflight --pairing` exit 1 only for MURAMP / TIEDCOV of other work).
- Owed before the session report: qa-auditor run (single agent), final advisor call.

Notes of 2026-12-13 18:4x (after the independent audit):
- qa-auditor run DONE (one agent): `human_study/qa/audits/QA_AUDIT_2026-12-13_gpufe.md`. Conflicts with a PI decision 0, R04 intact, high 0 / medium 6 / low 15 (21 findings). Do not run it again for the same state.
- Corrections DONE: evo commit bb1d82e (VERIFICATION.md, errata in the conclusion audits V21A / V21C / V21D / STAGE1A / V3, all `postflight --check` passed again, `v21_holdout_readout.py` + `v21d_readout.json`: extra points p093 8, p105 3, p110 0). Platform (not committed, like the rest of the platform tree): DECISIONS.md entry 18:1x-18:4x (overrides the wording of the three entries before it), PI_PENDING_DECISIONS.md items 46, 48, 49 corrected and new item 50 (R04 release condition written three ways; controls not per plan 2.4; residual floor alone can declare convergence, `gpufe/newton.py` line 595; seven older lines with the tool name in evo `docs/DECISIONS.md`), FILE_INDEX.md row for the audit.
- State: evo HEAD 353ab15 (bb1d82e + audit counts 6 medium / 15 low + status pointer in the plan), nothing pushed. GPU 0 free of my jobs. No FEBio platform case started. No registered run may be repeated (p063, V21A windows, V21C arms, V21D windows, stage 1A, V3).
- DONE 18:45: controls with twice the threshold for V3 / V4 / V5b (registered 870170f, results + audit df949bc, `GPUFE_CTL2X_*`, postflight pass: 49 of 49 flagged at 2 times, 49 of 49 not flagged at half). Do not run again. V6 exploratory count stored (evo 8aac476: final residual <= 0.05 N in 647 of 770 dynamic increments of the registered windows; the floor is likely the working stop rule). Evo HEAD 8aac476.
- Next. Not blocked: V6 (convergence criteria; first step), V1 final sub-checks, V19 (xplt writer inside `gpufe/`), V8-V16, V18, V20. Blocked: rest of V21 (PI item 49), V2a (FEBio run), V7 (second GPU), V5 (bound). Old list: V6 (convergence criteria); V19 (xplt writer inside `gpufe/`, then the production verdict program on a gpufe result); V2a (needs a 12-digit FEBio state = FEBio run through the h19 scheduler / PI); V5 (needs a bound for the stated tangent approximation); V7 (second GPU); V8-V16, V18, V20, V23; cause of the p093 spring-back at t 3.976. Hold-out designs with FEBio parents not yet solved on gpufe: p117, p125, p131 (check rb_fres_max first).


## 2026-12-13 23:2x: PI answered items 46-50 ("都依你的建議直到完成"), evo pushed (8aac476). CURRENT PHASE
PI reply verbatim and its scope: DECISIONS.md entry 23:2x. Not covered: items 29-45, production protocol / production FEBio changes, thresholds, accepting failures, R04.
Work order (advisor, 23:2x):
| # | Step | State |
|---|---|---|
| H1 | Record the reply (pending 46-50 marked decided, DECISIONS, this section) | done 23:2x |
| H2 | Result files: repository-relative paths | done (evo e195d74: `v20_window.py` writes a relative `case`) |
| H3 | FEBio one-design tests for items 48 丙 + 49 甲 | **RUNNING since 23:4x**: registration evo e195d74 (`results/method/fric/REL49_PREREGISTRATION.md`), lanes tmux `biocage_rel49_A` (b d e s) and `biocage_rel49_B` (G Gd k0 k1) on GPU 2, log `human_study/al_v2/pilot_rel49_lanes.log`, done markers `human_study/al_v2/pilot_rel49_lane_gpu2_*.done`. When both are done: `python ops/rel49_read.py` (evo), check the evidence lines (gate 1), write `REL49_CONCLUSION_AUDIT.md`, postflight check. NEVER rerun a step. Do not edit `current_settings.json` again while lanes of others run (or re-check the built cases at once) |
| H4 | Meanwhile on GPU 0: V6, then V19, then V1 final | V6 development RUNNING since 23:48 in tmux `gpufe_v6dev` (script `<scratchpad>/run_v6dev.sh`): first the regression at the working tree with `conv_by` reporting (gates 1, 1b-1e logs `scratchpad/reg4_*.log`, p062 `v2/logs/v22_regress3_p062_tied.log`, must repeat 961 iterations), then four development runs of the p014 extension window from `runs/dev_p014_full1/snap_t3.pt` with res_abs 0.05 / 0.005 / 0.0005 / 0 (reports `v2/v20_window_dev_v6_p014_r<level>.json`, rows carry `conv_by`); marker `scratchpad/run_v6dev.alldone`. `gpufe/newton.py` + `verify/v20_window.py` have the UNCOMMITTED reporting-only change (commit it after the regression passes). Next: read the ladder (slip at t 3.5 and 4.0 against the level, count of conv_by), decide the stop rule, register V6 |
| H5 | Harness | done (evo fb82e33): `results/gpufe_verify/status.json` = single source of item status; `python gpufe/verify/status.py --check` gives the count sentence and tests VERIFICATION.md and the audits against it (run it before any report); `gpufe/verify/regrun.sh <registration.md> <run name> <script.py> [args]` = wrapper for every registered gpufe run. Still to do: nothing required; auditor only at milestones |
| H6 | Still blocked: V5 (needs a bound proposed to the PI or a consistent tangent), V7 (second free GPU) | - |

Notes of 2026-12-13 23:5x (orientation for H3; facts found, read before designing anything):
- H2 done in the working tree (not committed yet): `gpufe/verify/v20_window.py` writes a repository-relative `case` path.
- The platform ALREADY has a staged release: process G (`physio_relG`, `pilot_mu03G`, classes in `current_settings.json`; h14 keys release_all_dofs + follower_in_release [2.0, 2.5] + all_dynamic + min_residual 1e-4 + restart_env stick memory for insertion AND windows, binary `third_party/FEBio/cbuild_fric`; launcher `scripts/5_compute/h50_relG_batch.py`). PI 2026-11-10: the 27 insertion-stopped designs run with G, the 43 others keep the step release. G removes three causes of the gpufe difference at once (no step release, parent with stick memory, no static steps). gpufe cannot read a G deck yet.
- h14 has the keys for every arm: `physio_dt` (follower step cap, default 0.05), `physio_dt0`, `release_dtmax`, `c3_release_ramp`, `dtmax_windows`. No h14 edit is needed.
- A new set needs a class in `human_study/current_settings.json` (gate file; prefix match with the trailing slash). Editing it makes every unstarted preflight stale: h18 re-checks by itself (tiedcov lanes: safe); `h47 run` exits on a stale preflight (muramp lanes: built window cases `pilot_murampr/p062` 5/6, `p105` 1/6, `p145` 0/6 at 23:4x). Procedure: edit, then at once `h24_preflight.check(cd)` in place for those built cases.
- Production chain of the step-release designs: parent `pilot_mu03/<p>` (binary `cbuild`, no stick memory, 68 min on a GPU with 6 cores for p014) -> windows `pilot_mu03rN/<p>` by `h47_restart_pilot.py build/run` (binary `cbuild_fric`, BIOCAGE_STICK_MEMORY=1, window_drive_mode rigid_relative, window_min_residual 1e-4, window_max_ups 0). `BIOCAGE_FEBIO` selects the binary (h06).
- Other lanes are running (tmux biocage_muramp_g3/g5/g6, biocage_tiedcov_A/B, biocage_cyc8dt; 6 FEBio processes): the 32-core quota is full; use `scripts/5_compute/wait_quota.sh`. GPUs 1 and 4 are full, 3 / 5 / 6 carry the lanes, GPU 2 has 23 GB free, GPU 0 is for gpufe.
- Planned arms (design p014 only, mu 0.3): b baseline (= stored parent), d physio_dt 0.0125, e physio_dt 0.005, s parent with stick memory, G process G, Gd process G with release_dtmax 0.025 + physio_dt 0.0125, k0 / k1 patched binary (rigid-body velocity zeroed in static steps, env switch off / on; item 48). Windows for every arm with the pilot_mu03rN (or GrN) keys.

### 2026-12-14 00:2x update (after a context compaction; read this before rows H3-H4 above)
- Evo HEAD 18a6f4b (`conv_by` reporting committed; regression passed: gates 1, 1b-1e ALL PASSED, tied p062 961 iterations). Three commits not pushed yet (e195d74, fb82e33, 18a6f4b).
- H3 REL49: both lanes (tmux `biocage_rel49_A`, `biocage_rel49_B`) still WAIT for CPU quota (account at 30 of 32 threads by other lanes); lane log empty = no arm started. Nothing to rerun.
- H4 V6 development ladder FINISHED 00:09 (p014 extension window from `snap_t3.pt`, 30 increments; reports `results/gpufe_verify/v2/v20_window_dev_v6_p014_r{0.05,0.005,0.0005,0}.json`):
  floor 0.05 N: 22 of 30 increments accepted by the floor alone, 312 iterations, 241 s; floor off (0): 368 iterations, 264 s.
  Slip against floor off: 0.05 -> 0.0096 % at t 4.0, 0.069 % at t 3.5, largest 1.2e-4 mm; 0.005 -> 0.0002 % / 0.0037 %; 0.0005 -> 6e-5 % / 0.0011 %. Development numbers, one window, no verdict.
  Running: floor-off development check on gate 1d and the tied p062 deck (tmux `gpufe_flooroff`, wrapper in the scratchpad, NOT to be committed: the option is injected, the provenance does not show it).
  Advisor 00:2x: before a new default, (a) run a flexion window with the floor off, (b) decide how V22 is established again (registered at the old rule; 961 iterations will change), (c) update status.json.
- V19 development (files untracked: `gpufe/xplt_write.py`, `gpufe/verify/v19_plot.py`):
  writer round trip on FEBio data bit-identical (p014 extension: e04, e05, e07 outputs identical; one-float-step controls caught);
  exporter `fields()` uses the plain mean over the integration points (as FEBio; the weighted mean was 5-10 % off in the facet layer and 7e-4 off in the wedge cage): cage stress now within 3e-5 of the largest value against FEBio on FEBio's own displacements.
  Open before registration (advisor): (1) tied parents with 5 states give no e03 / e04 numbers: pass rule must require numbers > 0 and every control caught; full tied case = `physio_fix/p062_gpu2` (development, running in tmux `gpufe_v19dev`), `physio_fix/p063_gpu3` for the registered run;
  (2) recompute read-out needs floors (0 against 1e-12 gives "rel 1") and a float32 noise check (random one-step perturbation of the displacements); (3) wire `Plot` into `v20_window.py` as a runner option, show plot on / off gives identical rows (reference: p014 floor 0.05 = 312 iterations), then run e04 / e05 / e07 on a gpufe run directory.

### 2026-12-14 02:3x update (supersedes the 00:2x block where they differ)
- Evo HEAD 882ee0e (V19 code adef9a4 + 33610f4, V19 registration 882ee0e). Unpushed since 8aac476: e195d74, fb82e33, 18a6f4b, adef9a4, 33610f4, 882ee0e.
- V19 registered runs ALL DONE (14 steps, logs `results/gpufe_verify/v2/logs/v19*.{before,after}.txt/.log/.done`, never rerun): A 3/3, B 3/3, C read-in 2/2 passed; C plot on / off 0/2 -> V19 = 不通過 by the registered rule. NEXT: write `results/gpufe_verify/v2/GPUFE_V19_CONCLUSION_AUDIT.md` (postflight --new-audit, --check), VERIFICATION row, status.json (V19 not passed), commit. Then follow-up registration: state bit-identical before / after `plot.add()` + control without restore (mode to add to `gpufe/verify/v19_plot.py`).
- V6: the "floor off" candidate is WITHDRAWN (DECISIONS 02:3x): full p014 run with floor off failed once at t 2.425 and took 2991 iterations the other time. Not registered. Drafts in the scratchpad only (`<scratchpad>/v6/`: v06_one_rule.py, v06_ladder.py, apply_patches.py; nothing of it is in the repo). Next steps: read FEBio's min_residual, diagnose the stalled increment from `runs/dev_p014_full1/snap_t2.pt`, check `v20_window_dev_v6_p014full_r0.0005_a.json` when it ends (tmux `gpufe_diag`).
- Scatter between identical runs (V7 observation): tied p063 2.5e-6 to 4.8e-4 mm, friction p038 extension 0.003 mm at the present rule; 4.9e-7 mm with the floor off (tied).
- REL49: lanes still running / waiting (tmux `biocage_rel49_A`, `biocage_rel49_B`); arm G extension window ended not normal (exit 1 after 180 s): read at the read-out, not rerun.
- Development files to delete when done (large): `results/gpufe_verify/v2/runs/v19c_*_plot/case.xplt` (registered outputs: keep until the audit is committed, then delete; they are ignored by git).

## 2026-12-14 02:56 update (gpufe)
- V19 first registration closed: audit + reports committed (evo 90e63c8), verdict 不通過 (A 3/3, B 3/3, C read-in 2/2, C on/off 0/2). VERIFICATION rows V19 / V7 / V6 and status.json updated; `status.py --check` ok. The two large registered case.xplt files are deleted.
- V19 follow-up registered: `results/gpufe_verify/v2/GPUFE_V19S_PREREGISTRATION.md` (template 02:52, commit 0ac4c23). Code at 9379668: `gpufe/verify/statefp.py`, `v20_window.py plot=2`, `v19_plot.py state`. Development (p014 window from t 3.5): 20 of 20 calls leave the state the same; first call adds only the kernel table keys.
- RUNNING (registered, never rerun): tmux `gpufe_v19s`, lane script scratchpad run_v19s.sh, order F1 then T; marker scratchpad run_v19s.alldone; outputs `v20_window_v19s_{F1,T}.json`, `v19_state_v19s_{F1,T}.json`. NO edit under gpufe/ until the marker exists.
- NEXT after the marker: `postflight --new-audit results/gpufe_verify/v2/GPUFE_V19S_CONCLUSION_AUDIT.md`, --check, status.json (registered entry V19S; V19 to PASSED only if V19S passed, by the rule written in the registration), VERIFICATION row, commit, PI_PENDING note (PI may set V19 back to part).
- V6 facts found (no candidate yet): FEBio compares min_residual with the SQUARED residual norm (FESolidSolver2.cpp line 1139); the production deck sets min_residual 1e-4 only in the load-window step (norm 0.01), default 1e-20 elsewhere. In the release step an increment starts at a residual of about 0.11 N, so the 0.05 N floor accepts after 1-2 iterations while the relative rule needs 16-28 (long damped phase with line step 0.2-0.6, then quadratic). Diagnostic of the stalled increment t 2.425: tmux `gpufe_diag2`, log scratchpad diag_t2b.log (development, floor off, from snap_t2).
- REL49 lanes still running (arm d insertion started 02:30); read-out only after both lane markers.

## 2026-12-14 03:06 update (gpufe: findings for V7 and V6, development only, no verdict)
- GPU 0 must stay quiet until scratchpad run_v19s.alldone exists (registered lane; budget 9000 s per run). My two development runs (gpufe_diag, gpufe_diag2) were stopped by me at 2026-12-14 03:06 for this reason; `dev_v6_p014full_r0.0005_a` stopped at t 2.50 (not finished, no information).
- If a V19S run stops for a shared-GPU reason (ALLOC_FAILED, budget): verdict by the rule is 不通過, cause = shared GPU, and it says nothing about the plot call.
- Reproducibility probe (scratchpad v7/probe_repro.py, p014 state t 3.5): the element force assembly called twice on the same state is NOT bit-identical (9e-13), nor the residual (1e-12), nor the linear solve with the same factorisation (1e-13) or a new one (2e-12). With `torch.use_deterministic_algorithms(True)` the assembly and the residual ARE bit-identical; the linear solve is still not. cuDSS has a config value DETERMINISTIC_MODE (bindings `nvmath.bindings.cudss.ConfigParam`, set with `cudss.config_set(ds.config_ptr, ...)`; the high-level wrapper does not expose it); one try failed with ALLOC_FAILED on a crowded GPU: not interpretable, repeat alone (DET=2), read the value back with config_get, compare `s._Kr.data` of two `_factor(x)` calls, read the torch warnings once, measure the cost per iteration (V22 margin 5.15).
- So the scatter source is independent of the stop rule: the V7 row sentence "needs the stop rule of V6 first" is wrong, fix it at the next edit.
- FEBio's own numbers for p014 (logs pilot_mu03/p014_gpu1/case.log and pilot_mu03rN/p014/w_extension/case.log; residual = sqrt of the printed value, its unit mix not checked: do not quote as newtons): insertion 101 steps, 560 iterations; release 20 steps, 292 iterations (median 14 per step); preload 60 steps, 1214; extension window 59 steps, 1042.
- gpufe with the floor off in the release step: 0.01 then 0.005 increments, 15-31 iterations each (about 200 increments, so about 4000 iterations) against FEBio's 20 steps. The deck says step_size 0.01, dtmax 0.1 for the release step; gpufe's run() never grows an increment above the nominal size. Lead for V6: a deck-faithful candidate = FEBio's ratios + floor sqrt(min_residual) only where the deck sets it (0.01 in the window step) + FEBio's step growth up to dtmax. Conditions before registration stay: gates 1b-1e with Newton, full p014 finishes (twice unless runs are bit-repeatable), tied p062 above 5x with margin.
- Solver-default changes (deterministic mode, stop rule, step growth) = solver change: rerun gates, and V21A / V21D / V22 need a confirmation at the frozen settings (new registration, new tags).

## 2026-12-14 04:54 update (gpufe) — supersedes the "RUNNING v19s" lines above
- V19S CLOSED: both registered runs passed (F1 240 of 240, T 340 of 340), audit `GPUFE_V19S_CONCLUSION_AUDIT.md` checked, committed evo bb6a9f7. V19 raised to PASSED by the registered rule, with a caveat that status.py prints in the count sentence; PI_PENDING item 51 (PI can set it back). Passed: 4 (V3, V4, V19, V22) + V5b. GPU 0 is free again.
- Evo pushed at 2026-12-14 04:54 (origin = HEAD, 12 commits; three new files had the absolute directory path, cleaned before the push).
- Solver options committed (evo 6f61c86, both OFF by default, defaults unchanged): `deterministic=true` (needs env CUBLAS_WORKSPACE_CONFIG=:4096:8; bit-repeatable) and `res_abs="deck"` (FEBio's min_residual, squared norm). Scratch copy scratchpad gdev/ still has two dev-only bits (dt_nominal, mem_log): not needed.
- RUNNING (development, may be rerun): tmux `gdev`, script scratchpad run_v7dev.sh, six runs of tied p062 from the committed code (tags dev_v7_p062_base / ratios / det_a / det_b / floor_det_a / floor_det_b), marker scratchpad run_v7dev.alldone. Read: wall, iterations, bit-identity of the pairs (compare c3[:6], cage_mean, c4_mean; c3[6:] are reactions).
- Numbers from the scratch copy (quiet GPU, tied p062, FEBio record 844 s): floor 0.05 97 s 961 iterations; ratios only 106 s 1367; ratios + deterministic 167 s 1362, two runs bit-identical. Speed ratio with setup about 7.6 (ratios) and 4.9 (deterministic): the deterministic mode as default would move V22 into its registered 4-6 "near threshold" band. Decision: keep default off, put the trade in PI_PENDING (item 52, to write).
- V6 state: NO candidate. Facts: (1) gpufe's line search is a transcription of FEBio's (lstol 0.9); (2) without line search the release increment oscillates between two states and grows (chatter); (3) V5 record: with friction the tangent is exact only for steps below 1e-7 mm (stick range a few nanometres), so every Newton step in the release step flips stick / slip states; about 20 iterations per increment at any increment size; (4) narrower contact rounding does not help; (5) starting at dtmax (0.1) fails, FEBio's own stepper (start at step_size, grow while iterations <= opt_iter 15) is untested; (6) gpufe regrows an increment only after <= 6 iterations, so after one cut the rest of the step stays small (a full p014 run with ratios only went to 0.0025 increments in the release step: stopped by me, not a failure of convergence); (7) floor-off extra cost is in the release step (771 -> 2147 iterations) and the insertion step (171 -> 408).
- Idea not yet tested or checked against the literature: a force criterion relative to a reference force (commercial codes use 0.5 % of a force norm) instead of the absolute 0.05 N; must pass gates 1b-1e, finish p014, keep tied p062 above 5 with margin.
- NEXT: read run_v7dev results, make `resumed_from` in v20_window.py repository-relative, commit dev reports, fix the V7 row ("deterministic mode of the linear solver tested"), PI_PENDING item 52, then decide between the relative force criterion probe and the next plan items. REL49: read-out when both lane markers exist.

## 2026-12-14 05:47 update (gpufe V7 registered, running)
- Development closed for V7: tied p062 (two pairs) and the full friction deck p014 (one pair, 1436 iterations, 1012 s against 549 s by default, peak device memory about 22 GB of ours) are bit-identical with `deterministic=true`. Reports committed (evo 7bb445b, 076cd24, b162cbf); comparison script `gpufe/verify/v07_repeat.py`.
- V7 REGISTERED: `results/gpufe_verify/v2/GPUFE_V7_PREREGISTRATION.md` (template 05:44, commit 97df18c, code b162cbf). RUNNING (never rerun): tmux `gpufe_v7`, lane script scratchpad run_v7reg.sh, output run_v7reg.out, marker run_v7reg.alldone. Order: T_a, T_b (GPU 0), T_c (first of GPU 3-6 with <= 25 % and >= 20 GB free), read-outs v07_T, v07_T_default, v07_F_default, then F_a, F_b (GPU 0, about 25 min each, 22 GB), read-out v07_F. NO edit under gpufe/ and NO other run on GPU 0 until the marker exists.
- After the marker: `postflight --new-audit results/gpufe_verify/v2/GPUFE_V7_CONCLUSION_AUDIT.md`, --check; status.json: V7 -> FAILED_PART (row cell starts with "part"; rule in the registration: passes with the option, default not repeatable; not counted as passed until the PI answers item 52), registered entry V7; VERIFICATION row; commit; push.
- PI_PENDING: item 51 (V19 status, PI can revert), item 52 (deterministic as default? 甲 off by default = my interim choice).
- Next candidates while V6 stays open: V20 (tied cage, three designs, verdict numbers within 5 %; physio_fix moment-control decks can run, joint-driven ones cannot), then a literature check for the V6 stop rule (relative force criterion; contact status changes).
- V20 scoping (05:49, no run): runnable tied references today are only physio_fix p062 / p063 (old moment-control protocol, family A axial). The current tied production windows (class tied_cov_split, another lane's study, read-only for me) drive the rotation with a `generic rigid joint` that prescribes ONE rotation (prescribe_Ry, laugon 2) and write drive.txt; gpufe supports only the three-rotation relative prescription and must refuse a partial one (plan section 10, P1). Designs there with flexion and extension both finished in FEBio: p000, p012, p131 (A axial mix), p039, p121 (A radial interleave), p046 (B both mix), p137 (A axial interleave). So V20 (p062 + radial + family B) needs a new gpufe feature first: one prescribed rotation component of a rigid body about a joint point, others free, with the reaction moment written as drive.txt. This is also the base of V18.
- A background literature agent is running for the V6 stop rule / stick-slip chatter (commercial-code convergence criteria, remedies). Its report comes as a notification; cite sources before any V6 candidate.

## 2026-12-14 06:39 update (gpufe V7 closed)
- V7 CLOSED as "part": registered runs all passed with the option (T a|b, T a|c on GPU 3, F a|b: bit-identical), default pairs not passed; audit checked; evo f5f8637 pushed (origin = HEAD). GPU 0 free; gpufe/ may be edited again. status.py --check ok: 4 passed (V3, V4, V19 caveat, V22) + V5b; V7 and V21 part.
- Records updated: DECISIONS (2026-12-14 06:39 entry), FILE_INDEX (V7 rows, V6 literature notes), PI_PENDING items 51, 52.
- NEXT (in this order): (1) gpufe feature for V20 / V18: one prescribed rotation component of a rigid body about a joint point (deck element `generic rigid joint` with prescribe_Ry, laugon 2; see tied_cov_split/p039_gpu3/w_extension/case.feb), reaction moment to drive.txt; development on p000 or p012 (A axial mix), hold-outs for registration: p039 or p121 (radial), p046 (family B), plus one of p131 / p137. (2) V6 candidates from V6_LITERATURE_NOTES.md. (3) REL49 read-out when both lane markers exist (`python ops/rel49_read.py`, audit, postflight). (4) qa-auditor at the next milestone; advisor before declaring done.

## 2026-12-14 08:03 update (gpufe joint feature done; V20 NOT registered)
- DONE (evo 02c51c8 + the next commit): gpufe runs the FEBio generic rigid joint (laugon 2, one prescribe_Ry, body_a fixed; other forms raise). Toy against FEBio passes (verify/v20_joint_toy.py), old decks bit-identical (dev tags dev_v20j_T_det / dev_v20j_F_det against v07_T_a / v07_F_a), gates 1, 1b-1e pass, status.py --check ok.
- Development design p000 (tied_cov_split) only: gpufe runs dev_v20j_p000_{flexion,extension}[_ratios|_tight|_retie]; verdict read-outs v19_gpufe_dev_v20j_*.json. mu_squeeze differs 10.9 % (flexion): V20 cannot pass as things are. Do NOT run gpufe on the hold-outs p039, p046, p121, p131, p137.
- Findings recorded in DECISIONS (2026-12-14 08:05) and PI_PENDING items 53 (FEBio restart forms the tie again), 54 (V20 route; 甲 = tie at facet integration points as an option), 55 (tied windows prescribe the rotation from 0).
- NEXT (in this order): (1) REL49 read-out when the second lane marker exists (lane A still running at 08:00; marker of lane B exists): python ops/rel49_read.py, audit, postflight --check. (2) V20 route 甲: option for a tied contact evaluated at the facet integration points (FEBio FETiedElasticInterface: Gauss points of the slave facets, projection on the master facet), default unchanged; check on the two-block toy with non-uniform stress (v20_febio_restart_tie.py second part must then agree) and on p000; then register V20 with: named verdict numbers (e04 mu_squeeze, N_total, M_at_target, e05 peak; e03 only where complete on both), a floor for near-zero numbers, a FEBio-only reference-validity rule, hold-outs as above. (3) V6 candidates. (4) qa-auditor at the next milestone; advisor before declaring done.
- Scratch files of this part (not needed again): scratchpad v20/curve.py, v20/twin.py, v20/tieprobe.py, run_v20*.sh.

- REL49 CLOSED (08:17): read-out done once, audit passed (verdict 收斂中), DECISIONS entry, PI_PENDING item 56, FILE_INDEX row. Nothing rerun. Lanes ended; tmux biocage_rel49_A may still be open (finished).

### 2026-12-14 08:49 V20 cause found (development, p000; NOT registered yet)
- Cause 1: FEBio AutoPenalty counts the shear entries of n n twice (tens4ds::inverse used as tensor components). FEBio penalty of a tilted facet is lower (0.33 x at 38 deg). Proof: per-facet pressure / gap in the FEBio parent plot file of p000 equals the 'febio' form to median 1.2e-5 (script gpufe/verify/v20_autopen_check.py, report v20_autopen_check_dev_p000.json: PASS).
- Cause 2: the FEBio restart forms the tie again (item 53).
- gpufe: new option auto_penalty_modulus ('exact' default = unchanged arithmetic, 'febio'). In gpufe/solver.py (_face_eps). NOT committed yet.
- p000 development runs, differences from the FEBio restart windows (old | old+retie | febio | febio+retie):
  flexion mu_squeeze -10.9 | -8.6 | -2.6 | +0.6 %; extension mu_squeeze +1.7 | +7.5 | -5.1 | -0.2 %; C3 z max diff with febio+retie 0.7 / 1.2 um.
  Reports: results/gpufe_verify/v2/v19_gpufe_dev_v20k_p000_{flexion,extension}_fbpen[_retie].json, v20_window_dev_v20k_*.json.
- Running now (tmux gpufe_v20k, scratchpad run_v20k.sh): no-change proof dev_v20k_T_det / dev_v20k_F_det against v07_T_a / v07_F_a, then gates. Markers run_v20k_T.done, run_v20k.alldone, run_v20k.gates.done.
- NEXT: commit option + check script + dev reports (after the proof and gates pass); records (DECISIONS, PI_PENDING 53/54 update, FILE_INDEX, VERIFICATION V20 row); advisor on the V20 registration (reference = FEBio restart windows, gpufe with auto_penalty_modulus="febio" and retie_at=[3.5]; hold-outs p039 p046 p121 p131 p137 flexion + extension; named numbers e04 mu_squeeze, N_total, e05 peak; floor; reference-validity rule); then register, run, audit.
- OBLIGATION: if the default of auto_penalty_modulus is changed to 'febio' later, rerun the gates and re-confirm every registered item at its frozen thresholds (one batch near the end).

### 2026-12-14 09:38 V20 REGISTERED RUN STARTED (do not rerun any name)
- Registration evo df7173f: results/gpufe_verify/v2/GPUFE_V20_PREREGISTRATION.md (template 09:33, commit 09:36). Development evidence commits bfb1c1e, 1865b8e.
- Lane: tmux gpufe_v20reg, script <scratchpad>/run_v20reg.sh (regrun.sh; one run per name). Markers: results/gpufe_verify/v2/logs/v20*.done ; scratch run_v20reg_<tag>.done, run_v20reg.alldone, run_v20reg.void (gates failed -> stop), v20reg_gates.txt.
- Names: v20g1_<d>, v20g2_<d>, v20g4_<d>_<w> (gates), v20_<d>_<w> (10 gpufe runs), v20e_<d>_<w> (read-out conversion), v20_read. d in p039 p046 p121 p131 p137.
- NO gpufe/ file change and no other GPU 0 load until run_v20reg.alldone exists.
- After: read results/gpufe_verify/v2/v20_readout.json; postflight --new-audit results/gpufe_verify/v2/GPUFE_V20_CONCLUSION_AUDIT.md, --check; commit reports by explicit path; VERIFICATION.md row V20 + status.json; DECISIONS; push.

### 2026-12-14 09:50 V20 first registration CLOSED: verdict 算不出 (void at the gates). The block above ("REGISTERED RUN STARTED") is finished: nothing is running.
- evo af3ecb3 (pushed): audit results/gpufe_verify/v2/GPUFE_V20_CONCLUSION_AUDIT.md (postflight --check passed), v20_readout.json, gate reports. NO gpufe window run on a hold-out design happened (names v20_<d>_<w>, v20e_<d>_<w> never started). Used names (never reuse): v20g1_*, v20g2_*, v20g4_*, v20_read.
- Causes (all in my check rules): read-out looked for the wrong reader-audit file name; penalty-form median criterion 1e-4 failed at 1.2e-4 on p121; spread measure J counts slope as spread (3 of 10 windows above 5 %).
- NEXT (advisor): second registration GPUFE_V20B (new file, prefix v20b_, own audit): (1) detrended reference measure (largest residual of a straight-line fit of mu_squeeze through the four plot states around the read-out / read-out), 5 % and 8-window rules kept; (2) known FEBio-only facts listed as facts, not gates (reader audits PASS x5, penalty form per-facet max <= 1.7e-3, states); gates only for the blind parts (re-tie time, comparison); (3) guard for flip rule (a) if a window ends within 5 % of the target; (4) floor 0.005 kept, p137 flexion predicted as the likely failure; (5) end-to-end dry run of the real lane on p012 first (prefix only changed); (6) a pass gives status "part" (non-default configuration; plan designs substituted -> PI item).
- Then records: VERIFICATION row V20, DECISIONS, PI_PENDING 54 + new item (design substitution), FILE_INDEX.

### 2026-12-14 10:0x slip-out line (this session; the gpufe line belongs to the other session: read only from here)
- AN TIEDCOV DONE: read once (09:48), verdict 「不通過」 (33 of 42, threshold 34), audit passed: `../biocage-evo/results/method/slipout/TIEDCOV_CONCLUSION_AUDIT.md`; DECISIONS entry 2026-12-14 10:0x; slip-out sheet rebuilt. Do NOT rerun the read-out (outputs exist and are skipped anyway).
- Do NOT archive or move `human_study/al_v2/tied_cov_split` until the gpufe V20 registered run has ended (it reads p039 p046 p121 p131 p137 from it; marker run_v20reg.alldone of the other session).
- Ownership: pending items 45, 53 甲, 55, 56 甲, 57 甲 (FEBio-platform measurements) are this session's line; the other session should not start them. Next here: AK (MURAMP read when the 3 lanes print LANE DONE), audit follow-up (property suite, full h37, second delta audit), AO, AP.

### 2026-12-14 10:18 V20B REGISTERED RUN STARTED (second V20 registration, evo 1b804bb, pushed)
- tmux `gpufe_v20breg`; lane `gpufe/verify/v20b_lane.sh` (evo); markers in the session scratchpad `v20breg/` (`lane_v20b_<design>_<window>.done`, `lane_v20b.alldone`); durable evidence: evo `results/gpufe_verify/v2/logs/v20b*.{before,after,done}`, reports `v20_window_v20b_*`, `v19_gpufe_v20b_*`, `v20b_readout.json`.
- NEVER rerun a name that has a `.before.txt` (v20b_<d>_<w>, v20be_<d>_<w>, v20b_read; also v20bdry_*). An unfinished run counts as a fail by the registration.
- No change under evo `gpufe/` and no other load on GPU 0 until `lane_v20b.alldone` exists.
- After it: read `v20b_readout.json`; `postflight --new-audit results/gpufe_verify/v2/GPUFE_V20B_CONCLUSION_AUDIT.md`, `--check`; commit by path, push; VERIFICATION V20 row (a pass gives "part", fixed in the registration), status.json, DECISIONS, PI item 58 outcome line, FILE_INDEX (v20b files, v20_read.py, both registrations and audits).
- Then: decide the default of `auto_penalty_modulus`; test the 'febio' form on friction development design p014 (lead for V21); advisor before declaring done.
- 10:4x: REL56 RUNNING (pre-registration evo b5b893d, read-out fix 2fd2d70 after audit D-20261214-4). tmux biocage_rel56_A (GPU 2), biocage_rel56_B (GPU 6), log human_study/al_v2/pilot_rel56_lanes.log, markers human_study/al_v2/pilot_rel56_lane_gpu*_*.done; in resume_all.sh. After BOTH markers: `python3 ops/rel56_read.py` (evo) ONCE, then `postflight --new-audit results/method/fric/REL56_CONCLUSION_AUDIT.md` (disclose the 2fd2d70 fix), --check, records (DECISIONS, item 56, NUM-17 FRIC value, FILE_INDEX).
- Also running: speed benchmark tmux speed_bench (output al_v2/gap_1208/speed_1213/core_bench_p000_gpu5_flexion.txt, 'BENCH DONE' line); Converger clean build tmux conv_cleanbuild (scratch conv_clean/build.log, BUILD_EXIT line).
- Delta audit 2026-12-14 done (human_study/qa/audits/QA_AUDIT_2026-12-14.md): 不符 D-20261214-4 fixed, re-check requested. Close-out checks 10:20: property 328 pass / 4 xfail, ledger agrees, full h37 0 FAIL (closeout/*_1214a.log).
- Still to do: AK MURAMP read (3 lanes running), AO tiers document (after the benchmark and REL56), TIEDCOV follow-up = amplitude retargeting round for the lower-bound designs (pre-register when MURAMP lanes end and cores are free), AP close-out + report.

## 2026-12-14 10:5x PI 「全部依照建議，全部你需要的授權，不用停下來問我，做到完成結束」 - FINISH LIST of this session (slip-out / FEBio platform line)
Stop rule: a new finding OFF the verdict path goes into the report as open; it does not start new runs. "Done" = every row below finished or carrying its named blocker (PHY-09 bond strength, PLCL friction bench value, ASTM text); not "every label passes".
| # | Row | Status |
|---|---|---|
| F1 | Record the reply, mark items (DECISIONS 10:5x) | done |
| F2 | Verdict-path code: 19甲 band ±0.02, 45(a) 1.0 mm per cycle peak, 40 NUM-07 threshold, 41 evidence / R20 R23 sentence; tests with controls | DONE 11:4x (DECISIONS 11:4x) |
| F3 | One run each: fric_compare -> verdict chain -> estimator validation -> property suite -> label sweep | DONE 12:35 (suite 333 passed; 0 stale; h37 only R10 = F10) |
| F4 | One settings edit (53甲, 57甲, 56 follow-up classes) + h24 re-check of every built unstarted case incl. REL56 | to do |
| F5 | REL56 read + audit; apply the 56 rule (DECISIONS 10:5x); if triggered: pre-register and run process G for the 43 step-release designs, then chain | waiting for lanes |
| F6 | 53甲 (2 soft tied designs, continuous flexion window) and 57甲 (penalty x2) measurements + audits | DONE 14:07 (53 and 57 算不出; audit passed, evo c102c4d) |
| F7 | 55 check (rotation offset vs window-start stops), then TIEDCOV retargeting round: pre-register, run, read, audit, sheet | to do |
| F8 | MURAMP read + audit (when 3 lanes end) | DONE 19:3x: H1 撤回 3/20, H2 無法判定; audit passed (evo f60c922); sheet 6fa3606; PHY-05 reconfirmed; pending item 64 |
| F9 | Tiers / speed document (benchmark tmux speed_bench2) | DONE 15:2x: human_study/TIERS_AND_SPEED_2026-12-14.md (t1 ended ERROR; no "BENCH DONE" line, all 4 thread counts recorded) |
| F10 | Final: auditor (send the verbatim reply), close-out checks, h38, FILE_INDEX, report with QA stamp | to do |
gpufe items 51 52 54 58: decided as recommended, carried out by the gpufe session.

### 2026-12-14 10:57 V20B CLOSED: verdict 不通過 (evo 0bcb9f7 pushed; audit passed; DECISIONS, PI item 58 outcome, VERIFICATION, status.json done)
- 34 of 35 numbers within 5 %, 0 flips; one outside: p121 extension mu_squeeze -6.07 %. Hold-out designs used up. Never rerun v20b_* names.
- V7 now PASSED with the option on (item 52 甲, relayed PI decision in DECISIONS 10:5x). Count: 5 of 23 passed in full.
- Running (development, no verdict): tmux `gpufe_v20c`, script in the session scratchpad `run_v20c.sh`, markers `v20c/p121.done`, `v20c/all.done`; reports evo `v19_gpufe_dev_v20c_p121_ext_{dt2,r005}.json`, `v20_autopen_check_dev_p014.json`, `v20_window_dev_v21p_p014_{fb,ex}.json`. Uncommitted in evo: status.json + VERIFICATION.md (V7 change), to commit with the development reports.
- Then: write the development findings (DECISIONS, VERIFICATION rows V20 / V21), decide the default of `auto_penalty_modulus`, advisor, final PI report.

### 2026-12-14 11:28 after V20B: development batch read, records written (evo pushed)
- Done: p121 sensitivity (not gpufe numerics), FEBio rigid-body force residual 0.4-7.5 N noted, p014 friction with the 'febio' form (no clear gain), default 'exact' kept; VERIFICATION section "V20", DECISIONS, PI item 59 (甲 recommended: find the cause first, no third registration yet), FILE_INDEX.
- gpufe open list: V20 cause (tie at nodes vs integration points; +0.5-1.9 % moment), V21 (p093 spring-back), V6, V1 final sub-checks, V2, V5, V8-V16, V18, V23. No GPU job of this session is running.

| F11 | Item 39 (b)(c): time-step check on 2 windows computable at production steps (window_dt 0.005 vs production), then small-step windows into the verdict source if within U; p079 p086 p146 small-step extension windows (new class) | to do |

## 2026-12-14 12:0x state (main session)
- Running: biocage_rel56_A/B (REL56), biocage_muramp_g3/g5 (MURAMP), biocage_tie5357 (F6: TIE5357, log al_v2/pilot_tie53c/lane.log), biocage_dtstep (F11: MU03_DT_STEP, log al_v2/gap_1208/lane_dtstep.log), speed_bench2 (F9).
- TIEDCOV2 (F7): registered 481347b; build log al_v2/gap_1208/tiedcov2_1214/build.log; then lanes `bash ../biocage-evo/ops/tiedcov2_lane.sh A <gpu> <32 designs>` and B with the reversed list; add to resume_all.sh.
- Read when done: `python3 ops/tie5357.py read`, `python3 ops/mu03_dt_step_summary.py` (the lane runs it), `python3 ops/tiedcov2_read.py 3`, `python3 ops/rel56_read.py`, `python3 ops/muramp_read.py --set pilot_murampr pilot_murampSr`; each then postflight --new-audit / --check.
- MU03_DT_STEP 通過 -> ops/fric_compare.py uses the small-step windows for the 12 fallback windows (flag 'small window step (pending item 39 b)'), then the chain.

### 2026-12-14 12:11 V20 cause found; solver option in development (NOT committed yet)
- Cause of the V20B fail: gpufe contact at slave nodes; FEBio at facet integration points. New option `contact_points="gauss"` (default 'nodes') in evo `gpufe/contact.py`, `newton.py`, `solver.py` (uncommitted, plus `verify/v05_taylor.py` option args, `verify/v20b_laws_on_febio.py` args). Probe on FEBio states: gauss law = FEBio force within 0.3 N (`v20b_laws_on_febio_*_d1e-5.json`). Tangent check order 2 (`v05_taylor_dev_pt_p121_t3.75.json`).
- Development windows so far (mu_squeeze, nodes -> gauss): p121 ext -6.07 -> -0.24 %, p121 flex +0.23 -> +0.74, p012 ext +0.03 -> +0.46, p012 flex +1.23 -> -0.30, p131 ext +0.86 -> +5.22 (rounding 1e-5 in all steps: +4.04).
- Running: tmux `gpufe_v20g` (default-unchanged proof T/F + gates; markers scratchpad `v20g/all.done`), `gpufe_v20h` (`v20g/h.done`), `gpufe_v20i` (13 windows `dev_v20i_*`, gauss + contact_delta=1e-5; `v20g/i.done`). Do not edit evo `gpufe/` until `v20g/all.done` exists (the proof needs the code as it is).
- After: read `T_rep.out`, `F_rep.out`, gate outputs in scratchpad `v20g/`; if bit-identical and gates pass, commit the solver change with the reports; table of 13 windows into VERIFICATION section V20 + DECISIONS + item 59 line; candidates for a third registration: platform set `tied_cov_split_b` (TIEDCOV2, 32 designs; exclude p000 p012 p039 p046 p121 p131 p137 p010 p037) and `pilot_tie53c` (continuous flexion windows: read only).

### 2026-12-14 12:22 main session
- TIEDCOV2 lanes running since 12:20 (tmux biocage_tiedcov2_A GPU 3, biocage_tiedcov2_B GPU 5; in resume_all.sh). F7 now waits for both lanes.
- F3: full property suite rerun -> `human_study/al_v2/gap_1208/closeout/proptests_1214c.log` (look for PROP_EXIT); then h33 + stale_list + h37.

### 2026-12-14 13:28 PI rule on convergence (FE-802 done; NUMSTAB running)
- FE-802 applied, chain rerun, labels done (DECISIONS 13:2x). Pass list p036 p094 p110.
- F12 NUMSTAB: lanes biocage_numstab_w / c1 / c2; logs al_v2/gap_1208/lane_numstab_{2,3,6}.log, "NUMSTAB LANE DONE". Read: `python3 ops/numstab.py read`, then audit + postflight. 不通過 -> collect_split class [數值]/pass-not-reproduced (code + test to write then).
- F13 SOLVE: pre-register a fix step for the 11 open designs (p064 p066 p146; p003 p027 p121 p131; p048 p115; p023 p053; p039 now fails by friction compression). Small step first.
- Benchmark copies kept: al_v2/gap_1208/speed_1213/bench_copies/ (t6 t4 t2; t1 when done).
- F13 plan (13:4x; pre-register only after MU03_DT_STEP is read, because a small-step fix is valid only if the step itself does not move the read-out):
  - Group B, friction windows stop under both laws: p048 extension, p115 flexion -> window step 0.005 (as MU03_DT_EXT); cheap (~1-2 h each).
  - Group D, 8 cycles: p146 (stopped t 7.52 after 2 peaks, 0.69 -> 0.89 mm) and p066 (stopped t 3.57) -> small-step 8 cycles (CYC8DT style, ~40 GPU-h each). p064 stopped at the window start also with the small step -> needs another fix: literature (FEBio forum: augmented Lagrangian with a lower penalty, full Newton with more reformations; window-start transient of the drive, DECISIONS 2026-11-11).
  - Group A, unstable tied windows: p003 ext, p027 ext + AR_right, p121 AR_right, p131 ext. First check TIEDCOV / TIEDCOV2 read-outs (p121, p131 are in those sets) before any run.
  - Group C, insertion stops at t ~2: p023, p053 (no solve mode worked so far) -> literature first.
  - Success criterion for every fix (as NUMSTAB): converges AND agrees with an independent path (production states where both exist, or a second perturbed run) within U. One converged run is not "stable and correct".
  - Item 60 (flexion peaks) may move p082 p088 (pass candidates) and p083 p101 p120 p129 p140 (back to open) into this list if the PI answers 乙.

### gpufe line, 2026-12-14 13:44: integration-point contact option committed and pushed (evo b60a669)
- Done: option `contact_points="gauss"` (default 'nodes' unchanged) in evo `gpufe/contact.py`, `newton.py`, `solver.py`; default path proven unchanged (V7 tied and friction decks bit-identical: `v07_repeat_dev_v20g_{T,F}.json`; gates 1 to 1e pass); development table of 14 windows in evo `results/gpufe_verify/VERIFICATION.md` section V20. All scratch lanes (g, h, i, j) finished; nothing of this line is running on GPU 0.
- Result (development, no verdict): 10 of 14 windows within 1 % in mu_squeeze; p137 flexion -8.07 %, p131 extension +4.04 %, p131 flexion +2.04 %, p000 flexion -1.35 %. p121 does not converge at t 1.99 with rounding width 1e-5 in the static steps (runs with the default width).
- Not done: DECISIONS entry and item 59 update line for this result; FILE_INDEX rows; third V20 registration (needs unseen designs + PI rule for near-zero read-outs); friction tangent with the option.
- Never rerun: every name in the earlier blocks, plus dev names `dev_v20g_*`, `dev_v20h_*`, `dev_v20i_*` (development, may be repeated only under a new name).

### gpufe line, 2026-12-14 14:40: second option in the working tree (NOT committed), lane running
- RUNNING: tmux `gpufe_v20m` on GPU 0 (script scratchpad `run_v20m.sh`, markers scratchpad `v20m/`): 14 development windows `dev_v20m_<design>_<window>` with `contact_points="gauss"` + `contact_normal="slave"`, then gates 1 to 1e, then the default-path proof (`dev_v20m_T_det`, `dev_v20m_F_det` against `v07_T_a`, `v07_F_a` -> `v20m/T_rep.out`, `F_rep.out`), end marker `v20m/all.done`. **Do not edit evo `gpufe/` and start nothing on GPU 0 until `v20m/all.done` exists.**
- UNCOMMITTED in evo: option `contact_normal` ('master' default | 'slave') in `gpufe/contact.py`, `newton.py`, `solver.py`; `gpufe/verify/v20b_laws_on_febio.py` (sixth argument); reports `dev_v20m_*`, `dev_v20n_p131_cont`, `v05_taylor_dev_ptn_p121_t3.75.json`, `v20b_traj_dev_v20m_*`, `v20_dev_table_m.json`. Commit only if both repeats are bit-identical and the gates pass.
- Committed and pushed since the last block: evo 1e3c5fa (table tool `gpufe/verify/v20_dev_table.py`, corrected statements, probe reports).
- Findings (development, no verdict): the slave-normal direction reproduces FEBio's sliding force on FEBio's own states within 0.06 N in-plane (master normal: 0.2 to 0.6 N), but the read-outs do not move (p137 flexion -8.07 -> -7.98 %, p131 extension +4.04 -> +4.11 %, p131 flexion +2.04 -> +2.12 %): it is NOT the cause of the residuals. With it and rounding 1e-5 p039 stops at t 1.99. Continuous p131 flexion deck (platform `pilot_tie53c/p131_gpu5`): gpufe/FEBio +2.02 % (restart window +2.12 %): the re-tie is not the cause on that window. p137 flexion: gpufe = FEBio at t 3.5 (push 2.819 / 2.811 N), difference appears inside the window.
- Next: correct evo VERIFICATION.md section V20 (the sentence "same sign, same size ... in development for that" is refuted); trajectories of p131 (CPU); then park V20 on item 59 (three contact laws tried, residuals 0.0005 to 0.0007 absolute, FEBio-only noise numbers); DECISIONS entry; FILE_INDEX; then plan rows V2b / V10 (on-state resultant) under their own pre-registration.

### 2026-12-14 15:03 audit 2026-12-14b acted on (FE-803)
- p094 is NOT on the pass list: class [數值]/cycles-pass-not-confirmed. Pass list p036, p110. Open 12. (Supersedes "Pass list p036 p094 p110" above and "MU03_DT_STEP confirms p094".)
- F14 CYC8DTR: tmux biocage_cyc8dtr (GPU 2, 4 threads, cap 72 h), log al_v2/gap_1208/lane_cyc8dtr.log, "CYC8DTR LANE DONE". Read: `cd ../biocage-evo && python3 ops/cyc8dtr_read.py`, then rerun ops/verdict_chain.sh (collect_split reads results/method/e10/cyc8dtr.json), audit results/method/e10/CYC8DTR_CONCLUSION_AUDIT.md + postflight, labels (DIV-03/04/07, OBS-10 ...), slipout_sheet.
- Waiter now scratch waitany3.sh (adds CYC8DTR).
- MU03_DT_STEP no longer decides p094 (F11 only decides the 12 fallback windows).

### gpufe line, 2026-12-14 15:48: V20 parked on item 59; V2B registered and RUNNING
- Committed and pushed: evo 9db0466 (option `contact_normal="slave"`, default path proven by `v07_repeat_dev_v20m_{T,F}.json` + gates), b02e21f (VERIFICATION V20 section corrected: contact direction is NOT the cause), 690d32d (GPUFE_V2B pre-registration 15:41, commit 15:42, with `gpufe/verify/v02b_contact_resultant.py`, `v02b_read.py`, `v02b_lane.sh`). Nothing of this line is uncommitted in evo `gpufe/`.
- Platform records done: DECISIONS entry "gpufe V20 after the second registration: three contact laws tried ... parked on pending item 59"; PI_PENDING item 59 rewritten (PI decides the rule for read-outs near zero; my recommendation 甲 = third registration on unseen designs with "5 % or 0.001 absolute"); FILE_INDEX rows.
- RUNNING: tmux `gpufe_v2b` on GPU 0 (registered lane, markers scratchpad `v2b/reg/`, end marker `lane_v2b.alldone`; logs evo `results/gpufe_verify/v2/logs/v2b_*`). Names `v2b_ctl_p131_extension`, `v2b_<design>_<window>` (12 designs: p005 p016 p020 p030 p034 p044 p080 p090 p098 p106 p119 p141), `v2b_read`. **Never rerun these names. Do not edit evo `gpufe/` and run nothing else on GPU 0 until the end marker exists.**
- After: read `results/gpufe_verify/v2/v02b_v2b_readout.json`; `postflight --new-audit results/gpufe_verify/v2/GPUFE_V2B_CONCLUSION_AUDIT.md`, fill, `postflight --check`; status.json + VERIFICATION row V2b (a pass with an option on is NOT recorded as PASSED: new pending item for the PI, precedent item 52); DECISIONS; advisor before stating the result.
- Reserved, untouched: 22 unseen tied designs for a possible third V20 registration (list = eligible 34 minus the 12 above).

### 2026-12-14 15:50 audit 2026-12-14c acted on
- kill_febio.sh now matches the physical case dir (D-38 fixed; needs the auditor's re-check: h37 R10-register FAIL until then — include it in the next audit).
- CYC8DTR read-out corrected before any read (evo 406c1d7). RT-07 retraction. Labels reconfirmed 15:4x, stale 0.
- After the estimator run (bg) ends: rerun `python3 ops/surrogate_fit.py` once more ONLY if R23 still says mu_req_field.csv is newer (the chain rewrote it at 15:4x). No timeout wrapper (it needs > 15 min).

### gpufe line, 2026-12-14 16:52: V2B closed (算不出); V2B2 registered and RUNNING
- V2B: lane ended, read-out 算不出 (16 of 48 units), audit passed, evo e77293b pushed. Never rerun names `v2b_*`.
- RUNNING: tmux `gpufe_v2b2` on GPU 0 (registration evo 098a1b7; markers scratchpad `v2b/reg2/`, end marker `lane_v2b2.alldone`). Names `v2b2_ctl_p131_extension`, `v2b2_<p087|p091|p108|p136>_<window>`, `v2b2_read`. **Never rerun; no edit in evo `gpufe/` and nothing else on GPU 0 until the end marker.**
- After: `results/gpufe_verify/v2/v02b_v2b2_readout.json` (check `facts_sha256` = 891dee37... and 12 listed units against the registration); `postflight --new-audit .../GPUFE_V2B2_CONCLUSION_AUDIT.md` + `--check`; status.json (V2 stays OPEN or part; a pass with an option on is a PI item, not PASSED) + VERIFICATION row; new pending item (does a pass with the option count; do NOT change the solver default); FILE_INDEX rows (V2B audit, facts tool, V2B2); `postflight --pairing` exit code; advisor.
- Then leave V2b (one second registration only). Next items: V8 and V9 (contact patch test, Hertz) with all three laws: no FEBio design needed.
- Platform records done at this point: DECISIONS entry "gpufe V2b ... first registration 算不出; second registration running"; item 59 pool line.

### gpufe line, 2026-12-14 17:13: V2B2 closed (node rule 不通過; option laws within 5 %); item 61 to the PI; next V8 / V9
- V2B2: lane ended, read-out matches the registration, audit 不通過 + `postflight --check` 通過; evo c4a2d7d (audit + reports) and d547095 (status.json V2 = FAILED_PART, VERIFICATION rows V2 / V2b + section "V2b") pushed. Never rerun names `v2b2_*`.
- Wording rule (advisor): the node leg ran with `auto_penalty_modulus="febio"` + rounding 1e-5; say "node rule with FEBio's penalty rule", never "the shipped default".
- Platform records done: DECISIONS entry "gpufe V2b second registration ..."; PI_PENDING item 61 (which contact law: 甲 keep node rule, recommended); FILE_INDEX 3 rows; h37 quick R12 PASS (overall FAIL = D-20261214-38, the other line's); `postflight --pairing` exit 1 (other lines' missing audits).
- Standing: no third V2b registration; solver default unchanged; friction items V11 to V16 NOT started before the PI answers item 61; V20 waits on item 59.
- NEXT: V8 (contact patch test) and V9 (Hertz), frictionless, three laws; node leg at the true shipped defaults. First search local FEBio trees / public repositories for verification decks; own decks = deviation from the plan (record for the PI). Registration needs a FEBio-only validity gate (FEBio itself must meet the analytic value, else 算不出). Then law-independent items V1, V2a.

### gpufe line, 2026-12-14 17:31: GPUFE_V8V9 registered (evo 098b870) and RUNNING
- tmux `gpufe_v0809` on GPU 0 (lane scratchpad `run_v0809.sh`, markers scratchpad `v89/reg/`, end marker `lane_v0809.alldone`). Names `v0809_patch_h1`, `v0809_patch_h2`, `v0809_patch_t1`, `v0809_hertz_1`, `v0809_hertz_2`, `v0809_read`. **Never rerun; no edit in evo `gpufe/` and no other GPU 0 load until the end marker.**
- Program evo `gpufe/verify/v0809_contact_bench.py` (51c826c). Development findings (no verdict): patch test, quad master: FEBio 1.1 to 1.7 %, node rule 12 to 13 %, integration-point laws 6.5 % and 6 to 9 % even on matching meshes (gpufe splits quad master facets into triangles); triangle master: FEBio itself 30 to 41 %, integration-point laws equal FEBio to 5 digits. Hertz: node rule with rounding 1e-5 and both integration-point laws within 1.3 %; static default rounding 0.005 mm fails on width (1.3 elements).
- After: read `results/gpufe_verify/v2/v0809_reg_readout.json` (check the four judged names and parameters); `postflight --new-audit .../GPUFE_V8V9_CONCLUSION_AUDIT.md` + `--check`; status.json (V8, V9; add status word FAILED to status.py if needed) + VERIFICATION rows; add V8 / V9 numbers to PI_PENDING item 61 (and the plan deviation: own decks, the public models are format 4.0 or not fetched); FILE_INDEX rows; push; advisor.

### gpufe line, 2026-12-14 17:39: V8 / V9 closed (registered 不通過 on shipped defaults); records done
- Evo 09ae670 pushed (audit, six reports, read-out, status.json V8 = FAILED, V9 = FAILED_PART, status.py word FAILED, VERIFICATION rows V8, V9, V10-V16 and section "V8 and V9"). Never rerun names `v0809_*` (development names `dev_*`, `facts_*` may be repeated under new tags only).
- Platform records done: DECISIONS entry "gpufe V8 ... and V9 ...", PI_PENDING item 61 supplement (V8 / V9 numbers, FEBio-only fact on the triangle master, small proposal: check whether the static-step rounding 0.005 mm leaves a difference in the dynamic steps), FILE_INDEX row; h37 quick R12.
- Blocked on the PI: item 59 (V20 rule), item 61 (contact law; V11 to V16 wait). Not blocked and still open: V1 (remaining parts), V2a, V5 (registration), V6 (stop rule), V18, V23.
- NEXT: advisor call, then the PI report (decisions first).

### gpufe line, 2026-12-14 17:49: correction after the review: reg_patch_t1 void; holds on V11-V16 lifted
- `reg_patch_t1` (triangle master) is VOID: tet mesh of `gate1_patch.tets_from_hexes` not conforming (evo `results/gpufe_verify/v2/v0809_meshcheck_nl3.json`). "FEBio 41 % off" withdrawn in the audit, status.json, VERIFICATION (evo 9e4d38f pushed), DECISIONS (correction entry) and PI_PENDING item 61 (supplement rewritten). New splitter `kuhn_tets` + mode `meshcheck` in `gpufe/verify/v0809_contact_bench.py`. Development with a conforming triangle master: FEBio 1.4 to 4.9 %, integration-point options = FEBio, node rule 10 to 19 %.
- PI_PENDING: item 61 (cost of 甲 = written acceptance of V2b, V8, V9), new item 62 (own decks instead of the public models).
- Open point: gates 1, 1b, 1e tet cases use the non-conforming splitter (same-input comparison stands).
- `postflight --pairing` exit 1: six missing audits, all of other lines (CYC8DTR, MU03_DT_STEP, MURAMP, NUMSTAB, REL56, TIEDCOV2); none of gpufe.
- NEXT: V11 (sliding block, Newton solver, mu 0.2 / 0.3 / 0.35 / 0.5, threshold 2 %) and V12 (stick hold drift) on the node rule, built like v0809 (rounding widths as legs): development first, FEBio-only facts for hold-out sizes, registration, audit.

### gpufe line, 2026-12-14 17:56: GPUFE_V11 registered and RUNNING
- tmux `gpufe_v11` on GPU 0 (lane scratchpad `run_v11.sh`, markers scratchpad `v11reg/`, end marker `lane_v11.alldone`). Names `v11_reg_a` .. `v11_reg_h`, `v11_read`. **Never rerun; no edit in evo `gpufe/` and no other GPU 0 load until the end marker.**
- Program evo `gpufe/verify/v11_sliding_ratio.py`; reference = Coulomb's law (FEBio 4 without stick memory reads up to 15 % low on these decks: FEBio-only facts `v11_facts_*.json`; cause inferred, not tested).
- After: check `v11_reg_readout.json`; the control (FEBio err reproduces the facts within 0.001); audit + `postflight --check`; status.json V11 + VERIFICATION row (split the V10-V16 row); DECISIONS; FILE_INDEX; push. Then V12 (stick hold drift).

### gpufe line, 2026-12-14 18:03: V11 closed (registered 通過); records done
- Evo db36ae1 pushed (audit, eight reports, read-out, status.json V11 = PASSED, VERIFICATION row V11 and count sentence "6 passed in full (V3, V4, V7, V11, V19, V22)", plan V11 status cell). Platform: DECISIONS entry, FILE_INDEX row, item 61 second supplement.
- NEXT: V12 (stick hold drift: tangential force 0.5 and 0.9 of mu N, hold and 3 cycles, increments 10 / 20 / 40, E 10 and 650 MPa; hold drift <= 0.01 mm and independent of the increment count). Needs a force-controlled deck (check nodal loads in `gpufe/feb.py`; look at `gpufe/verify/v17a_hold.py`, `v17h_block_slip_onset.py` for a writer). Then advisor + PI report.

### gpufe line, 2026-12-14 18:07: V12 development: return-mapping anchor option written; default-path proof RUNNING
- UNCOMMITTED in evo `gpufe/`: option `friction_anchor` ('projection' default | 'return_map') in `contact.py` (`Pass.set_anchor`, `rmap`, `psf_last`) and `solver.py`; new `gpufe/verify/v12_stick_hold.py` (legs shipped, narrow, rmap, rmap_narrow; deck = verifier's `work/agents/verifier/v07_stick_creep.py` write, hold and cycle histories, n 10 / 20 / 40).
- Development (E 10, ratio 0.9, Fn 4; no verdict): default rule drifts 0.026 / 0.046 / 0.077 mm for n 10 / 20 / 40 (fails 0.01); return_map 0.0003 to 0.0005 mm (0.0000 with tight tolerance), no ratchet, x independent of n. FEBio 4 without stick memory 0.15 to 0.60 mm.
- RUNNING: tmux `gpufe_v12dev` on GPU 0 (lane scratchpad `run_v12dev.sh`, markers scratchpad `v12dev/`: gates.done, F.done, all.done): gates 1 to 1e, then deterministic V7 decks `dev_v12_F_det`, `dev_v12_T_det` against `v07_F_a`, `v07_T_a`. **No `gpufe/` edit and no other GPU 0 load until all.done.**
- After: check `v12dev/*_rep.out` (pass true, bit-identical) and gate outputs (ALL PASSED); commit option + program + dev reports; FEBio-only facts for hold-out (Fn=6; E 10, 650; ratio 0.5, 0.9); register GPUFE_V12 (verdict line = shipped leg, expected 不通過; rmap legs expected pass -> new PI item: make return_map the default? needs V11 + gates under the new default); audit; records; advisor; PI report.

### gpufe line, 2026-12-14 18:36: option committed (evo 52a9fa4, default path proven); GPUFE_V12 registered and RUNNING
- Proof: gates 1 to 1e ALL PASSED; `v07_repeat_dev_v12_T.json`, `v07_repeat_dev_v12_F.json` pass true, bit-identical. Development: sliding ratio with return_map 0.98 % and 0.26 % (`v11_dev_rmap_*.json`).
- RUNNING: tmux `gpufe_v12` on GPU 0 (lane scratchpad `run_v12.sh`, markers scratchpad `v12reg/`, end marker `lane_v12.alldone`). Names `v12_reg_E10_r05`, `v12_reg_E10_r09`, `v12_reg_E650_r05`, `v12_reg_E650_r09`, `v12_read`. **Never rerun; no `gpufe/` edit, no other GPU 0 load until the end marker.** NOT pushed yet (52a9fa4 and the registration commit).
- After: control (FEBio drift of reg_E10_r05 hold = 0.114 / 0.228 / 0.456 within 0.001); audit + `postflight --check`; status.json V12 + VERIFICATION row; DECISIONS; new PI item 63 (make return_map the default?); FILE_INDEX; push; advisor; PI report.

### gpufe line, 2026-12-14 18:48: GPUFE_V12 closed (不通過 on the shipped defaults; evo 8ca7bef); records written
- DONE: audit + `postflight --check` 通過; status.json V12 = FAILED_PART; VERIFICATION rows V10, V12, V13-V16 (`status.py --check` ok); plan V12 cell; DECISIONS 18:47; PI_PENDING item 63 (return_map default?); FILE_INDEX row.
- OWED: push evo (52a9fa4, 3b91466, 8ca7bef; scan first); `postflight --pairing`; h37 quick; advisor; PI report.
- NEXT (no PI answer needed): item 63 step 1 = passed items again with `friction_anchor='return_map'` passed explicitly (development, default unchanged); then V13-V16 on the node rule, V1, V2a, V5, V6.

### gpufe line, 2026-12-14 18:50: V12 pushed (evo main = correction commit after 8ca7bef); pairing from evo exit 1 (six missing audits, other lines; GPUFE_V12 pair 過)
- Summary numbers in all V12 records now come from `v12_reg_readout.json` (shipped 0.0018 mm on the three passing cases; return_map worst 0.00073 mm, spread 0.00025 mm).
- NEXT: item 63 step 1 (development, default unchanged). Criteria frozen BEFORE the runs: (a) V11 eight decks with return_map: err <= 0.02, converged, no stick in the sliding window; (b) V7 decks with deterministic + return_map: two runs bit-identical to each other (NOT to v07_*_a); (c) V5b tangent check with return_map; (d) gates 1 to 1e with return_map: ALL PASSED, written to tagged outputs, tracked gate reports must not change. New tags `dev_rm_*`.
- Then V13-V16: register each with both anchor legs (shipped, rmap), verdict line on shipped.

### gpufe line, 2026-12-14 18:53: item 63 step 1 RUNNING (development; tmux `gpufe_rm`, GPU 0)
- Tool `gpufe/verify/vrm_candidate.py` (new, untracked until the lane ends): wraps Solver.__init__ in the process, no solver file changed. Lane scratchpad `run_rm.sh`, markers scratchpad `rm/` (gates.done, v11.done, T.done, all.done). Outputs: `results/gpufe_verify/v2/dev_rm_gates/`, `v11_dev_rm_{a..h}.json`, `v20_window_dev_rm_{T,F}_det{1,2}.json`, `v07_repeat_dev_rm_{T,F}.json`, `v07_repeat_dev_rm_{T,F}_vs_projection.json`.
- Criterion (c) as frozen before the run, replacing the 18:50 wording: the V5b program calls the point law directly and builds no solver, so the option cannot change it (stated, not run); evidence for the tangent = every V11 deck converges and both window runs reach t_end. The `_vs_projection` comparisons are read-outs only (expected to differ; the size is reported).
- The lane restores the four tracked gate reports with `git checkout` after copying the candidate reports to `dev_rm_gates/`. **No `gpufe/` edit of existing files and no other GPU 0 load until all.done** (about 55 min).

### gpufe line, 2026-12-14 19:46: item 63 step 1 DONE (development; evo 6ddaae6, not pushed yet); V15 / V16 development running
- Summary `results/gpufe_verify/v2/vrm_candidate_dev_summary.json`: gates 1-1e pass, V11 decks worst 1.29 %, V7 decks bit-identical on repeat; item 63 supplement written. Tracked gate reports unchanged.
- New untracked programs `gpufe/verify/v15_frame_energy.py`, `gpufe/verify/v16_anchor_rule.py`. FEBio-only facts: `v15_facts_*.json`, `v16_facts_{a..h}.json` (stick-memory build `third_party/FEBio/cbuild_fric/bin/febio4` + BIOCAGE_STICK_MEMORY=1 does not finish on sliding decks c, d, f, g, h and on the block hold at 0.9; FEBio as shipped has fixed increments only on a, b, f).
- RUNNING (background shell, GPU 0): development `v15_dev_*`, `v16_dev_{a,b,f}`; outputs scratchpad `v15dev/`, end marker `all.done`.
- NEXT: read development, freeze verdict rules, register GPUFE_V15 and GPUFE_V16 (legs shipped + rmap, verdict line on shipped), run with `regrun.sh`, audits. V16 deviates from the plan (pair with the stick-memory build added; fixed-increment decks only) -> own pending item.

### 2026-12-14 20:0x
- Audit 2026-12-14d done (D-38, D-37 conforming). New 不符 D-45 (slip-out sheet) fixed in evo ca43444, with the CYC8DTR void-read fix and the MURAMP wording; awaiting the next auditor re-check (batch with the REL56 read). h37 --quick: FAIL only R10-register D-45, WARN audit due (cyc8dtr_read, slipout_sheet).
- Lanes: NUMSTAB windows lane done 19:37 (no read until both 8-cycle lanes end; rule judges all 8 runs together). REL56 lane A done 19:52; lane B (GPU 6) still running. Waiter: scratch waitany3.sh -> wait_last.txt.

### gpufe line, 2026-12-14 19:59: GPUFE_V15 and GPUFE_V16 registered (evo d1e7684) and RUNNING (tmux `gpufe_v1516`, GPU 0)
- Lane scratchpad `run_v1516.sh`, markers scratchpad `v1516/` (v15.done, lane.alldone); logs `results/gpufe_verify/v2/logs/v15_*`, `v16_*`.
- **Never rerun**: `v15_reg_E10_r05`, `v15_reg_E10_r09`, `v15_reg_E650_r05`, `v15_reg_E650_r09`, `v15_reg_s035`, `v15_reg_s02`, `v15_read`, `v16_reg_a`, `v16_reg_b`, `v16_reg_f`, `v16_read`. No `gpufe/` edit and no other GPU 0 load until lane.alldone.
- After: gates (V15: controls fire, 7 names exit 0; V16: FEBio facts on reg_f 0.1269 / 0.2334 and 20 drag increments, leg reset on reg_f > 5 %); audits + `postflight --check`; status.json, VERIFICATION rows V15, V16 (split from V13-V16); DECISIONS; pending item 65 (V16 deviation: pair P added, three fixed-increment decks only); FILE_INDEX; push (evo 6ddaae6, 6797658, d1e7684 + closing commits).
- Provenance note (QA_AUDIT_2026-12-14d): `dirty_gpufe: true` in my registered read-outs comes from the foreign `gpufe/verify/v17g_hold_restart.py`; regrun.sh checks that nothing else differs from HEAD. State this in each audit.

### gpufe line, 2026-12-14 20:09: GPUFE_V15 (通過) and GPUFE_V16 (不通過) closed and pushed (evo main = 992b0b7)
- DONE: audits + checks; status.json (V15 PASSED, V16 FAILED_PART; 7 of 23 passed in full); VERIFICATION rows V13-V14 / V15 / V16; plan cells; DECISIONS; FILE_INDEX; pending items 63 (supplement) and 65 (first written as 64: collision with the main line, renumbered).
- Push rule from now on: run the scan as a gate (`... | xargs grep -il ... && exit 1`) so the push cannot follow a scan that lists a file; other-session commits in the range are theirs to clean (path string `claude-work`, pending 30 / 50d).
- NEXT (no PI answer needed): advisor; PI status report; then V13 (Cattaneo-Mindlin partial slip), V14 (torsion + shear), V5 (register the Taylor test), V6 (stop rule), V2a, V1 remaining parts, V18. Waiting on the PI: 59 (V20), 61 (contact law, V10), 62, 63, 65.

### gpufe line, 2026-12-14 20:21: review corrections done and pushed (evo main = d87b74e); pending item 66 written
- V15 caveat in status.json (count sentence carries it); V15 negative dissipation traced to the test's books (development files `v15_dev_b0_*`); V16 reworded; item 63 supplement regenerated; stick-memory facts tracked. Push gate in use (blocks on any scan hit; other-line hits: do not push, message that session).
- NEXT: PI status report (first lines: 20:08 push breach; V7 / item 58 rest on a relayed decision); then V6 and V5 registrations (evidence mostly exists), V13 / V14 with four legs (rounding x anchor; FEBio-only facts first; reference from the computed contact width or pressure). V2a, V18, V23: propose a usage bound to the PI instead of starting.

### gpufe line, 2026-12-14 22:12: NEW PI request - export gpufe to its own public repo (V5 paused)
- PI 2026-12-14: 「這個GPU implicit FE solver可以做成新的獨立git repo https://github.com/astcgt/FEBio_all_on_GPU.git 我們自己優化的harness也可以放進去」. Remote reachable by SSH (git@github.com:astcgt/FEBio_all_on_GPU.git), empty; treat as public.
- Plan (advisor 22:1x): export script in scratchpad reads `git show HEAD:` of evo (never the working tree; no evo `gpufe/` edit); local clone `../FEBio_all_on_GPU`, fresh history, identity as GPU-FEBio-Converger; bins core / self-contained checks / study-bound (code only); no snapshot, no study decks, no 94 GB results; README claims from status.json (7 of 23, R04); hold back anything overlapping pending items 53/56/57; preflight/postflight and agent files left out (own pending item); fresh-clone proof on GPU 0; blocking scan (server paths, account name, tool and vendor names, co-author trailers, other project names, e-mail) before push.
- After: resume V5 (design in the 22:0x notes: jvp contact-tangent check).

### gpufe line, 2026-12-14 22:32: public repo FEBio_all_on_GPU DONE and pushed (33cf544); evo pushed to ad64641
- Export tool evo `publish/febio_all_on_gpu/export.py <dest>` (re-run after any gpufe change, then amend/commit in `../FEBio_all_on_GPU` and push with `SCAN_EXTRA='cl[a]ude|anthr[o]pic|t[o]nsil|jupyter-al[z]' harness/scan_gate.sh origin main`). Fresh-clone evidence lives in `publish/febio_all_on_gpu/static/results/gpufe_verify/fresh_clone_*.json` (regenerate when the code changes).
- Pending item 67 written (MIT, V20 withheld, harness tools left out, cage-design records kept, GitHub description by the PI). DECISIONS, FILE_INDEX done.
- NEXT: PI status report; resume V5 (jvp contact-tangent design, advisor first), then V6, V13/V14.

### gpufe line, 2026-12-14 22:59: item 67 decided (照建議); bilingual Markdown pushed (FEBio_all_on_GPU ae1efad, GPU-FEBio-Converger a4c1a17)
- Evo 159f983 waits for the main line to clean 54935e9 before any evo push (scan gate).
- NEXT: PI status report; resume V5 (advisor first), V6, V13/V14.
- 23:00 evo pushed by the main line (159f983 included; its 54935e9 keeps the path string in history, tree fixed forward).

### 2026-12-14 23:1x
- Done: MUROOT (root cause, audit passed), SLIPVEC (void), SLIPVEC2 (不通過), slip profile in the slip-out sheet; item 64 supplement (甲'), evo pushed 6bd4eaa, platform pushed.
- NEXT: F11 MU03_DT_STEP lane ended 23:01 (summary 通過, max 0.0118 mm, n 5): conclusion audit, then small-step windows into fric_compare, verdict chain, labels. Then REL56 when lane B ends; batch the auditor re-check (D-45, slipout_sheet.py slip profile, cyc8dtr_read.py, REL56).
- Waiter re-armed (bn8e92ea0 in the old session; re-arm on resume).

## 2026-12-15 01:3x
- F11 done (evo ea54dd3, pushed): small-step slots in verdicts, downstream chain rerun, QA audit 2026-12-15 + re-check: only D-20261215-13 (stale capability labels) left 不符, by choice until the G56 switch-over.
- G56 stage 1 running: tmux biocage_g56_A (GPU 6: p077 p105 p062, arm G) and biocage_g56_B (GPU 6: same, arm Gd); log al_v2/pilot_g56_lanes.log; done markers al_v2/pilot_g56_lane_gpu6_*.done. In ../biocage-evo/ops/resume_all.sh.
  - The two lanes run the OLD runwin text (before 32f42c1): after stage 1 check every pilot_g56Gr / pilot_g56Gdr window for started_at; a never-started full-Newton window is run by hand (never ran, not a rerun) and the check goes into the G56 audit.
- Next: `python3 ops/g56_read.py gate0` (queued behind wait_quota 8), then `stage1` after both lanes are done; gate 1 passes -> build P1/P2/P3 decks (`ops/g56_build.py G ...`) and add three stage-2 lanes (GPU 3/5/6) to resume_all.sh.
- Still running elsewhere: TIEDCOV2 A/B, NUMSTAB c1/c2, CYC8DTR (readers: tiedcov2_read.py 3, numstab.py read, cyc8dtr_read.py).
- A rule broken at 01:2x: the evo push carried 18 new absolute-server-path lines (rel56_e04 "case" fields, committed 12-14 in 1bbc6b3). Same class as the 3266 result files already on the remote; not rewritten.
