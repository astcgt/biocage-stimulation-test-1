# BENCH_P062 結論稽核

**稽核時間**：2026-12-17 02:00 (+0800)
**對應預先註冊**：./BENCH_P062_PREREGISTRATION.md
**判定**：通過

## 結論句

同一天、同一份黏死接觸的 p062 輸入（sha256 e6dfada165076bd0）、依序各跑一次：FEBio + Pardiso（4 核）1505.6 s，FEBio + cuDSS（4 核 + 一張 A100）918.3 s，gpufe（一張 A100）106.2 s；gpufe 比 FEBio + cuDSS 快 8.6 倍、比 FEBio + Pardiso 快 14.2 倍，扣掉 FEBio 寫繪圖與重啟檔的時間（約 95 s）後是 7.8 倍與 13.3 倍。
分階段（gpufe 用 GPU 同步計時的 G2）：線性求解 962 / 369 / 36 s（gpufe 對 Pardiso 26.6 倍、對 cuDSS 10.2 倍），剛度 181 / 180 / 13 s，殘差加模型更新 259 / 267 / 36 s；gpufe 的模型建立加其他是 20 s，比 FEBio 的 7 s 慢。
gpufe 的 C3 剛體運動與 FEBio 最大差 2.7 %（閘門 5 %）；FEBio 兩種求解器之間差 6.6e-12。

## 一、方法

- 器材量的物理量：同一份輸入從啟動到算完的牆鐘秒數（FEBio 取 resources.json 的 wall_s 與 case.log 的 TIMING 段；gpufe 取 total_wall_s 與 G2 的 solver_timers）。
- 真值／比較對象的物理量：另一個求解器對同一份輸入的牆鐘秒數；一致性的比較對象是 FEBio 的 C3 剛體六分量（V22 同一算法：最大差 ÷ 該分量全程最大絕對值）。
- 同一種物理量嗎：是。整體時間兩邊都是同一份輸入的牆鐘秒數。階段時間是按角色對應（線性求解 ↔ cuDSS plan+factorize+solve；剛度 ↔ tangent entries+reduce；殘差＋模型更新 ↔ residual），不是同一段程式碼；這一點寫進圖註與「不能宣稱」。
- 若否，合法的統計量是：不適用（整體時間是同一種量）。

## 二、資料

**非統計結論**：每個條件只跑一次，報的是單次量測的時間與比值，沒有分布、沒有分母可退化，也不做檢定；重跑變動用 V22 的開發期重跑（約 5 %）與 V22 稽核的 ±10–20 % 當尺度參考（見五、尺度）。
- 稽核紀錄的時間：範本在 02:00 由 postflight 建立，那時 F2（Pardiso）還在跑（02:24 結束）；本文所有內容都是在四個條件都結束、bench_summary.py 算完之後才填寫。
- 樣本數：n = 1（每個條件一次，共四次：F1、G1、G2、F2）。
- 覆蓋度：四個預先註冊的條件全部跑完並正常結束（runs/ALL.done；F1、F2 的 normal = True；G1、G2 stop = finished、t_end = 9.5）。

## 三、背景

- 這個結論必須與下列先前結果／文獻相容：
  - ../../../biocage-evo/results/gpufe_verify/v2/GPUFE_V22_CONCLUSION_AUDIT.md：相容。V22 是 9.3 倍（91.0 對 844.6 s，不同天），本次同一天是 8.6 倍；在 V22 稽核寫的 ±10–20 % 重跑變動內。V22 的數字不改，報告兩者都寫並說明條件不同。
  - ../../human_study/al_v2/physio_fix/p062_gpu2/resources.json：相容。本次 FEBio + cuDSS 918.3 s，比 V22 紀錄 844.6 s 慢 8.7 %，在預先註冊的 ±20 % 內；C3 六分量與 V22 的 FEBio 紀錄差 3.9e-12（同一個解）。
  - ../../../GPU-FEBio-Converger/validation/results/speed_logged_runs.json：相容。那是另一個模型（218k 方程式、摩擦接觸、16 核 Pardiso）的 2.2 倍；本次 4 核、黏死，FEBio + cuDSS 對 Pardiso 是 1.64 倍；兩者不相乘、不合併。
  - ./BENCH_P062_PREREGISTRATION.md 的事先預測：待定（部分未中）。F1 918 s 在 700–1000 s 內（中）；G1 106 s 在 85–110 s 內（中）；F1 ÷ G1 8.6 在 7–11 內（中）；F2 1506 s 在 1300–2600 s 內（中）；F2 ÷ F1 1.64 在 1.5–3 內（中）；F2 ÷ G1 14.2 不在 15–25 內（未中，偏低 0.8）；G2 比 G1 快 1.5 %，不在「慢 0–20 %」內（未中，差異在重跑變動內）；線性求解佔 gpufe 34.5 %、殘差 34.1 %，都在 30–45 % 內（中）；F2 對 F1 的 C3 差 6.6e-12 < 0.5 %（中）。未中的兩項照實記錄，不改預測。

