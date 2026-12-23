# QA audit 2026-12-24: closing records of the gpufe verification line

Written 2026-12-24 01:11 by the independent auditor role (layer B of `human_study/qa/QA_SYSTEM.md`). Narrow audit, read-only.
Not done here, by instruction: no edit of `human_study/qa/QA_SPEC.json`, no QA status check run, no GPU or FEBio run, no fix.

Audited state: evo `biocage-evo` files as committed in 3a3a7d6, ebb22d6, 804ce96 (unchanged in the working tree at evo HEAD 2425e6a);
public clone `FEBio_all_on_GPU` working tree (HEAD a42a87b plus an uncommitted export from evo 804ce96); platform
`human_study/DECISIONS.md` and `human_study/PI_PENDING_DECISIONS.md` as on disk.

Status words: 符合 (matches) / 不符 (does not match) / 未實作 (not implemented) / 實作時自選 (chosen at implementation, for the PI's sign-off, not a bug) / PI待決 (waits for the PI).
"Cannot be verified" is written where no file proves a statement either way.

Paths: `E:` = biocage-evo, `P:` = FEBio_all_on_GPU (public clone), no prefix = platform repository.

## 1. 不符 first (3: 2 blocking, 1 should fix; all are statements; no reported number changes)

| # | File:line | Sentence at fault | What the evidence says | Numbers that change |
|---|---|---|---|---|
| B1 | `P:README.md:22`, `P:README.zh-TW.md:22`; source `E:results/gpufe_verify/VERIFICATION.md:24-25`; `E:gpufe/verify/status.py:15,17` | "V6 OPEN ... (OPEN: not started. DEV: in development ...)"; evo: "DEV = ... no registration, no audit. OPEN = not started." | V6 has two registered checks with audits: `GPUFE_V6R` 不通過 and `GPUFE_V6W` 無法判定 (`E:results/gpufe_verify/status.json`, list `registered`), plus two development blocks. The same documents say V6 ended "not passed" (`E:...VERIFICATION.md:82`). V5 (DEV) has four registrations with audits. The Chinese count sentence lists the items with a failed part (V2, V8, V9, V12, V16, V20, V21) and leaves V6 out (`P:README.zh-TW.md:20`), because the list is built from the status word only. The word OPEN for V6 is the rule of its registration (`E:results/gpufe_verify/v2/GPUFE_V6R_PREREGISTRATION.md:37`), so the word is not the error; the legend is. The legend makes a registered fail read as "never tested". The legend is in the public repository since 33cf544 (2026-12-14); it is wrong for V6 since 62a0c90 (2026-12-23), where V6R is in `registered` and the README lists "V6 OPEN". **Stops: the public push** (README in both languages); the evo legend is should fix, because the evo row of V6 states the V6R result. | none (8 of 23 stays) |
| B2 | `E:results/gpufe_verify/VERIFICATION.md:3` | "independent audits: 2026-12-13, ..., and the audit of the closing named in that section" | The section "Closing" (lines 58-131) names no audit. No file name of an audit of the closing is in the record. When the sentence was committed (00:58) no audit of the closing existed. The line states a review that the record cannot show. **Stops: the evo push only** (the public record is generated and does not carry the sentence). | none |
| S1 (should fix) | `E:results/gpufe_verify/status.json:72`; `P:results/gpufe_verify/status.json:68` | V12 `accepted`: "platform pending item 63 on the default is not answered" | Item 63 was read as option 甲 from the general answer of 2026-12-22 (`human_study/PI_PENDING_DECISIONS.md:506`; `human_study/DECISIONS.md:3897`); only the second word 「63 改」 is missing. Row in section 2. | none |

## 2. Table: decision text | location | status | evidence

| Decision text (source) | Location | Status | Evidence |
|---|---|---|---|
| Item 93 option 甲: 「這七項照現況停下，列入「負責人接受的未完成／未通過項目」」 (`human_study/PI_PENDING_DECISIONS.md:1192`; reading `human_study/DECISIONS.md:4392`) | `E:results/gpufe_verify/status.json:31,61,72,95,102,122,130` (`accepted` of V5, V10, V12, V16, V18, V21, V23) | 符合 | Each text names the general answer of 2026-12-24 00:3x, item 93, option A, "read as A", and the words to revoke. Status words unchanged (compared with the file before 3a3a7d6: only `accepted`, the V6 note and the block `closed` differ; `registered` equal, 29 entries). |
| Item 93 option 甲: 「這個接受只用來結案，不用來解除 R04：... 這條限制永久保留，能力標籤維持暫停，設計判定照舊只用 FEBio」 (`...PI_PENDING_DECISIONS.md:1192`) | `E:...status.json:327`; `E:...VERIFICATION.md:7,13,69-72`; `E:docs/GPUFE_VERIFICATION_PLAN.md:4,124`; `P:README.md:18,24-25` | 符合 | "for good" is in the option the PI was shown (永久保留). `human_study/platform_capabilities.json`: GPUFE `suspended`, R04 text unchanged (no GPUFE or R04 line in the diff of the two 12-24 commits). No sentence lifts or weakens R04. |
| Item 93 option 甲: 「兩個預設關閉的選項 ... 留在程式裡，預設不改」 | `E:gpufe/solver.py:43` (`friction_anchor='projection'`), `E:gpufe/newton.py:69` (`deterministic=False, diverge_guard=None`) | 符合 | Between the commit before 3a3a7d6 and HEAD only four files under `gpufe/verify/` changed; no solver file. Plan rows: only the status column of V5, V6, V10, V12, V16, V18, V21, V23 changed; no threshold cell. |
| Item 92 option 甲: 「上限 GPU 1 小時、一個工作段、只做開發（不下判定）... 不改預設、不動門檻、不啟動 FEBio」 (`...PI_PENDING_DECISIONS.md:1174`) | `E:gpufe/verify/v06j_first_increment_read.py`; `E:results/gpufe_verify/v2/v06j_first_increment_dev.json`; `E:...v2/v20_window_dev_v6f_*.json` | 符合 | Ten reports stamped 00:39:42 to 00:47:56, about 9 minutes; rule E, `deterministic` on; no FEBio; JSON note "development read-out, no verdict"; no entry added to `registered`. |
| Item 92 option 甲: 「只算到 t 2.05」 | `E:...v2/v20_window_dev_v6f_*.json` (`stop: "stop_at 2.02"`) | 實作時自選 | The runs stop at t 2.02. The records say "read at t 2.01 and checked at t 2.02" and do not say that the option's t 2.05 was shortened. No result depends on it (the difference is complete at t 2.01). |
| Item 92 option 甲, outcome (1): 「一階收斂 → ... 我再提一次註冊」 against the reading 「做到直接結束」 = no further registration (`human_study/DECISIONS.md:4391`) | `E:...VERIFICATION.md:41,63`; `E:...status.json:35`; `E:docs/GPUFE_VERIFICATION_PLAN.md:49` | 實作時自選 | The Closing section words it as this line's reading (line 63). The V6 row, the status note and the plan row write it as the PI's act: "No further registration follows (PI 2026-12-24)", "By the PI's answer of 2026-12-24 no further registration follows". Item 93 option 甲 supports the reading (「甲的小工作段做完也照同樣方式收」), but the PI did not write the sentence. |
| Item 61 option 甲 (V2b, V8, V9 accepted), item 62 option 甲 (own decks); general answer 2026-12-22 (`...PI_PENDING_DECISIONS.md:470,499`; `human_study/DECISIONS.md:3892-3896`) | `E:...status.json:18,51,57` | 符合 | Date, item and option right; each text says "general answer". Recommended option in the pending file is 甲 in both items. |
| Item 80 read as 丙 (V13, V14, V20 stop; general answer 2026-12-23 11:3x; `human_study/DECISIONS.md:4225`) | `E:...status.json:76,80,117`; `E:...VERIFICATION.md:48,54,81` | 符合 for date, item and disclosure; option: cannot be verified | The pending file marks 甲 as recommended (`...PI_PENDING_DECISIONS.md:916`). Option 丙 rests on a report of 07:5x that is not stored as a file. The texts disclose this ("the pending file itself still showed option A first; read as C"). The closing sentence shortens it to "the recommended option of ... 80" (`E:...status.json:325`). |
| Item 63: 「甲，方向是改成預設 ... 第二步照題目原文要您另外說「改」，所以預設還沒有改」 (`...PI_PENDING_DECISIONS.md:506`; `human_study/DECISIONS.md:3897`) | `E:...status.json:72` (V12 `accepted`); same text in `P:results/gpufe_verify/status.json:68` | 不符 (wording; should fix) | The text says "platform pending item 63 on the default is not answered". The record says item 63 was read as option 甲 from the general answer of 2026-12-22 (direction: make the option the default, in two steps); only the second word 「63 改」 is missing. Item 93 as shown to the PI carries the same loose sentence (line 1186). The default itself is unchanged, which matches. |
| Plan section 8: 「V1–V23 全過，或未過項由 PI 書面接受；qa-auditor 獨立核對；VERIFICATION.md 改寫」 with section 1 「限制 R04 在第 8 節條件達成前不解除」 | `E:docs/GPUFE_VERIFICATION_PLAN.md:4,8,106,124`; translation `E:publish/febio_all_on_gpu/translations/docs/GPUFE_VERIFICATION_PLAN.md:5,9,107,125` | 符合; one sentence 實作時自選 | Section 11 says that section 8 is met only in the letter of "accepted", that R04 is not lifted on that ground, and replaces the section 1 sentence by "R04 stays until the PI gives a new written decision". The replacement sentence is this line's drafting (the PI's option says 永久保留), so it goes to the sign-off list. |
| 「（放入harness）」 (PI 2026-12-24; reading `human_study/DECISIONS.md:4393`) | `E:gpufe/verify/refine_check.py`, `E:gpufe/verify/regrun.sh:20-23`, `E:gpufe/verify/status.py:25-31,58-61`, `P:harness/WORKFLOW.md` | 實作時自選 | Recorded as an interpretation in DECISIONS and in `E:...VERIFICATION.md:124`. Scope kept to the project's own verification scripts and text. |
| Withheld records (item 78 option 甲; items 53, 57) | `P:EXPORT_MANIFEST.json` (`withheld`: 20 entries) | 符合 | No file with `v20` or `V1B` in its name is tracked or untracked in the clone. Public `status.json` V20 note = "details withheld in this public copy". |

