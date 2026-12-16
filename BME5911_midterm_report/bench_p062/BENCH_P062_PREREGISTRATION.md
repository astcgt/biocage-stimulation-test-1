# BENCH_P062 的預先註冊

寫成時間：2026-12-17 01:29 (+0800)。**本檔在跑任何會產生結論的運算之前寫完並 commit。**

## 問題與為什麼要問
期中報告要一張「gpufe 9 倍快」的圖，要和原版比較，也要畫出各階段的加速。現有紀錄有三個缺口：
(1) 沒有原版 CPU 求解器（Pardiso）跑同一份 p062 的紀錄，所以無法畫「原版 CPU → FEBio + cuDSS → gpufe」三層；
(2) V22 的 gpufe 階段計時沒有 GPU 同步，分解和求解的時間會互相滲透；
(3) V22 的 FEBio 紀錄（10-26）與 gpufe（12-13）不同天、不同卡、不同 FEBio 執行檔。
問題：同一天、同一份 p062 黏死輸入、依序執行時，Pardiso（4 核）、FEBio + cuDSS（4 核 + 1 GPU）、gpufe（1 GPU）的整體牆鐘時間與各階段時間各是多少？

## 資料與構築（事先寫死）
- 輸入：human_study/al_v2/physio_fix/p062/case.feb，sha256 開頭 e6dfada165076bd0（與 V22 的 FEBio 紀錄 p062_gpu2 同一份）。h24 預檢 2026-12-17 01:2x 對 p062 通過（OK）。
- F1：FEBio（third_party/FEBio/cbuild，2026-11-03 建置）+ -cnf febio_cudss.xml，4 核釘選，參數與 h18 相同（-dump=1 -dump_stride=5）。
- G1：gpufe（biocage-evo 現在的 HEAD，預設選項），不同步計時，算整體時間。
- G2：gpufe 同上，opts profile=True（每個計時點 torch / cupy 同步），算各階段時間。
- F2：同 F1 但不加 -cnf，FEBio 用預設的 Pardiso，4 核。
- 執行：bench_p062/run_all.sh，單一 gpusched GPU 工作，依序 F1 → G1 → G2 → F2，每步前 wait_quota.sh 4。帳號上同時有其他 FEBio 工作（約 28 執行緒），照實記錄。
- 每個條件只跑一次。

## 讀數（事先寫死）
- FEBio：resources.json 的 wall_s；case.log 的 TIMING 段（linear solver、evaluating / reforming stiffness、evaluating residual、model update、IO、serialization）；方程式迭代數與剛度重組數。
- gpufe：total_wall_s（含讀檔建模）；G2 的 solver_timers（residual、tangent entries / reduce、cuDSS plan / factorize / solve）；iterations、factorizations。
- 一致性：C3 剛體六分量（x y z 位移、旋轉向量）。F2 對 F1 用兩份 C3pot.txt；G1 對 V22 的 FEBio 紀錄 p062_gpu2/C3pot.txt（與 V22 同法：最大差 ÷ 該分量全程最大絕對值）。
- 加速比 = 慢者 wall ÷ 快者 wall，只在兩者都正常結束時才報。

## 尺規驗證（七關）

**V1 量綱**：三者量的都是「同一份輸入從讀檔到算完的牆鐘秒數」；階段時間按名稱對應（線性求解 ↔ cuDSS plan+factorize+solve；剛度 ↔ tangent entries+reduce；殘差＋模型更新 ↔ residual）。輸出（plot、restart）只有 FEBio 有，gpufe 沒寫結果檔，圖上分開標出，並另報扣掉輸出後的比值。
**V2 虛無非退化**：不是統計檢定；每格一次量測，沒有分布。不適用。
**V3 虛無形狀**：不適用（無分布）。
**V4 可達性**：沒有通過門檻，只報數字；閘門（正常結束、一致性 ≤ 門檻）在 V22 和 GPU-FEBio-Converger 的紀錄中都曾達到（黏死接觸 GPU 與 CPU 差 ≤ 0.33 %，gpufe 差 2.7 %）。
**V5 可比性**：同一份輸入、同一天、同一台機器、依序執行、FEBio 兩次同核數（4）。不同處：Pardiso 只用 CPU；gpufe 用 2 執行緒；帳號上的其他工作負載會變動。照實寫在圖註。
**V6 複合分數**：不適用。
**V7 尺度對比**：已知重跑變動：p062 gpufe 開發期 88.2 / 92.8 / 91.0 s（約 5 %）；V22 稽核估計 ±10–20 %。差距小於 20 % 的兩個時間不說「較快」。

## 閘門與判準（對照不過就作廢，提前結束、不看主結果）
- 輸入雜湊不符 → 全部作廢。
- F1 的 log 必須寫 cudss，F2 的 log 必須寫 pardiso（或無 cudss），否則該格作廢。
- F1、F2 未正常結束 → 該格不報時間比，只報「未完成」。
- F2 對 F1 的 C3 六分量最大差 > 1 % → 兩者不算同一個解，不畫在同一張比較圖。
- G1 未算到 t 9.5 或 C3 差 > 5 %（V22 閘門）→ gpufe 這格不報比值。
- G2 的整體時間與 G1 差 > 30 % → 同步計時本身改變了執行，階段時間只報比例，不報秒數。

## 背景一致性（這個預測要對得上誰）
- ../biocage-evo/results/gpufe_verify/v2/GPUFE_V22_CONCLUSION_AUDIT.md：相容。V22 的 9.3× 不改；本次是同一天的重測，若比值差很多，兩者都報，並說明條件不同。
- ../GPU-FEBio-Converger/validation/results/speed_logged_runs.json：相容。那是另一個模型（218k 方程式、摩擦），16 核 Pardiso 對 cuDSS 整體 2.2×；本次 4 核、黏死，比值可以不同，不相乘、不合併。
- human_study/al_v2/physio_fix/p062_gpu2/resources.json（844.6 s）：相容。F1 預期在 ±20 % 內；超出就報「執行檔或負載不同」，不改 V22。

## 事先預測（對錯都記）
- F1：700–1000 s，最可能約 850 s。
- G1：85–110 s；F1 ÷ G1 在 7–11 倍，最可能約 9 倍。
- G2：比 G1 慢 0–20 %；線性求解約佔 gpufe 時間 30–45 %，殘差 30–45 %。
- F2：1300–2600 s，最可能約 1700 s；F2 ÷ F1 在 1.5–3 倍；F2 ÷ G1 在 15–25 倍（機率 60 %）。
- F2 對 F1 的 C3 差 < 0.5 %（機率 85 %）。

## 不可以用來說的話
- 不能說 gpufe 已驗證或可用於排名／判定（R04 不變；本次只量時間與 C3 運動）。
- 不能把本次比值套到摩擦生產檔。
- 不能說「比原版 FEBio 快 N 倍」而不寫明：4 核 Pardiso、黏死接觸、單次量測。
- 不能把本次比值和 GPU-FEBio-Converger 的 2.2× / 3.8× 相乘。

## 輸出
- bench_p062/runs/F1_cudss/、F2_pardiso/（case.log、C3pot.txt、resources.json、launch.json；xplt 與 dmp 不保留）
- bench_p062/runs/G1_gpufe.json、G2_profile.json
- bench_p062/BENCH_P062_CONCLUSION_AUDIT.md（postflight --check 要過）
- 報告圖：BME5911_midterm_report/figures_v2/fig_gpufe_speed.png
