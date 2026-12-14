# 測試品質稽核（層 B）2026-12-13：gpufe（自製 GPU 隱式求解器）專項

- 範圍：2026-12-13 的 gpufe 工作。計畫 `../biocage-evo/docs/GPUFE_VERIFICATION_PLAN.md`；狀態紀錄 `../biocage-evo/results/gpufe_verify/VERIFICATION.md`；六份預先註冊與結論稽核（`../biocage-evo/results/gpufe_verify/v2/GPUFE_{V22,V21A,V21C,V21D,STAGE1A,V3}_*.md`）；`human_study/PI_PENDING_DECISIONS.md` 第 46-49 題；`human_study/DECISIONS.md` 第 3238、3248、3257、3267 行四條 gpufe 條目。
- 方法：先讀決策與註冊原文，再讀程式與結果檔，自己重算。唯讀。沒有啟動 GPU 工作，沒有啟動 FEBio。只寫本檔與 `qa/QA_SPEC.json`。
- 開始時的層 A 狀態（`python scripts/8_audit/h37_qa_check.py --quick`，18:05）：overall WARN。R10-register PASS（527 條、不符 0）。R10-llm-audit-due WARN：閘門檔 `../biocage-evo/ops/collect_split.py`、`../biocage-evo/ops/verdict_chain.sh` 在 07:43 之後改過；四條 gpufe 決策條目未稽核。
- 狀態詞：符合／不符／未實作／實作時自選／PI待決。發現的判定詞：成立／不成立／無法驗證。嚴重度 H／M／L。

## 不符（最上方）

**程式與 PI 決策的「不符」：0 條。** R04 成立：四支判定程式（`fric_compare.py`、`collect_split.py`、`e07_batch.py`、`verdict_chain.sh`）內 gpufe 字樣 0 處；`platform_capabilities.json` 的 `configs.GPUFE.suspended` 與 `restrictions.R04` 都在（檔案 mtime 08:02，早於 gpufe 工作）。沒有任何紀錄說 gpufe 可以用來排名或判定。

**紀錄與證據檔對不上、會改變已報告數字的地方（都不改任何 PASSED／FAILED 判定）：**

| 已報告的數字 | 出處 | 應改成 |
|---|---|---|
| 「23 項通過 4 項」 | VERIFICATION.md:5；DECISIONS:3267、3272；待決第 49 題 :293 | V5b 是 V5 的子列，V5 本身是 DEV。照編號：23 個編號裡 3 個全過（V22、V3、V4），另加子項 V5b。照計畫表列數：25 列裡 4 列。 |
| 「通過 1 項」「其餘 21 項」 | 待決第 46 題 :259；第 49 題 :298 | 過期。與同檔 :293 的「4 項」矛盾。 |
| p093 多踩 6 個中間點 | VERIFICATION.md:96；V21D 稽核 :39；`v21d_readout.json` extra_points | 8 個（3.0125、3.025 也是切半產生的點；讀出程式第 24 行只數 t > 3.05 的列）。 |
| 「彈跳高度增為 2.4 倍」 | VERIFICATION.md:137；V21C 註冊 :68、稽核 :61 | 2.4 倍是 C3 的 x 峰值（0.248 → 0.598）。高度（z 峰值）是 0.862 → 1.119，1.3 倍。細增量那一次停在 t 3.16，峰值只是下限。 |
| 「12 種材料」 | VERIFICATION.md:28；DECISIONS:3269；V3 稽核 :10 | 12 個材料區塊、9 組不同參數；骨與軟骨終板 3 組與調參檔 p014 相同，開發時沒用過的是 6 組 cage 參數。 |

## 1. 決策登記（寫入 QA_SPEC.json）