## 3. Answers to the seven questions

### A. Does any sentence claim more than was decided or shown?

- B1 and B2 above.
- Should fix. `P:README.md:98-99` and `P:README.zh-TW.md:94-95`: "A plan can be **closed** with open items only by a written acceptance of each one". The record says the opposite of "each one": "None is an answer to one item by its number" (`E:...VERIFICATION.md:86-87`). The check behind the sentence only tests that a text is present (section E).
- Should fix. `P:README.md:20`, `P:results/gpufe_verify/VERIFICATION.md:9`, `P:results/gpufe_verify/status.json:9`: "V1: passed with a gap accepted in writing by the project lead". The evo text says "the general answer of the PI of 2026-12-22 ("all as recommended"), platform pending item 75, option A". The public wording drops "general answer". In the public repository since 0ed6f18 (2026-12-23 04:22); not made by the closing. The public caveat of V19 also drops "self-authorised, the PI can set it back to part".
- Note. `P:harness/WORKFLOW.md:5`: "errors that actually happened while gpufe was verified" (older text). Beside "the solver is not verified" it can be read as a finished verification; the Chinese half (line 108, 「驗證 gpufe 時」) cannot.
- Should fix (attribution, same kind as the row "no further registration" in section 2). `E:...VERIFICATION.md:5`: "The PI closed the verification plan on 2026-12-24". The PI wrote one general sentence; this line read it as option 甲 of item 93 and made the closing edits. Lines 60-64 and 86-87 of the same file say so correctly.
- Should fix. `E:...VERIFICATION.md:41` (V6 row): "tolerances / 10 on the deck increment changes nothing". The JSON gives a change of 0.03 % to 0.1 % of the first difference, and the row drops the limit that the Closing section states (section D).
- Not found: a sentence that says verified, complete or passed for something not passed; R04 lifted or weakened; a label change; a default or threshold change; "for good" without basis.