## 四、邏輯

1. 輸入雜湊、求解器名稱、正常結束三道閘門都過 → 四次執行都有效（證據：BME5911_midterm_report/bench_p062/bench_summary.json）
2. FEBio + Pardiso 與 FEBio + cuDSS 的 C3 差 6.6e-12、迭代 1430 次與重組 372 次完全相同 → 兩者是同一個解、同一條路徑，時間可以直接比（證據：BME5911_midterm_report/bench_p062/runs/F2_pardiso/case.log）
3. gpufe 算到 t = 9.5，C3 最大差 2.7 % ≤ 5 % → 依 V22 閘門可以報 gpufe 的比值（證據：BME5911_midterm_report/bench_p062/runs/G1_gpufe.json）
4. G2（同步計時）與 G1 整體時間差 -1.5 %，在 30 % 內 → 同步沒有改變執行，G2 的階段秒數可以報（證據：BME5911_midterm_report/bench_p062/runs/G2_profile.json）
5. 1505.6 ÷ 106.2 = 14.2、918.3 ÷ 106.2 = 8.6；扣掉 FEBio 輸出 96.5 s 與 94.9 s 後是 13.3 與 7.8 → 結論句的比值（證據：BME5911_midterm_report/bench_p062/bench_summary.json）
6. 階段秒數取自 FEBio TIMING 段與 G2 solver_timers，依角色對應 → 圖 d 與結論句第二句（證據：BME5911_midterm_report/bench_p062/runs/F1_cudss/case.log）

## 五、尺度

- 本效應：gpufe 對 FEBio + cuDSS 的整體時間比 8.6 倍（918.3 ÷ 106.2 s）。
- 同批資料裡已知可偵測的效應：FEBio + cuDSS 對 FEBio + Pardiso 的整體時間比 1.64 倍（1505.6 ÷ 918.3 s），同一份輸入、同一天、同一批執行。
- 比值：8.6 ÷ 1.64 = 5.2
- **參照已驗證**：cuDSS 比 Pardiso 快是已知效應（../../../GPU-FEBio-Converger/validation/results/speed_logged_runs.json：另一個模型整體 2.2 倍、單次分解 3.8 倍）；本批在同一份輸入上重現為 1.64 倍，而且兩者的解完全相同（C3 差 6.6e-12、迭代 1430 次與重組 372 次相同），所以這套計時在該有訊號的那一組確實量到訊號，參照沒有退化。本效應大約五倍是預期中的：cuDSS 只換掉線性求解（Pardiso 中 962 s，佔 64 %，其餘 543 s 留在 CPU 上），gpufe 則換掉每個階段，所以 gpufe 的比值不受「其餘 CPU 時間」這個上限限制。
- 重跑變動：同一份 p062 的 gpufe 開發期重跑 88.2 / 92.8 / 91.0 s（約 5 %），V22 稽核估計 ±10–20 %；本次 FEBio + cuDSS 與 V22 紀錄差 8.7 %。8.6 倍即使兩邊各偏 20 % 仍在 5.8–12.9 倍，所以「gpufe 較快」不受重跑變動影響；但 8.6 與 V22 的 9.3 之差（約 8 %）在變動內，不解讀。

## 六、不能宣稱

- 不能說 gpufe 已驗證或可用於排名／判定：限制 R04 不變，23 個驗證項目只通過 7 個；本次只量時間與 C3 運動。
- 不能把本次比值套到摩擦接觸的正式模型；只限黏死接觸的 p062。
- 不能說「比原版 FEBio 快 14 倍」而不寫明：4 核 Pardiso、黏死接觸、單次量測、共用節點（GPU 3 與帳號上同時有其他 FEBio 工作，約 28 執行緒）。
- 不能把本次比值和 GPU-FEBio-Converger 的 2.2 倍 / 3.8 倍相乘。
- 階段對應是按角色，不是同一段程式碼：gpufe 的「其他」15 s 沒有歸到任何階段；gpufe 不寫結果檔，所以輸出階段沒有可比的 gpufe 數字。
- 不能說 8.6 倍與 V22 的 9.3 倍不同：差異在重跑變動內。
- gpufe 的 biocage-evo 工作樹在執行時有一個已修改的驗證腳本（gpufe/verify/v17g_hold_restart.py），不是求解器程式；commit 80c8983 的求解器程式未改動，但這次執行不是在完全乾淨的工作樹上。