| 決策原文 | 程式位置 | 狀態 | 證據 |
|---|---|---|---|
| DECISIONS:3238-3246「development of gpufe resumed; R04 unchanged … Label GPUFE stays 暫停」；V22 9.3／9.4 倍、2.7／2.3 % | `platform_capabilities.json` configs.GPUFE、restrictions.R04；四支判定程式；`v22_speed_p062_tied.json`、`v22_speed_p063_tied.json` | 實作時自選（D-20261213-28） | 解讀是主線自選（待決第 46 題）。R04 與標籤在程式上成立。total_wall_s 91.04／93.10；844.6／871.3 → 9.28／9.36；max_rel 0.02685／0.02255；cuts 0。 |
| DECISIONS:3248-3255「static steps keep 0.005 mm, dynamic steps use 1e-5 mm」；V21a not passed | `gpufe/newton.py:41-50`、`:738-747`；`gpufe/contact.py:175`；三個 `v20_window_v21a_*.json` | 實作時自選（D-20261213-29） | 預設 contact_delta=None（0.005）、contact_delta_dynamic=1e-5、rigid_static_kin=True。終點差 0.01328／0.02827／0.03606；全程 0.04086／0.09159／0.03606；L 0.0393／0.0666／0.0432。程式版本無法驗證（見發現 6）。 |
| DECISIONS:3257-3265「options time_points, dyn_inc_factor」；V21C void；V21D not passed | `gpufe/newton.py:43-44`、`:685`、`:698-700`；`verify/v21c_matched_points.py:17,64-69`；`verify/v21_holdout_readout.py:16,28-31,36` | 符合（D-20261213-30） | dyn_inc_factor=1、time_points=None。L = max(0.05 × FEBio 終點滑動量，0.02)；C3 x、z 5 %；V21C 0.010 mm。讀數與結果檔相同。附註：extra_points 少算 2 個。 |
| DECISIONS:3267-3272「V3, V4, V5b registered and passed; status 4 of 23」 | `verify/v04_objectivity.py:28-42`；`verify/v05b_stick_slip_normal.py:26-46`；`verify/v03_materials.py:93-99` | 實作時自選（D-20261213-31） | 判定數字與結果檔相同。計數方式、對照設計、「12 種」見上表與發現 1、5；「0.4-4.8 N」見發現 4。 |

## 2. 發現（只列有問題的；沒問題的只給數量）

核對過且成立的：六份註冊的 (a) 註冊 commit 早於結果檔時間 6／6；(b) VERIFICATION.md 兩張比對表、V22、V3、V4、V5b 各列的數字，以及待決第 47-49 題與四條 DECISIONS 條目裡我逐一對過的數字，都與結果檔相同（例外列在下面；沒有對的數字列在第 8 節）；(c) 判定照註冊自己的規則 6／6；讀出程式的門檻與註冊相同 3／3；newton.py 五個選項的預設值與紀錄相同 5／5。