### B. `accepted` texts and status words

- All 14 gpufe items that are not PASSED carry an `accepted` text (V2, V5, V6, V8, V9, V10, V12, V13, V14, V16, V18, V20, V21, V23). Each names a PI answer that exists verbatim, with the right date and pending item. Options: 61 甲, 62 甲, 93 甲 trace to the pending file (甲 marked as recommended); 92 甲 the same. Item 80 丙: cannot be verified from files (table row above).
- V12: the clause about item 63 is wrong (table row above).
- No status word changed in the closing (items and sub-items compared with the file before 3a3a7d6).
- Note. `E:gpufe/verify/status.py:24` prints all 14 texts under the label "failure accepted in writing by the PI". V10, V13, V14, V18, V23 were never run; they are not failures.

### C. Plan sections 1, 8 and 11

- No reading is left inside the plan under which R04 counts as lifted: header note (line 4), section 11 bullet 2 (line 124) and the closing sentence all say that R04 stays.
- Note. Sections 1 (line 8) and 8 (line 106) are unchanged and carry no pointer to section 11. A quotation of either alone still reads "acceptance in writing meets the condition for lifting R04". After this audit and the rewrite of the record, all three clauses of section 8 are met in the letter.
- Note. Outside the plan, the R04 text of `human_study/platform_capabilities.json` is still a condition (「gate 2-4 通過前不得用於排名」). Gates 2 to 4 (V18, V20, V21) did not pass, so nothing lifts today; the text does not say "for good".
- Translation: sections 1, 8, 11 and the eight changed rows say the same as the Chinese source; nothing dropped or added. The stamp equals the hash of the exported Chinese text (42b6f235...).

### D. V6 development block

- Numbers. Every number in `E:...status.json:35`, `E:...VERIFICATION.md:41,95-122` and `E:docs/GPUFE_VERIFICATION_PLAN.md:49` equals `v06j_first_increment_dev.json`: slips, differences over the bound (50.1 / 30.9 / 15.7; 22.1 / 24.1 / 13.0; 58.1 / 33.1 / 16.8), ratios (0.62, 0.51; 1.09, 0.54; 0.57, 0.51), tolerance column (0.00028, 0.00058, 0.00095), residuals (1.6e-4 to 4.9e-4 N; 2.6e-9 to 1.0e-5 N; stored states 2.2e-3, 2.0e-4, 4.7e-5 N). The read-out recomputed from the fifteen reports equals the stored JSON. The nine level pairs all give REFINED with `refine_check.py`. The committed solver files are equal at the commits stamped in the reports that were compared (fcb09c5, f69fc0a, a56abca: no difference under `gpufe/` outside `gpufe/verify/`). All fifteen reports carry `dirty_gpufe: true`; what was uncommitted at run time cannot be verified.
- Class words follow the bands of the program (`v06j_first_increment_read.py:28,67-70`): p065 and p076 "increment" with first order true, p067 "neither" (r1 1.094 > 0.70), overall "mixed".
- Should fix, cannot be verified. `E:...VERIFICATION.md:100-101,109`, `E:...status.json:35`, plan row line 49, translation line 50: "The classes and their bands were written in the read-out program before the runs". No file proves the order: the program and the results are in one commit (3a3a7d6, 00:53); the file time of the program is 00:48:49, later than the last run report (00:48:28) and 0.04 s before the result file; the checkpoint line that states the bands is not committed. The statement can be true (a copy made after the lane ended would give these times). It is the line's own account.
- Extrapolation sentence (`E:...VERIFICATION.md:117-118`). Arithmetic right for a ratio of exactly 0.5: p065 15.70 / 16 = 0.98, p067 13.01 / 16 = 0.81, p076 16.78 / 16 = 1.05 and / 32 = 0.52. Wording: fair as a conditional, but thin. Each design has one measured ratio "from the second halving on" (0.508, 0.539, 0.508), all above 0.5. With its own measured ratio every design is outside the bound at 64 and 128 sub-steps (p065 1.05, p067 1.10, p076 1.12) and inside at 128 and 256. The sentence should give that range, or say "128 and 256 with the measured ratios". Same point for line 112: "From the second halving on, the differences halve" rests on one ratio per design.
- No sentence of the block is written as a verdict. "V6 ends not passed" rests on the registered V6R, not on the block.
- Causes. The first-order reading is worded as behaviour, not as a proven cause. The tolerance leg is reported with its limit in the Closing section (lines 114-116). Detail not in the record: "tolerances / 10" lowered the accepted residual of the first deck increment by only 6.5, 3.8 and 2.3 times (1.07e-3 to 1.65e-4, 1.67e-3 to 4.40e-4, 1.10e-3 to 4.88e-4 N), while the finer lists were accepted 2 to 5 orders deeper. So the leg is a weak test of "accepted too early"; the record's own conclusion ("not simply accepted too early at that depth") stays inside that.
- Note. "Ten new runs" (line 100): nine are the ladder; the tenth is a stand-in on the development design p014 that the section does not mention.