| # | 寫下的說法 | 證據 | 判定 | 嚴重度 | 要更正的事 |
|---|---|---|---|---|---|
| 1 | 「4 of 23 items passed (V22, V3, V4, V5b)」 | 計畫第 4 節表格 25 列；V5 列是 DEV（VERIFICATION.md:30） | 不成立（單位混用） | M | 改成「23 個編號裡 3 個全過，另加子項 V5b」，或分母改 25 列。同步改待決第 46、49 題與 DECISIONS:3267、3272。 |
| 2 | 待決第 49 題標題「正式的 FEBio 計算也受影響」；:292「（FEBio 0.03-0.09 毫米）取決於時間增量，不是收斂的數字」；VERIFICATION.md:78 與 DECISIONS:3258「Neither solver is converged in time」 | 今天沒有第二種增量的 FEBio 計算（VERIFICATION.md:141 自述）。V21C 註冊 :65 明寫這句「只能寫成推論」。FEBio 這一側的證據只有計畫第 5 節（p139、p062：t 3.5 的平移隨增量數增加），當時歸因於黏著點重設；VERIFICATION.md:139-141 自己寫「機制可能不同」。 | 不成立（超出證據） | M | 三處都改成推論句，並註明 FEBio 這一側沒有量。 |
| 3 | 待決第 49 題 :298「窗口前就差 0.02-0.05 毫米；這個差來自流程本身，不是任何一個求解器能消掉的」 | V21C 依註冊作廢（`v21c_matched_points.json` verdict void）；V21C 稽核 :56、:60 寫「不能說已解釋」「兩種黏著規則沒有分開量」；VERIFICATION.md:59 寫 cause not quantified。 | 不成立（超出證據） | M | 建議的理由改成「描述性結果指向時間點；成因未量化，黏著規則的差沒有分開」。 |
| 4 | 「(rb_fres_max) 34 N；其他窗口 0.4 到 4.8 N」（VERIFICATION.md:101-102；DECISIONS:3270） | `../biocage-evo/results/method/fric/pilot_mu03rN__*.e04.json`：p093 前屈 34.09；另外五個比對過的窗口 0.35-4.78，與紀錄相符。同一集合裡沒比對過的窗口：p117 前屈 39.69、p086 前屈 29.49、p079 後伸 20.06、p125 前屈 11.16。紀錄沒有引用這個檔。 | 成立（對五個比對過的窗口）；「其他窗口」用字不明 | L | 改成「另外五個比對過的窗口」並引檔名。之後選保留窗口時要知道 p117 前屈有同樣情況。 |
| 5 | V4、V5b、V3 的對照「表示讀數看得出錯誤」（VERIFICATION.md:28-31；STAGE1A 稽核 :10-11；V3 稽核 :10） | `v04_objectivity.py:31`：對照 = 不旋轉參考力，Q ≠ I 就一定約 0.4-0.6；它只有在力完全不跟著轉時才會掉到 0，而那種情形主讀數本身就會抓到，所以它不能獨立於主讀數失敗。`v05b_stick_slip_normal.py:29`：對照是腳本裡兩個公式的差（k·g 對 k·smooth_pos(g)），不經過被測的 `sliding_fn`，只取決於 `smooth_pos` 與寬度，所以不會因為 `sliding_fn` 寫錯而失敗；舊寫法並沒有「保留」在程式裡。`v03_materials.py:96-98`：只動第一個勁度（E1／E／G），是門檻的 20-200 倍；Jm、k、F0、正交各向異性其餘常數沒有對照。計畫 2.4 規定注入量 = 門檻的 2 倍。 | 不成立（V4、V5b 的對照不提供獨立的鑑別力）；V3 部分成立 | M | 主讀數本身會失敗（V4、V3 可以；V5b 在現行寫法下結構上恆為 0：`gpufe/contact.py:221` 的法向力在黏滑分支之前就算好，是回歸檢查）。對照要改成注入 2 倍門檻的錯誤，或在紀錄裡刪掉「對照證明有鑑別力」的說法；偏離計畫 2.4 要記入 DECISIONS。 |
| 6 | 「PASSED／FAILED = run once at a committed code state」（VERIFICATION.md:15）；V21A「求解器檔案與 64e776b 相同」 | V21A 結果檔 prov.git = da44cb2、4be89f9、4be89f9，dirty 為真；沒有 `logs/v21a_git*.txt`。V21A 稽核 :43 自述第三份執行中（15:41:36）工作目錄的 `gpufe/newton.py` 被改。`git diff 64e776b 4be89f9 -- gpufe` 只有 verify/v20_window.py、v22_speed.py。V22 也沒有 git status 紀錄檔。 | 無法驗證（V21A、V22）；成立（V21C、V21D、STAGE1A、V3：有紀錄檔，gpufe 目錄無差異） | M | 註冊執行期間不改求解器檔案；每次註冊執行都留跑前跑後的 git status。V21A 是不通過，風險方向保守。 |
| 7 | 「Gates … Result at commit 64e776b and again at b6cc2c6」（VERIFICATION.md:148）；V21C 閘門 1「commit b6cc2c6 的關卡報告與 v22_speed_regress2」；V22 列「regression at the present code: v22_speed_regress_p062_tied.json」 | 五份 gate 報告 mtime 16:15:15-16:17:18，沒有 prov 欄位；b6cc2c6 提交於 16:19:16。`v22_speed_regress2_p062_tied.json` prov.git = 6b206b6 dirty（16:17:27）。`v22_speed_regress_p062_tied.json` prov.git = b33ccc6 dirty（15:07:40），早於 64e776b。 | 無法驗證（跑的是提交前的工作目錄） | L | gate 報告加 prov（git、dirty、時間）。V22 列改引 regress2，並寫明是提交前的工作目錄。b6cc2c6 之後 gpufe 的求解器檔案沒有再改（`git diff b6cc2c6 HEAD -- gpufe` 只有 verify/ 下五個檔）。 |
| 8 | 追蹤規則：今天 commit 碰過的追蹤檔不得含工具名稱等字樣 | `../biocage-evo/docs/DECISIONS.md`（今天的 commit 6b206b6 改過）第 9、39、63、121、208、244、275 行含掃描規則的第一個關鍵字（工具名稱，其中 :39 是模型名）。這 7 行都是今天之前就有的；今天各 commit 新增的行 0 處命中；30 則 commit 訊息 0 處命中；作者與提交者只有負責人一人；暫存路徑 0 處。 | 不成立（既有內容，非今天新增） | M | 請負責人決定這 7 行要不要改寫（它們描述的是研究設計裡的四個角色）。推送前掃描會命中這個檔。 |
| 9 | 指定的檢查指令 `git log --since=2026-12-13 --format=%B \| grep -ci <共同作者標記>` 應為 0 | 這個寫法只給日期時，git 以「當天現在的時刻」為起點，配對到 0 個 commit，所以恆為 0。改用 `--since='2026-12-13 00:00'`：30 個 commit，命中 0。 | 成立（結果 0），但原指令沒有檢定力 | L | 檢查指令改寫成帶時刻的形式。 |
| 10 | V21D「多踩 6、3、0 個中間點」 | `v20_window_v21d_p093_flex.json` rows：動態步驟內不在 FEBio 時間點上的列有 8 個（3.0125、3.025、3.97302、3.97415、3.97443、3.97472、3.97598、3.97725）。`v21_holdout_readout.py:24` 用 `t > min(time_points)`。VERIFICATION.md:96 的順序（6、3、0）與上方表格的列順序（p105、p093、p110）不同。 | 不成立（p093 應為 8） | L | 讀出程式改用步驟起點；紀錄改 8、3、0 並標明設計。missed_febio_points 0 成立。 |
| 11 | 「t 3.5 時 FEBio 的滑動量約為 gpufe 的兩倍（0.093 對 0.047、0.032 對 0.017）」 | `v21a_window_start.json`：這是 x 分量。註冊的讀數是向量：0.0979 對 0.0532（1.84 倍）、0.0387 對 0.0246（1.58 倍）。 | 部分成立 | L | 寫明是 x 分量，或改用向量大小。 |
| 12 | V3「有應力的地方 1e-12」；「V3 在這個狀態（p093）上 4e-12」 | 兩份結果檔 per_step：應力高於地板的樣本最差 3.35e-10（p105 皮質骨）、3.80e-11（p105 鬆質骨）；p093 高於地板最差 8.16e-12，註冊讀數的最差是 1.02e-08。 | 部分成立（都遠低於 1e-6） | L | 改成「cage 材料 2e-12 到 4e-12；骨材料高於地板的樣本最差 3e-10」。 |
| 13 | 迭代數「現在 4-12 次」（VERIFICATION.md:125）、「4-10 次（v20_window_dev_width_*.json）」（DECISIONS:3249；newton.py:745） | 寬度檔是 1e-3、1e-4、1e-5，沒有 0.005 的那一次（0.005 的證據在 `v20_window_dev_p014_ext.json`：17-48 次）。1e-4／1e-5：4-26 次。註冊執行的動態增量：V21A 最少 4、中位 10-14、最多 30-32；調參檔 4／9／33。 | 部分成立 | L | 改成「中位約 10，最多約 30」，並引正確的檔。 |
| 14 | 時間戳記 | V21A 稽核寫 15:40，但它引用的第三份結果寫於 15:47:38、`v21a_window_start.json` 寫於 15:48:27。VERIFICATION.md 標「18:15」，檔案 mtime 與 commit 是 18:03。DECISIONS:3267 標「17:5x-18:2x」，檔案 mtime 18:03:52。 | 不成立 | L | 改成實際時刻（系統時鐘）。 |
| 15 | V21C 註冊 :17「兩次計算的報告都必須記到 b6cc2c6」 | `v21c_matched_points.json` arms.A.git = e30eb06、arms.B.git = a981a29（註冊與補充在兩臂之間提交，HEAD 動了）。gpufe 目錄無差異。 | 不成立（字面）；實質成立 | L | 之後的註冊寫「gpufe 目錄與某 commit 無差異」，不寫「報告記到某 commit」。V21C 已作廢，不影響判定。 |
| 16 | 「at the limit／在門檻上」這個分類（p038 後伸超出 0.0016、p110 超出 0.003）；V21D 稽核 :30「兩次不過的都是屈曲窗口」 | V21A、V21D 註冊的規則只有「≤ L 符合」，沒有門檻帶（只有 V22 註冊有 4-6 的帶）。照規則 p038 後伸也是不符合。VERIFICATION.md:108-113 的計數表把調參檔 p014 與保留窗口放在同一格，而且只看 R1：V21A 三份的 C3 x 都超過 5 %（14.5／9.9／14.0 %），p026 最多是「灰區」。 | 部分成立（數字對，分類是事後加的） | L | 計數表註明「只看 R1、含調參檔」；待決第 49 題第一輪補上 R2 三份都超過 5 %。 |
| 17 | V21A／V21D 註冊「可比性」寫 gpufe「另有 0.05 N 的絕對殘差地板」 | `gpufe/newton.py:595`：`(ok and a >= ls_conv_min) or … or g.norm() <= res_abs`。地板是「或」的條件，單獨成立就宣告收斂。計畫 V6 寫明不可單獨宣告收斂（V6 仍是 OPEN，紀錄照實）。 | 部分成立（用字會被讀成更嚴） | L | 改成「殘差 ≤ 0.05 N 時可單獨宣告收斂」。有多少增量是靠地板收斂的，沒有紀錄。 |
| 18 | STAGE1A 註冊 :13「兩份輸入檔，開發時都沒有用過」；V5b「registered before the run」 | `v04_objectivity_stage1a_fsu.json` 與開發檔 `v04_objectivity_dev_fsu_intact.json` 各列差在第 6 位之後（同一個模型，稽核 :31 已自述）。`v05b_stick_slip_normal_stage1a.json` 的 rows 與開發檔 dev2 逐列相同。 | 部分成立（稽核紀錄已自述，VERIFICATION.md 沒寫） | L | VERIFICATION.md 的 V4 列註明完整節段檔不是新模型；V5b 列註明是確定性的公式檢查，註冊沒有盲測的意義。 |
| 19 | 待決第 48 題「目前量到的影響很小」 | `v20_window_dev_p014_rest.json` 對 `dev_p014_full1`：滑動量差 0.0026（t 3.5）、0.00027（t 4.0）成立。同兩檔 C3 的 x 峰值 0.222 對 0.248（差 10 %），沒有寫。 | 部分成立 | L | 補一句 C3 的彈跳本身差 10 %。 |
| 20 | R04 的解除條件 | 三處寫法不同：計畫第 8 節（V1-V23 全過或 PI 書面接受、獨立稽核、改寫 VERIFICATION.md）；`platform_capabilities.json` R04 原文（gate 2-4 通過前）；標籤 suspended.text（NUM-12、NUM-13、OBS-01、DIV-01、DIV-02）。 | 無法驗證哪一個算數 | L | 請 PI 定一個（建議取聯集）。 |