### E. `status.py --check` in the closed state (tried on altered copies of the two files)

Prints "CHECK ok" for a wrong state:
- `accepted` = one space, or = "x" (any non-empty text passes; the words of the decision are not checked);
- the key `closed` missing, `{}` or null while the record says closed (no closed-state check runs at all; the export program does catch a missing block, `E:publish/febio_all_on_gpu/export.py:204`);
- `closed.not_done` changed to "nothing" (the field is never read);
- the acceptance words removed from an item's row (only the first status word of the row is checked);
- the field `restriction` changed to "R04 lifted", or the sentence "Restriction R04 stays" in the record replaced by "R04 is lifted" outside the closing sentence;
- an item with a registered verdict 不通過 and the status word OPEN (V6 today).

Fails as it should: `accepted` empty or missing; a stale count sentence with the closing sentence present; a changed closing date; an item set to PASSED without an audit; V17 set to OPEN; an item moved to NOT_GPUFE.

Text against program: `P:harness/WORKFLOW.md:84-86` (and 175-177) says the check "fails unless every item ended in one of these two ways ... with the words of the decision". The program checks less than that.

### F. Public working tree

- Supported by the evo records: the closing sentence, the count sentence, the plan (translation and Chinese text), the harness text; `P:harness/WORKFLOW.md` equals its evo source; `status.py --check` prints "CHECK ok" in the clone. English and Chinese halves of `WORKFLOW.md` say the same (one wording point under A).
- Withheld records are still withheld (table row above).
- No e-mail address, no home or work path, no tool or assistant name in the added lines of the ten changed files or in the two untracked files.
- Note. `P:gpufe/verify/refine_check.py:9` and `P:gpufe/verify/v06j_first_increment_read.py:24` carry `# preflight-env: /opt/tljh/user/bin/python3`, a path of the server's Python. The same line is already in 30 tracked public files.
- Note, not made by this export. `P:gpufe/verify/v02b_contact_resultant.py:78` holds the comment "FEBio forms the tie again at the restart", the withheld finding of items 53 / 78 in one line. Public since 2026-12-14.
- Note. `P:README.md:18` and the generated record carry the internal words "PI", "this line", "platform pending items 61, 62, 80, 92 and 93", while the caveats two lines below say "project lead". A public reader cannot open the pending items.
- Note. The V6 note of the public `status.json` cites `v2/v06j_first_increment_dev.json`; that file and the `v6f` run reports are not exported, and the runner that makes them is withheld. The read-out program is exported without its inputs.
- Note. The public plan says "the Chinese original follows below, unchanged"; two lines differ from the evo source (role names removed; the manifest lists both as "internal tool name removed").

### G. Anything else

- Registered audits of V6 (`E:results/gpufe_verify/v2/GPUFE_V6R_CONCLUSION_AUDIT.md`, `GPUFE_V6W_CONCLUSION_AUDIT.md`): not changed by the closing (last commits 2026-12-23 14:40 and 12:54). Verdict lines 不通過 (line 6) and 無法判定 (line 5) equal the list `registered`; the conclusion-audit check passes on both (0 fail, 0 cannot be verified); V6R carries the revision line of 14:4x (line 4). No finding.
- Should fix. Plan status column (`E:docs/GPUFE_VERIFICATION_PLAN.md:3,40,55,56,79,80`, same rows in the public plan). The header note says the column is the state of 2026-11-05, "left unchanged on purpose". Thirteen rows now carry later states, eight of them the closing sentence. The rest still read as in November: V20 = "未跑" (not run) although it was registered twice, failed in part and is an accepted item (item 80); V2b, V8, V9 = "新測試" with no acceptance words (items 61, 62); V21 = "未跑；2026-12-24 結案 ... 接受為未過且未完成" ("not run" and "not passed" in one cell). Rows V13 and V14 carry the acceptance of item 80 with its disclosure; their thresholds are unchanged.

- B1 (the legend of OPEN and DEV).
- Should fix. `E:...status.json:72`: item 63 "not answered" (table row above). Two general answers point in different directions here: 63 甲 (direction: make the option the default) and 93 甲 (stop as is, default unchanged). The PI should see that the closing keeps the default against the direction of 63 甲.
- Note. At the time of this audit `human_study/DECISIONS.md` has no entry for the block result or the closing edits, and pending items 92 and 93 have no execution record. The record cites DECISIONS 2026-12-24 00:37 for the reading only, which exists.

## 4. Sign-off list (實作時自選)

1. Block of item 92 run to t 2.02, not t 2.05 as the option says.
2. "No further registration" for V6 as the reading of 「做到直接結束」 (option 甲 of item 92 had promised a proposal on outcome 1).
3. Reading of 「（放入harness）」 as the project's verification scripts and `WORKFLOW.md` only.
4. Plan section 11: the section 1 sentence now reads "R04 stays until the PI gives a new written decision".
5. Item 80 read as 丙 from a report table while the pending file showed 甲 first (already disclosed in the records).
6. V6 keeps the word OPEN after a registered fail (rule of the registration GPUFE_V6R); the legend then needs a correct meaning for OPEN.

## 5. PI待決

1. Item 63, second step (「63 改」): not given. The closing leaves the default unchanged.
2. Whether the R04 text of the capability registry should say what option 甲 of item 93 says (kept for good, lifted only by a new written decision).

## 6. Limits of this audit

- The reports of 2026-12-22, 2026-12-23 07:5x and 14:4x that the PI answered are not stored as files; what the PI was shown was read from the pending file and DECISIONS only.
- No registered or development run was repeated. The read-out was recomputed from the stored reports.
- `human_study/qa/QA_SPEC.json` was not updated (instruction of this audit); its `meta.last_llm_audit` still reads 2026-12-23 13:10.