| 21 | 計畫的「現況」欄 | `../biocage-evo/docs/GPUFE_VERIFICATION_PLAN.md:2` 仍寫「階段 0 已觸發停損，階段 1 起等 PI 決定」；:31 V22「未過，停損」；:36 V1「未過」；:46 V5b「已知缺陷」。第 10 節增補寫「其餘條文不動」，所以是刻意不改，但只讀計畫的人會看到與 VERIFICATION.md 相反的現況。 | 不成立（過期的現況欄） | L | 在計畫第 4 節表頭加一句「現況欄是 2026-11-05 的，現行狀態見 VERIFICATION.md」。 |

數量：H 0、M 6（#1、#2、#3、#5、#6、#8）、L 15。

## 3. 六份註冊逐項（a 註冊早於結果／b 數字相同／c 判定照規則／d 程式版本）

| 註冊 | a | b | c | d |
|---|---|---|---|---|
| V22 | fe2ea88 11:45:41 < 12:44:18 成立 | 成立 | 通過，照規則 | 85a3847，dirty；沒有 status 紀錄檔 → 無法驗證 dirty 的原因 |
| V21A | 85ded08 15:13:35 < 15:16:13 成立 | 成立 | 不通過，照規則 | 無法驗證（發現 6） |
| V21C | e30eb06 16:19:59 < 16:20:54 成立 | 成立 | 作廢（閘門 4），照規則 | gpufe 目錄 b6cc2c6→a981a29 無差異，成立；字面條件不成立（發現 15） |
| V21D | 777d853 16:41:33 < 16:42:36 成立 | 成立（extra_points 例外，發現 10） | 不通過，照規則 | a27e693→777d853 無差異；跑前跑後紀錄檔在，成立 |
| STAGE1A | c7620ff 17:53:14 < 17:53:47 成立 | 成立 | 通過，照規則 | 9cfb721→c7620ff 無差異，成立 |
| V3 | 2e188b6 17:59:32 < 18:00:01 成立 | 成立 | 通過，照規則 | b05337d→2e188b6 無差異，成立 |

## 4. 保留輸入紀律

沒有找到任何「保留／從沒算過」的輸入檔在註冊執行之前被 gpufe 算過。依據：`v2/` 下今天全部結果檔的 prov.time 與輸入路徑；`v2/logs/` 全部紀錄檔；`v2/runs/` 各目錄的建立時間（v21a_p038_ext 15:16:13、v21d_p093_flex 16:42:36、v03_v3_p105_ext 18:00:01、v03_v3_p093_flex 18:00:24）。之前只有讀檔稽核讀過這些檔（不求解）。V22 的三份開發紀錄檔沒有寫輸入檔名；前三個增量的迭代數（6、7、6）與 p062 相同，與 p063（10、5、8）不同。限制：結果檔會被覆寫，被刪掉的執行查不到。V21D 的選法（未用過、FEBio 正常結束、編號最小的三個設計）成立。

## 5. postflight 的輸出（照原樣）

- `postflight --check`：六份結論稽核都是「結果：通過」，退出碼 0。提醒項：V21D 的 A10「10.5 在引用檔裡找不到」；STAGE1A 的 A10「37800 找不到」；六份都有 A5「退化檢查沒寫完整」（都已宣告非統計結論）。
- `postflight --pairing`（在 biocage-evo）：退出碼 1。「不通過 2、無法驗證 0、提醒 0、過 13」。六份 GPUFE 註冊都配對到通過的稽核。不通過的兩項是 MURAMP 與 TIEDCOV 缺結論稽核（不是 gpufe 的工作）。DECISIONS:3272 的說法與此相同。

## 6. 「實作時自選」簽核清單（請 PI 簽）

1. 把 PI 的話解讀成「恢復 gpufe 的開發，R04 與標籤不動」（D-20261213-28；待決第 46 題）。
2. 接觸圓角寬度：靜態步驟 0.005 mm、動態步驟 1e-5 mm，在調參設計 p014 上定的（D-20261213-29）。
3. 通過項的計數方式、對照的設計（不照計畫 2.4 的 2 倍門檻）、V3 的取樣來源改用 gpufe 自己的已解狀態（D-20261213-31）。
4. gpufe 預設照做 FEBio「靜態步驟也更新剛體速度」的行為（`rigid_static_kin=True`；待決第 48 題）。

## 7. 「PI待決」清單

待決第 46、47、48、49 題都還沒有 PI 的回覆。R04 的解除條件三處寫法不同（發現 20）。追蹤檔裡既有的 7 行工具名稱（發現 8）。

## 8. 沒有做到的

- 計畫第 1 項只核對了表格、第 8 節與第 10 節增補對紀錄的一致性；第 9 節文獻沒有核對。
- V1 讀檔稽核的內容（0 缺陷、121 項使用、50 項忽略）只看了 PASS 欄位，沒有逐項重算。
- V5 的開發結果（Taylor 階數、5e-15）沒有核對。
- gate 1b-1e 的報告只核對了紀錄引用的最差值，沒有重跑。
- 「母流程存檔與 pilot_mu03 的存檔 sha256 相同」沒有重算；只確認了兩個母流程紀錄檔沒有靜摩擦記憶那一行。
- DECISIONS:3270「判定程式在相對驅動模式下不剔除狀態」沒有讀 e03 的程式確認。
- `gpufe/feb.py`、`solver.py`、`contact.py` 的實作正確性不在本次範圍（那是 V1-V23 自己要證明的事）。
- 沒有對的數字：待決第 49 題「滑出門檻 0.5 毫米」（6-24 % 的分母）；DECISIONS:3250「26-32 iterations per increment」；DECISIONS:3244「C3 potting mass 0.0035 t」；gate 1e 第三個負對照的數值（只看了兩列）；V22 稽核「121 項使用、50 項忽略」；V21D 註冊的母流程／窗口時間點拆分（78／44／39 與 111／25／376，只對了總數 189／69／415）。
- 本檔沒有登記到 `human_study/FILE_INDEX.md`（本角色不能寫那個檔；R12 只查索引裡列的路徑是否存在，所以不會因此報錯）。
- 兩個閘門檔 `collect_split.py`（07:49）與 `verdict_chain.sh`（07:57）的改動沒有稽核，所以 `meta.last_llm_audit` 沒有往後移。

## 9. 結束時的層 A 狀態

見回報。R10-llm-audit-due 仍是 WARN（原因如第 8 節最後一點）；四條 gpufe 條目已登記，但稽核時間戳沒有移，所以 R10 仍會列出它們。
