# 檔案索引（FILE_INDEX）— 每個重要檔案在哪、是什麼、誰改它
建立 2026-11-05 02:55。路徑以舊 repo 根目錄為準；`../biocage-evo/` 是 evo repo。
規則：新增或搬動任何「決策／設定／判定程式／結果檔」時同步改這份索引；h37 的 R12 會檢查這裡列出的路徑都存在。
縮寫：hNN = `scripts/` 下編號腳本；eNN = evo repo `methods/` 下的量測方法；PI = 你。

## 1. 決策與匯報（先讀這些）
| 檔案 | 內容 | 更新者 |
|---|---|---|
| `human_study/DECISIONS.md` | 所有決策與工作紀錄，依時間附加；PI 決策標「PI DECISION」 | 主線記錄、PI 決策 |
| `human_study/PI_PENDING_DECISIONS.md` | 等 PI 決定的事項：白話問題／選項／影響；決定後移到 DECISIONS | 主線 |
| `human_study/PI_REPORT_2026-11-10.md` | 2026-11-10 進度與議題清單（決策優先：議題二流程選擇、軟面鎖死窗口、0.5 mm 灰區、捷徑容差；結果、進行中、失誤紀錄、參考檔案） |
| `human_study/PI_REPORT_2026-11-11.md` | 給老闆的進度報告（2026-11-11 00:3x，流程 G 批次完成後）：待決 5 項、主要發現（窗口算不出 = 重啟瞬態的跨次執行數值變異，複本 p050/p068/p084/p127 證據）、批次數字、進行中試跑、QA 戳記、失誤紀錄 | 主線 |
| `human_study/PI_REPORT_2026-12-07_completeness.md` | 平台完整性盤點報告（給沒跟過專案的人）：結論、待決 8 題（第 20–27 項）、8 圈循環的新結果、今天套用且可撤回的事、四類剩餘的洞、修過的錯誤轉屬性測試的進度 | 2026-12-07 |
| `human_study/PI_REPORT_2026-12-08_followup.md` | PI 2026-12-08「都依照建議」之後的報告：8 圈運算（摩擦 0.3，25 個通過設計）已開跑、今天改的程式（判定零變動）、新待決第 29、30 題、沒有照字面做的地方 | 2026-12-08 |
| `human_study/PI_REPORT_2026-12-08_gap_closure.md` | PI 2026-12-08「完成至平台無漏洞（根據主要標籤）」之後的報告（2026-12-09 定稿）：五個主要標籤前後對照、已關／帶使用限制關／關不掉的格子、8 題待決；結論是「無漏洞」還沒達到（3 格未關） |
| `human_study/PI_REPORT_2026-11-18_direction.md` | 下一輪方向選項報告（代理模型主動學習／新手導師發想／原則萃取；剪力欄位；數值項；mod 調查；homerepo） | 2026-11-18 |
| `human_study/PI_REPORT_2026-11-18_failing_labels.md` | 不合格能力標籤處理報告（12 → 6 列；三個創新方向；待決 5 項） | 2026-11-18 |
| `human_study/DESIGN_REVIEW_elastic_fingers_2026-11-20.md` | 審視 PI 2026-11-20 提案「嵌入式彈性抗遷移指狀結構」（3 幾何 × 2 整合）：手算每根力與自鎖角、與現行規則的衝突、平台限制、分級測試模型清單、PI 待答 6 問 | 2026-11-20 |
| `human_study/PI_REPORT_2026-11-20_tangou.md` | 彈勾階段 1／1b 試跑報告（每根力量、預壓力是內力、斜坡 tan(α＋φ)、C4 側籠面張開量、終板邊緣斜率；待決 4 項） | 2026-11-20 |
| `human_study/FRICTION_DEMAND_2026-11-20.md` | 籠體－終板介面需要的抓力量級（滑動 0.05–0.45 MPa、翻轉拉力 6–15 MPa）與生物膠文獻對照（PI 2026-11-20 實驗需求） | 2026-11-20 |
| `scripts/9_print/h64_print_models.py`, `scripts/9_print/h65_print_contour_check.py`, `print_models/` | 2026-12-12 實體列印檔（格式同 `Ring_With_Pores_Final.stl`：二進位 STL、毫米、單一封閉實體、外框最小角在原點；籠面是曲面要支撐，C3 檔是骨頭朝下、切片時翻成方塊朝下）：`Cage_Simple_C3C4_Contour_Final.stl`（橢圓環、壁 1.2 mm、d 0）、`Cage_Classic_C3C4_Contour_Final.stl`（Family A 輪廓環＝p105／p062 幾何、d 0.5 mm；STL 不含軟硬材料分布）、`Cage_Classic_With_Pores_C3C4_Contour_Final.stl`（同經典 cage，側壁 8 個直徑 1.6 mm 的孔，比照參考環；未做模擬）、`C3_With_Top_Block_Final.stl`、`C4_With_Bottom_Block_Final.stl`（方塊面在 h08 固定平面、與盤面法向垂直；C4 方塊在 C3 棘突下方開讓位槽，C3 繞 ICR 各軸 ±10° 時骨頭離方塊 ≥ 1 mm）；`parts.json` 存每件的位移（檔案座標＋offset＝盤面座標）；h65 讀回匯出的 STL 驗證籠面貼合（`validation/contour_check.*`、`gap_maps.png`、`gap_hist.png`、`assembly_sections.png`）與互動 3D `C3C4_Cage_Contour_3D.html`（範本 `scripts/9_print/h65_viewer.html`，three.js r128 內嵌自 `third_party/three-r128/`，離線可開；可拖動零件後自動歸位、點 cage 量當下間隙、標最大縫／最深陷入、剖面）；`validation/viewer_cdn.html` 是同內容但從網路載入程式庫的版本 | 2026-12-12 |
| `BME5911_midterm_report/`（`content.js`、`resolve_refs.js`、`build_docx.js`、`make_figures.py`、`export_md.js`、`figures/`） | BME 5911 期中報告模擬部分，中英兩份 Word 檔（`BME5911_Midterm_Simulation_Report_EN.docx`、`_ZH.docx`）內容相同、圖全英文；`content.js` 一份內容同時驅動兩種語言，圖表編號用 `<<F:key>>`／`<<T:key>>` 由 `resolve_refs.js` 自動編號；`make_figures.py` 畫圖（fig05／fig06 會重讀現行資料，單獨重畫其他圖時不要跑整個 main）；`export_md.js` 轉出 Markdown 版，已放到 Hugging Face ast-atp/biocage_evo 的 `docs/SIMULATION_REPORT_2026-12*.md`；建檔需 node 的 docx 套件（`node build_docx.js .`），題目在 `BME_5911_Midterm_Report_Simulation_Prompt_Updated.md`（未追蹤） | 2026-12-15 |
| `scripts/3_cage_case/h56_tangou_unit.py` | 階段 1 單根彈勾對剛性終板板的子模型（4 幾何 × 外掛／口袋；壓入、外滑、內滑、過壓三組 deck；讀夾持力、法向力、根部應變）；結果在 `human_study/al_v2/pilot_tangou/`（batch1.json 972 案例、summary.json、batch1.log） | 2026-11-20 |
| `scripts/4_postprocess/h57_face_liftoff.py` | 籠面卸載讀值：物理窗口尖峰時上下籠面前／中／後三分之一無法向應力的面積比例（結果 face_liftoff.json 在各窗口目錄） | 2026-11-20 |
| `human_study/al_v2/pilot_tangou/STAGE1_RESULTS.md` | 彈勾階段 1／1b 結果摘要（batch1_table.csv、stage1b/）與解讀 | 2026-11-20 |
| `../biocage_home/` (專案指示檔, README.zh-TW.md, links/, skills/, agents/, agent_prompts) | 總部目錄（homerepo 輕量版，PI 2026-11-18）：專案地圖、長期規則、連到兩倉庫與決定／索引／QA 的符號連結；不含程式與資料 | 2026-11-18 |
| `../biocage-evo/docs/ROUND2_ARCHITECTURE.md` | 下一輪演化構造細節 rev 2（代理模型主動學習 A＋分組驗證 90 %、新手／學長／導師＋設計文法＋幾何編譯器 B、原則萃取與新參數 C、多代理分工 D、創意對照評估 E；QA R21–R25 提案） | 2026-11-18 |
| `../biocage-evo/ops/descriptors.py` | 由模型檔（h12 網格 npz）計算 12 個幾何描述量（任何材料分布圖都算得出；估算器與原則萃取共用） | 2026-11-18 |
| `../biocage-evo/ops/geom_compile.py`, `../biocage-evo/ops/geom_compile_test.py`, `../biocage-evo/docs/DESIGN_GRAMMAR.md`, `../biocage-evo/results/grammar/acceptance_2026-11-18.json` | 設計文法與幾何編譯器 v0：在既有格子上重新標記實心與材料（不改 h12／h14）；驗收：78 個 A 型模型檔逐元素重現 | 2026-11-18 |
| `../biocage-evo/ops/propose_round.py`, `../biocage-evo/results/round2/dryrun_2026-11-18/proposals.json` | 估算器組挑設計程式與試跑名單（未啟動）；權重 固定餘裕 80：空間 20 | 2026-11-18 |
| `../biocage-evo/ops/principles.py`, `../biocage-evo/docs/DESIGN_PRINCIPLES.md`, `../biocage-evo/results/principles/features_2026-11-18.json` | 原則萃取：27 個特徵與各目標的家族內相關、新特徵留用檢驗（事前宣告） | 2026-11-18 |
| `../biocage-evo/results/round2/prereg.json`, `../biocage-evo/ops/grammar_random.py` | 第二輪事前鎖定的評估指標（各組、基準、新穎距離門檻、檢定、可偵測差距）與亂數對照組抽樣器 | 2026-11-18 |
| `../biocage-evo/roles/prompts/naive.md`, `tagger.md`, `senior.md`, `mentor.md` | 創意組四個角色的任務說明（尚未執行） | 2026-11-18 |
| `../biocage-evo/ops/surrogate_fit.py` | 估算器驗證門：高斯過程、名目涵蓋率 90 %、依設計分組留出與整個家族留出、交叉保形校正；只讀判定檔 | 2026-11-18 |
| `../biocage-evo/results/surrogate/validation_2026-11-18.json`、`loo_predictions_2026-11-18.csv`、`posthoc_2026-11-18_mu_req_pass_type.json`（事後檢驗：篩選算法類型當輸入）（`*_run1_superseded.*` = 目標標錯的第一次執行；`*_run2_preaudit.*` = 稽核前的第二次執行；皆已取代） | 估算器分組驗證報告（實際涵蓋率、區間寬度、平均絕對誤差／均方根誤差、各家族、新家族）與逐筆預測 | 2026-11-18 |
| `human_study/FILE_INDEX.md` | 本檔 | 主線 |
| `human_study/PROGRESS_REPORT_2026-10-31.md` | 上一份進度報告（人體模型轉向後） | 主線 |
| `human_study/README.md` | human_study 總說明 | 主線 |
| `human_study/CAPABILITY_SCORECARD.md` | 能力標籤計分表（h33 由 platform_capabilities.json 產生，不手改） | h33 |
| `human_study/platform_capabilities.json` | 能力標籤的真實來源：checks（PHY/NUM/OBS/DIV…）、restrictions（R01–R11）、components、status | 主線（h33 讀） |
| `human_study/PLATFORM_CAPABILITIES.md` | 標籤制度說明 | 主線 |
| `human_study/CAPABILITY_GAPS_2026-11-02.md`, `human_study/AUDIT_TODO_2026-11-01.md` | 歷史稽核清單 | 歷史 |
| `human_study/BONE_INVERSION_ANALYSIS_2026-11-03.md` | 骨元素翻轉分析 | 主線 |
| `human_study/WINDOW_SCAN_2026-11-03.md`, `human_study/window_scan.json` | h34 視窗掃描結果 | h34 |

## 2. 設定（決定模擬怎麼建）
| 檔案 | 內容 |
|---|---|
| `human_study/current_settings.json` | 每個 case 類別（如 `human_study/al_v2/physio_fric3/`）鎖定的參數：接觸型式、mu、nonsym、physio_split、physio_dynamic（密度）、physio_rot_rad；pilot 類別也在此。h24 會比對 |
| `human_study/frame_c3c4.json`, `human_study/icr_c3c4.json` | C3-C4 座標系與瞬時轉軸 |
| `human_study/fsu/` | C3-C4 功能單元網格（`C34_fsu_refined.feb/.json`） |
| `human_study/scheduler_tuning.json`, `human_study/resources_ledger.json` | 排程器資源設定與帳 |

## 3. 建模與執行流程（scripts/）
| 腳本 | 做什麼 |
|---|---|
| `scripts/3_cage_case/h12_cage_mesh.py` | cage 網格（含材料分區 npz） |
| `scripts/3_cage_case/h14_build_case.py` | 由參數建 FEBio case（.feb）；所有物理假設在此 |
| `scripts/3_cage_case/h30_split_windows.py` | 把生理視窗拆成獨立 restart 子 run（w_flexion 等） |
| `scripts/5_compute/h24_preflight.py` | 起跑前檢查（設定一致、重建一致、h37 launch gate）；tmux `biocage_preflight` |
| `scripts/5_compute/h19_scheduler.py` | FIFO 排程（讀 `human_study/queue/` 下的 .job 檔）；tmux `biocage_sched` |
| `scripts/5_compute/h31_split_run.py` | job 內：主 run → 各視窗 |
| `scripts/5_compute/h23_watchdog.py` | 卡住／死掉偵測重啟；tmux `biocage_watchdog` |
| `scripts/5_compute/h18_run_gpu_case.py`, `scripts/5_compute/kill_febio.sh` | 單 case GPU 執行、殺 run |
| `scripts/5_compute/h36_nas_archive.sh` | 完成組搬 NAS 並留 symlink |
| `scripts/6_active_learning/h28_physio_prerun.py` | 批次建 case＋preflight＋排隊；用法 `h28 <workers> physio_rot al_v2/<class> <prefix> <ids> <prev|-> '<EXTRA json>'` |
| `scripts/6_active_learning/h22_active_learning.py` | 主動學習取樣（設計參數） |
| `scripts/8_audit/h33_capability_audit.py` | 由 platform_capabilities.json 產生計分表、過期判定；2026-12-22 起另有完成進度（第 1a 節）、平台目標對照（第 7 節）、`reconfirm` 子指令 |
| `../biocage-evo/ops/cyc8g_stage2_finish.sh`, `human_study/al_v2/gap_1208/cyc8g_stage2/` | CYC8G 重跑 (run B) 結束後的固定後續步驟（read：等三條跑道結束後讀值；post：結論稽核通過後才跑判定鏈、類別差異、預測模型驗證、計分表、h37）；資料夾放完成標記與紀錄，做過的步驟不重做；同一資料夾的 `apply_unstable_cycle_rule.py`（F13 第 1 步的規則文字，套到 collect_split.py 一次）與 `unstable_cycle_rule_dryrun.json`（試跑證據：只有 p121 換類別）；`apply_window_replacement_rule.py`、`window_replacements.json`、`window_replacement_rule_dryrun.json`（第 72 題甲：p131 黏死後伸一格改用獨立窗口讀值的規則文字、出處檔、試跑證據；上線時出處檔複製到演化 repo 的 results/method/split/） |
| `../biocage-evo/results/method/fric/F13FRIC_PREREGISTRATION.md`, `../biocage-evo/ops/f13fric_build.py`, `f13fric_lane.sh`, `f13fric_start.sh`, `f13fric_read.py` | F13FRIC（跑道紀錄檔在發射後才出現：al_v2 底下的 pilot_f13fric_lanes.log）：4 個開放設計（p048、p115、p003、p027）補跑標準摩擦層（製程 G、摩擦係數 0.3）；build = 建輸入檔與閘門 1，start = 等 CYC8G run B 結束後發射兩條跑道，lane = 置入＋全牛頓窗口＋必要時一個小窗口步窗口（每步只跑一次），read = scan（跑道結束後、重算比較表之前）與 final（閘門 2、類別、研究層判定） |
| `scripts/8_audit/h34_window_scan.py` | 視窗狀態掃描 |
| `scripts/8_audit/h45_mu_face_scan.py`, `scripts/8_audit/h46_mu_figs.py` | 黏死篩選摩擦下限：逐窗口單面需求與張力掃描（只讀結果）；poster 圖與不足圖 |
| `scripts/8_audit/h44_multiagent_loop_fig.py` | 多代理對抗迴圈 4:3 圖（角色間誰交什麼、誰挑戰誰、誰決定） |
| `scripts/8_audit/h42_cage_design_ideas_fig.py`, `scripts/8_audit/h43_methodology_fig.py` | cage 設計概念圖（12 類各一代表）、方法論圖（需求、流程、多代理、篩選） |
| `scripts/8_audit/h41_main_results_figs.py` | 主要成果兩張圖（模型驗證＋149 設計篩選；為何沒有設計全過），只讀結果檔 |
| `scripts/8_audit/h39_gpufe_newton_reverify.py` | gpufe 基準題用現行 Newton 求解器重跑（彎曲桿、滑動、黏著、定力保持）；不跑 FEBio，不寫 evo repo 的 results/ |
| `scripts/8_audit/h40_gpu_solver_fig.py` | GPU solver vs FEBio 白話版圖（只讀結果檔） |
| `scripts/8_audit/h38_febio_agreement_fig.py` | 平台 vs FEBio 貼合度圖與等效性檢定（只讀結果檔，不跑求解器）；`--rescan` 重掃相同輸入配對 |
| `scripts/8_audit/h37_qa_check.py` | QA A 層：R1–R18 機械檢查；`--quick` / `launch <dir>` / `--daemon 6`；tmux `biocage_qa` |
| `scripts/8_audit/h57_rebuild_sweep.py`, `human_study/qa/rebuild_sweep.json` | 重建比對：判定來源各集合抽樣，以現行 h14／h30／設定重建模型檔與窗口重啟檔，逐位元比對（能力標籤重評依據） |
| `scripts/8_audit/h58_metric_regression.py`, `human_study/qa/metric_regression.json` | 指標回歸：現行 e03／e04／e05 重算既存結果檔抽樣並逐項比對 |
| `scripts/8_audit/h59_design_field_check.py`, `human_study/qa/design_field_check.json` | 材料分佈自動比對（DIV-02）：每個籠體元素的材料區塊 = 0.2 mm 設計場值 |
| `scripts/8_audit/h60_fric_winner_scan.py`, `human_study/qa/fric_winner_scan.json` | 今日摩擦判定來源窗口的狀態有效性掃描（以判定程式本身；NUM-04／NUM-14 摩擦） |
| `human_study/qa/audits/QA_AUDIT_2026-11-21.md`, `human_study/qa/audits/QA_AUDIT_2026-11-21b.md`（複查）, `human_study/qa/h24_guard_test.json` | 2026-11-21 層 B 稽核報告（能力標籤重評、摩擦係數 0.3 實作）；h24 守門對值為 0 的試算選項的反向測試 |
| `scripts/8_audit/h61_bone_strain_check.py`, `human_study/qa/bone_strain_check.json` | 停算窗口最後一個收斂狀態的骨頭變形量（體積比、主應變）對照紀錄檔中的翻轉值（NUM-06；PI 2026-11-22 的提問） |
| `scripts/8_audit/h62_weak_spots.py`, `human_study/qa/weak_spots.json`, `human_study/WEAK_SPOTS.md` | 弱點登記表（PI 2026-11-22）：每次停算記錄先讓步的材料、位置（貼哪一面、第幾層、方位、座標）、動作與轉角、被波及的骨頭位置，附一行明確標籤；停算不作設計判定（使用限制 R18） |
| `scripts/5_compute/wait_quota.sh` | 等帳號 CPU 配額（32 核心）有空再啟動；各通道腳本在每次啟動前呼叫 |
| `scripts/5_compute/gpusched_hold.sh` | 2026-12-23 共用排程器（gpusched）的佔位：只佔執行緒名額、不做運算，tmux 跑道結束就釋放；讓帳本看得到跑道在用的核心。`wait_quota.sh` 也會把 gpusched 其他工作的執行緒算進來 |
| `human_study/WINDOW_SCAN_2026-11-21.md` | h34 重掃 916 窗口（含重啟集合） |
| `scripts/8_audit/h38_project_status.py`, `human_study/PROJECT_STATUS.md` | 專案狀態頁（PI 2026-11-18 議題 A7）：只從結果檔產生的白話一頁（設計分類、真實摩擦、估算器驗證、品質保證、計分表、機器、倉庫同步），每個數字附來源檔與時間 |
| `scripts/common/xplt.py`, `scripts/common/cage_geom.py` | 讀 FEBio xplt、cage 幾何 |

## 4. 判定程式（evo repo，決定誰 pass／fail）
| 檔案 | 做什麼 |
|---|---|
| `../biocage-evo/methods/e08_subsidence.py`, `../biocage-evo/ops/e08_batch.py`, `../biocage-evo/results/method/e08/` | 骨頭下陷起始讀值（PI 2026-11-19 補測試第 1 項；h15 終點 b：足印下 3 mm 海綿骨降伏體積 > 10 %，Morgan & Keaveny 2001）：43 個通過／灰區設計的黏死與摩擦判定狀態；summary.json；壓縮／拉伸分開 |
| `../biocage-evo/methods/e09_pushout.py`, `scripts/5_compute/h53_push_restart.py`, `human_study/al_v2/pilot_push/` | 推出試驗（PI 2026-11-19 補測試第 3 項；S9 往後 ≥ 135 N；仿 ASTM 草案 F04.25.02.02）：從正式摩擦插入存檔重啟、推前牆或後牆節點 3 mm；推力主值 = cage 整體受力平衡（上下兩面接觸力合力；2026-11-19 改，元素應力反算只有約 0.6–0.87 倍，留作下限）；試跑 p062 往後 96 N、往前 114 N |
| `../biocage-evo/methods/e10_cycles.py`, `human_study/al_v2/pilot_cyc3/`, `human_study/al_v2/pilot_cyc3r/` | 每方向 3 個循環（補測試第 4 項；S9 位移不能逐步累積）：h14/h30 的 window_cycles 鍵把屈曲窗口改成 n 個屈伸循環；e10 讀每次回中立位的 cage 位置（基準 = 繪圖檔 t 3.5）；cyc3 = 正式摩擦算法參考、cyc3r = 黏滯記憶（正式判定用法）；試跑 p062；2026-11-22 讀值改為「峰值時刻 ±0.25 秒內的極值」與「回中立內插」，雜訊下限 峰值 0.03／回中立 0.01 mm（p124 時間步對照實測），舊結果在 `../biocage-evo/results/method/e10/before_20261122_peakread/` |
| `scripts/3_cage_case/h55_astm_f2077.py`, `../biocage-evo/methods/e11_astm.py`, `human_study/al_v2/astm_f2077/` | ASTM F2077-24 式剛性夾板靜態測試（補測試第 2 項、PI 決定 6）：cage 單獨夾在兩塊剛體間，壓縮／45° 壓剪／扭轉（100 N 預壓）；報勁度與硬相應力替代降伏（不是標準的 2 % 偏移降伏）；batch.sh 跑 43 個設計 |
| `human_study/al_v2/astm_f2077_plastic/` | ASTM 夾板測試彈塑性版（PI 決定 8 乙）：h55 第 5 個參數 WE＝不降伏鍵比例（硬化斜率），反應式塑性、降伏 6/9/12/15 MPa 依硬相比例；先跑 p062 |
| `human_study/al_v2/astm_f2077_plastic_hard/`, `astm_f2077_plastic_perfect/`, `astm_f2077_mesh/` | ASTM 彈塑性正式版（只硬相降伏、硬化 2 %，全部設計；lane.sh）、p062 無硬化對照、p062 細網格敏感度（彈性＋彈塑性） |
| `human_study/al_v2/pilot_cyc3v/`, `pilot_cyc3vr/`, `pilot_cyc3vG/` | 三循環以正常活動範圍幅度（window_cycles scale 0.8，PI 決定 5）跑前 10 名＋p062；lanes.sh 每張 GPU 一條 |
| `human_study/al_v2/pilot_cyc3vdt/`, `pilot_cyc3vnum/`, `pilot_cyc3vpen/` | 三循環數值檢查（PI 決定 10）：同插入檢查點，只改窗口——時間步上限壓到 0.001 秒（window_dt 0.001，約原步數 3 倍；原 0.025 半步版效果太小已撤）／籠接觸罰則加倍（重啟檔重定義負載曲線 16）；p062、p124；run_one.sh、lanes.log |
| `human_study/al_v2/pilot_push/push2_lane.sh`, `pilot_push*/p*/w_push_post2/` | 推出試驗「整顆帶著走」版（h53 add2：前後牆同時給位移），修正單牆推法把牆推扁的問題；`push2_retry.sh` = 第一步就失敗者以小步長＋全牛頓法重試；彙整 `../biocage-evo/ops/push2_summary.py` → `results/method/e09/push2_summary.json` |
| `human_study/PI_REPORT_2026-11-21_labels_tests.md` | 給 PI 的報告：能力標籤修補結果、新測試可行性表、待決事項 11–17 |
| `human_study/al_v2/pilot_mu03rN/`, `pilot_mu03GrN/`, `pilot_mu03/drive_mu03rN.sh` | 全牛頓法試算：摩擦係數 0.3 下停算的 11 個窗口以 window_max_ups 0 從同一存檔重跑（非判定來源，供 PI 決定） |
| `human_study/al_v2/pilot_staticR/`, `pilot_staticR_run.sh` | NUM-08 摩擦：p062 路線 E 窗口靜態步對慢速動態 |
| `human_study/al_v2/pilot_cyc8v/`, `pilot_cyc8vrN/`, `pilot_cyc8vGN/`, `pilot_cyc8v/lanes8.sh` | 8 圈前屈－後伸試算（PI 決定 14：看是否達到穩定態）：p124、p036（正式插入＋路線 E 全牛頓窗口）、p140（流程 G）；讀值 e10 的 steady_state 分類 |
| `human_study/al_v2/pilot_cyc8m03/`, `pilot_cyc8m03rN/`, `pilot_cyc8m03GN/`, `human_study/al_v2/pilot_cyc8m03_build.log`, `human_study/al_v2/pilot_cyc8m03/lanes.log` | 8 圈前屈－後伸，摩擦係數 0.3（PI 2026-12-08 待決第 20 題甲）：25 個通過設計（生產 14、流程 G 11）；建置紀錄（25/25 預檢通過、第 1 關逐字比對通過）；5 條跑道的進度紀錄 |
| `../biocage-evo/ops/cyc8m03_build.py`, `../biocage-evo/ops/cyc8m03_lane.sh`, `../biocage-evo/ops/cyc8m03_drive.sh` | 上一列的建置（h14 建模＋h24 預檢＋第 1 關：與 0.35 版只差摩擦係數）、單一設計的跑道（插入 → 8 圈窗口，中斷可續跑）、一張顯示卡依序跑多個設計；重開機由 `../biocage-evo/ops/resume_all.sh` 帶回 |
| `human_study/al_v2/gap_1208/gap_lane.sh`, `human_study/al_v2/gap_1208/lane.log` | 2026-12-08 補洞跑道（能力檢查 DIV-03、NUM-16）：2 核、排在 wait_quota.sh 後面，不佔 8 圈運算的位置；先跑 p104 後伸小時間步試算，再跑 p052／p060 厚度加密（列印層不變）；tmux `biocage_gap`，已登記在 `../biocage-evo/ops/resume_all.sh`；結束標記 `GAP_LANE_DONE` |
| `human_study/al_v2/pilot_mu03Grdt/`, `human_study/al_v2/numconv_hz01/layerfix/` | 上一列的兩組模型：p104（摩擦 0.3、流程 G 檢查點、路線 E、窗口時間步 0.005；設定類別 pilot_mu03Grdt）；p052／p060 細網格（h12 `--layer-div=2`，由 `numconv_hz01/build16c.py z` 建） |
| `human_study/al_v2/gap_1208/gap_lane2.sh`, `human_study/al_v2/gap_1208/lane2.log`, `human_study/al_v2/pilot_mu03Grdt/p104_void1/` | 2026-12-08 p104 小時間步試算的第二次：第一次作廢（窗口只建了 0.05 秒，保留在 `p104_void1`）；窗口建構程式 `scripts/3_cage_case/h30_split_windows.py` 修正後重建 `pilot_mu03Grdt/p104`；跑道 2 排在跑道 1 之後（tmux `biocage_gap2`，結束標記 GAP_LANE2_DONE，機器時間上限 12 小時） |
| `../biocage-evo/ops/num14_force_residual.py`, `../biocage-evo/ops/fric_compression.py`, `../biocage-evo/ops/pilot_window_read.py` | 2026-12-08 新增的三支讀值程式：NUM-14（去掉力殘差大的狀態後重讀判定窗口）；PHY-05（真實摩擦窗口的壓縮讀值，對黏死讀值）；單一窗口的後方平移讀值（規則同 fric_compare 的 at_intact_rom，`--baseline` 可對 compare.json 驗證） |
| `human_study/al_v2/pilot_mu03/drive_newton_confirm.sh` | 全牛頓法成為正式窗口設定（PI 決定 12）的確認：5 個已通過設計兩個窗口重算，與擬牛頓法讀值比對 |
| `human_study/al_v2/numconv_hz01/build16b.py`, `lane16b.sh`, `../biocage-evo/ops/num16_multi.py` | 介面剪力「0.5 mm 塊平均」定義的多設計細網格驗證（PI 決定 16(b)）：p036、p052、p060、p113＋既有 p062 → `results/method/numconv/num16_multi.json` |
| `human_study/al_v2/numconv_hz01/build16c.py`, `lane16c.sh`, `numconv_hz01/inplane/` | 第 16(b) 項第二輪（2026-11-22 更正）：交錯（interleave）籠體的平面方向加密（檢查垂直交界面）＋ p146 厚度方向加密；`build16c.py z`（列印層厚維持 0.2 mm 的厚度加密）被 h24 擋下，待 h12 加選項。比對程式 `num16_multi.py` 第二版：兩類交界面、面數防呆、兩種分塊（柱／0.5 mm 方塊） |
| `../biocage-evo/ops/precision_budget.py` → `results/method/fric/precision_budget.json` | PI 第 19 項：判定讀值（判定點的後方平移）的數值不確定度預算（GUM 合成、U95、ISO 5725 重複性限、JCGM 106 保護帶比較、距線 U 內的設計清單、排除項與理由、參考文獻） |
| `../biocage-evo/ops/resume_daemons.sh` | 重開機後帶回看門狗的啟動檔（2026-11-22 自 resume_all.sh 拆出；能力元件 OPS 的一部分） |
| `../biocage-evo/results/round2/prereg_amendment_2026-11-22a.json` | 第二輪演化事前鎖定設定的修訂：提案程式摩擦係數 0.35 → 0.3（PI 決定 17） |
| `human_study/al_v2/pilot_mu03/build_e.py`, `drive_mu03r_d.sh`, `drive_mu03r_e.sh` | 摩擦係數 0.3 補算：d = 可能跨線的 29 個設計（已完成）；e = 其餘仍為 0.35 的 23 個設計 |
| `human_study/al_v2/pilot_pushG/`, `pilot_push/push_batch.sh` | 推出試驗排名批次（PI 決定 4 = 乙）：流程 G 設計放 pilot_pushG；每個設計跑前才建案例 |
| `human_study/al_v2/pilot_mu03G/`, `pilot_mu03Gr/`, `pilot_mu03/drive_mu03r_b.sh`, `pilot_mu03/drive_mu03G.sh` | 摩擦係數 0.3 邊界設計重跑（PI 決定 7 = 甲′）：9 個一般設計＋p061（流程 G） |
| `human_study/al_v2/pilot_fl250/`, `pilot_fl250r/`, `pilot_lbar/`, `pilot_lbarr/` | 250 N 跟隨壓力、側彎與旋轉試跑（補測試第 5 項）；無 r 的兩組窗口誤用正式摩擦算法（h18→h31 不套 restart_env），r 版用 h51 以黏滯記憶從同一插入存檔重跑 |
| `human_study/al_v2/pilot_mu03/`, `pilot_mu03r/`, `pilot_mu03/drive_mu03r.sh` | 摩擦係數 0.3 抽 5 個設計重跑（PI 2026-11-19 選乙）：mu03 = 正式流程插入、mu03r = h51 黏滯記憶屈伸窗口；與 0.35 正式結果配對比較 |
| `../biocage-evo/methods/e03_mu_req.py` | 每個狀態是否有效（兩層狀態過濾 NUM-14）、目標括號 |
| `../biocage-evo/methods/e04_dislocation.py` | cage 相對 C4 的剛體位移（滑出指標） |
| `../biocage-evo/methods/e05_compression.py` | 軟層壓縮量 |
| `../biocage-evo/methods/e07_interface_shear.py` | 硬／軟介面剪力（p99、軟側） |
| `../biocage-evo/ops/fric_compare.py` | 摩擦視窗：1.5 N·m 點與 intact ROM 點的位移 → `verdicts.json`（閘 4）；2026-11-20 起摩擦係數 0.3 為正式值（pilot_mu03r／pilot_mu03Gr 優先，0.35 讀值留在 mu035 欄，邊界 ±0.005 mm 標示，PI 決定 9） |
| `../biocage-evo/ops/e07_batch.py` | 介面剪力批次＋3 MPa 判定 → `e07_verdicts.json` |
| `../biocage-evo/methods/e06_hard_stress.py` | 硬相持續應力讀值（e06，OBS-01；18 % × sig_hard 暫定門檻，只記錄不判定） |
| `../biocage-evo/ops/obs01_batch.py` | OBS-01 批次：T19（最後方點、硬體素剛體擬合，在 e04 內）＋ e06 跑遍黏死與摩擦勝出窗口 → `results/method/obs01/` |
| `../biocage-evo/ops/shortcut_consistency.py` | PHY-05 捷徑一致性：tied mu_req_max vs 摩擦後方位移（等級相關、線性殘差、灰帶）→ `shortcut_consistency.json` |
| `../biocage-evo/ops/num16_metric_check.py` | NUM-16：正式網格 vs 細網格的介面剪力統計量比較（逐面 p99 vs 0.5 mm 塊平均）→ `results/method/numconv/num16_metric_check.json` |
| `../biocage-evo/ops/collect_split.py` | 合併所有閘：tied 篩選 → 滑出 → 剪力 → radial-mix 排除 → `split/*_merged.json` |
| `../biocage-evo/ops/numconv_compare.py`, `../biocage-evo/ops/degr_compare.py` | 數值收斂、退化敏感度比較 |
| `../biocage-evo/docs/GPUFE_VERIFICATION_PLAN.md` | gpufe 驗證計畫：V1–V23、門檻、真相來源、文獻、停損點 |
| `../biocage-evo/results/gpufe_verify/VERIFICATION.md` | gpufe 驗證紀錄（2026-12-13 改寫）：V1–V23 每一項的狀態（通過／不通過／開發結果／未做）、V21a 結果表、當天四個發現、各關卡結果。回報 gpufe 進度先讀這份 |
| `../biocage-evo/results/gpufe_verify/v2/GPUFE_V22_PREREGISTRATION.md`, `GPUFE_V22_CONCLUSION_AUDIT.md` | V22（黏死檔速度停損關卡）的預先註冊與結論稽核：通過；含 12-13 下午的勘誤（FEBio 的 thx／thy／thz 是旋轉向量） |
| `../biocage-evo/results/gpufe_verify/v2/GPUFE_V21A_PREREGISTRATION.md`, `GPUFE_V21A_CONCLUSION_AUDIT.md`, `v20_window_v21a_*.json`, `v21a_window_start.json` | V21a（真實摩擦生產檔，gpufe 對 FEBio 的滑動量，三份保留輸入）的預先註冊、結論稽核（不通過）、三份結果、各步結束時滑動量的讀數 |
| `../biocage-evo/gpufe/verify/v20_window.py` | gpufe 跑生產摩擦檔的執行檔：寫出 FEBio 格式的紀錄、每個增量存報告、與 FEBio 的 C3 與滑動向量比較；選項 `snap`、`resume` |
| `../biocage-evo/gpufe/gate1e_dynamic.py`, `../biocage-evo/results/gpufe_verify/gate1e/gate1e_report.json` | 關卡 1e：動態步驟（質量、剛體慣性、FEBio 的剛體運動學）對 FEBio，三個負對照 |
| `../biocage-evo/gpufe/verify/v01_reader_audit.py`, `v04_objectivity.py`, `v05_taylor.py`, `v05b_stick_slip_normal.py`, `v03_materials.py` | 階段 1 的驗證腳本：V1 讀檔稽核（整棵 XML 樹）、V4 客觀性、V5 泰勒餘項、V5b 黏滑法向力、V3 材料（已寫未跑）；結果在 `results/gpufe_verify/v2/` |
| `../biocage-evo/results/gpufe_verify/v2/GPUFE_V21C_PREREGISTRATION.md`, `GPUFE_V21C_CONCLUSION_AUDIT.md`, `v21c_matched_points.json`, `v20_window_v21c_*.json` | V21C（V21a 窗口前差距的成因：gpufe 踩 FEBio 的時間點，調參設計 p014 的母流程）的預先註冊（含讀數前的補充）與結論稽核：依自己的閘門作廢；描述性數字 0.0228 → 0.0036 mm |
| `../biocage-evo/results/gpufe_verify/v2/GPUFE_V19_PREREGISTRATION.md`, `GPUFE_V19_CONCLUSION_AUDIT.md`, `v19_roundtrip_v19a_*.json`, `v19_recompute_v19b_*.json`, `v19_gpufe_v19c_*.json`, `v19_onoff_v19c_*.json` | V19（gpufe 輸出接判定程式）第一次註冊與結論稽核：不通過（寫檔、輸出程式的應力應變、讀入都過；「開與不開輸出各算一次要相同」2 個都沒過，原因是該方法分不出輸出與求解器每次計算的差） |
| `../biocage-evo/results/gpufe_verify/v2/GPUFE_V19S_PREREGISTRATION.md`, `GPUFE_V19S_CONCLUSION_AUDIT.md`, `v20_window_v19s_*.json`, `v19_state_v19s_*.json` | V19 的追加註冊與結論稽核：通過（每次輸出前後，求解器狀態逐位元相同，580 筆全過）；V19 依註冊規則升為通過，自行決定、PI 可改回 |
| `../biocage-evo/results/gpufe_verify/v2/GPUFE_V7_PREREGISTRATION.md`, `GPUFE_V7_CONCLUSION_AUDIT.md`, `v20_window_v07_*.json`, `v07_repeat_v07_*.json`, `../biocage-evo/gpufe/verify/v07_repeat.py` | V7（可重現）的預先註冊、結論稽核與比較程式：打開選項 `deterministic` 時重算逐位元相同（同卡兩次、換卡一次），預設設定不可重現；狀態「部分」，待決第 52 項 |
| `../biocage-evo/gpufe/verify/v20_joint_toy.py`, `../biocage-evo/results/gpufe_verify/v2/v20_joint_toy.json` | gpufe 關節（一個指定轉角）對 FEBio 的小模型檢查：三個案例、切線有限差分、對照 | 主線 |
| `../biocage-evo/gpufe/verify/v20_febio_restart_tie.py`, `../biocage-evo/results/gpufe_verify/v2/v20_febio_restart_tie.json` | FEBio 重啟會把黏死介面重新黏一次（兩塊方塊，連續對重啟）；另含 gpufe 對 FEBio 的黏死伸長量比較（均勻與不均勻壓力） | 主線 |
| `../biocage-evo/results/gpufe_verify/v2/v20_febio_split_vs_unsplit_dev.json` | FEBio 對 FEBio：p121、p039 前屈窗口「整段連續」對「拆窗重啟」的判定數字 | 主線 |
| `../biocage-evo/results/method/fric/REL49_PREREGISTRATION.md`, `REL49_CONCLUSION_AUDIT.md`, `rel49_readout.json`, `rel49_e04/`; `../biocage-evo/ops/rel49_lane.sh`, `ops/rel49_read.py`; `human_study/al_v2/pilot_rel49*/`, `pilot_rel49_lanes.log` | REL49：C3 放開步驟的 FEBio 測試（一個設計 p014、八臂）。註冊、讀數、稽核（判定「收斂中」）與算例。`rel49_e04/` 沒有進版本庫（檔內有伺服器絕對路徑） | 主線 |
| `../biocage-evo/gpufe/verify/v20_autopen_check.py`, `../biocage-evo/results/gpufe_verify/v2/v20_autopen_check_dev_p000.json`, `v19_gpufe_dev_v20k_p000_*.json`, `v20_window_dev_v20k_*.json`, `v07_repeat_dev_v20k_{T,F}.json` | V20 開發：FEBio 自動罰則在斜面上較小（逐面檢查）、gpufe 選項 auto_penalty_modulus、p000 四種組合的讀數、預設不變的證明 | 主線 |
| `../biocage-evo/results/gpufe_verify/v2/GPUFE_V20_PREREGISTRATION.md`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_V20_CONCLUSION_AUDIT.md`, `../biocage-evo/gpufe/verify/v20_read.py`, `../biocage-evo/gpufe/verify/v20_ref_spread.py` | V20 第一次註冊（5 個保留設計）：在閘門作廢，判定「算不出」；原因是檢查工具的三個錯，gpufe 沒有算過保留設計 | 主線 |
| `../biocage-evo/results/gpufe_verify/v2/GPUFE_V20B_PREREGISTRATION.md`, `../biocage-evo/gpufe/verify/v20b_lane.sh`, `../biocage-evo/gpufe/verify/v20b_read.py`, `../biocage-evo/gpufe/verify/v20b_ref_check.py`, `../biocage-evo/gpufe/verify/v20b_febio_e04.py` | V20 第二次註冊：流程腳本、讀數程式、參考有效性 R（只讀 FEBio）、FEBio 的 e04 讀數事實；`v19_plot.py` 加了 `sametime`（兩邊讀同一時間，預設關） | 主線 |
| `../biocage-evo/results/gpufe_verify/v2/GPUFE_V20B_CONCLUSION_AUDIT.md`, `../biocage-evo/results/gpufe_verify/v2/v20b_readout.json`, `../biocage-evo/gpufe/verify/v20b_traj.py`, `../biocage-evo/results/gpufe_verify/v2/v20b_traj_p121_extension.json` | V20 第二次註冊的結果：不通過（35 個數字 1 個超過，p121 後伸 mu_squeeze −6.07 %）；逐狀態的描述性比較 | 主線 |
| `../biocage-evo/gpufe/verify/v20b_laws_on_febio.py`, `../biocage-evo/gpufe/verify/v20_dev_table.py`, `../biocage-evo/results/gpufe_verify/v2/v20_dev_table_all.json`, `../biocage-evo/results/gpufe_verify/v2/v20_dev_table_m.json` | V20 之後的開發（沒有判定）：把 gpufe 的接觸公式放在 FEBio 的狀態上算；開發窗口的比較表由報告檔產生（不手打數字）。求解器新選項 `contact_points="gauss"`、`contact_normal="slave"`（預設不動）在 `../biocage-evo/gpufe/contact.py` | 主線 |
| `../biocage-evo/results/gpufe_verify/v2/GPUFE_V2B_PREREGISTRATION.md`, `../biocage-evo/gpufe/verify/v02b_contact_resultant.py`, `../biocage-evo/gpufe/verify/v02b_read.py`, `../biocage-evo/gpufe/verify/v02b_lane.sh` | 計畫 V2b 的註冊（2026-12-14 15:41）：同一個狀態下三種接觸算法的合力與合力矩對 FEBio，12 個沒看過的黏死設計；程式、讀數、流程腳本 | 主線 |
| `../biocage-evo/results/gpufe_verify/v2/GPUFE_V2B_CONCLUSION_AUDIT.md`, `../biocage-evo/results/gpufe_verify/v2/v02b_v2b_readout.json` | V2b 第一次註冊的結論稽核與讀出檔：算不出（48 個單位只有 16 個能判）。原因是設計只照「檔案存在」選，多數 FEBio 窗口提早停 | 主線 |
| `../biocage-evo/gpufe/verify/v02b_febio_facts.py`, `../biocage-evo/results/gpufe_verify/v2/v02b_facts_reserve.json` | 只讀 FEBio 結果的事實表：每個設計、窗口、籠面有幾個狀態、滑動力多大、能不能判。註冊之前先用它選設計並固定單位清單 | 主線 |
| `../biocage-evo/results/gpufe_verify/v2/GPUFE_V2B2_PREREGISTRATION.md`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_V2B2_CONCLUSION_AUDIT.md`, `../biocage-evo/results/gpufe_verify/v2/v02b_v2b2_readout.json` | V2b 第二次註冊（2026-12-14 16:49）與結論稽核：節點算法不通過（最大差 87 %），兩個積分點選項在 5 % 以內。範圍只有籠體兩個無摩擦滑動面。待決第 61 題 | 主線 |
| `../biocage-evo/gpufe/verify/v0809_contact_bench.py`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_V8V9_PREREGISTRATION.md`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_V8V9_CONCLUSION_AUDIT.md`, `../biocage-evo/results/gpufe_verify/v2/v0809_reg_readout.json` | 計畫 V8（接觸 patch test）與 V9（Hertz）的程式、註冊（2026-12-14 17:29）、結論稽核與讀出檔：出廠預設不通過；V8 所有設定都不過，V9 圓角 1e-5 mm 時三種算法都過。待決第 61 題的補充 | 主線 |
| `../biocage-evo/gpufe/verify/v11_sliding_ratio.py`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_V11_PREREGISTRATION.md`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_V11_CONCLUSION_AUDIT.md`, `../biocage-evo/results/gpufe_verify/v2/v11_reg_readout.json` | 計畫 V11（滑動時切向力 ÷ 正向力 = μ）的程式、註冊（2026-12-14 17:54）、結論稽核與讀出檔：通過，8 個算例最多差 1.27 %。FEBio 4 沒開 stick-memory 時在其中 6 個算例低到 15 %（只列事實） | 主線 |
| `../biocage-evo/results/gpufe_verify/v2/v20_window_dev_v20j_*.json`, `v19_gpufe_dev_v20j_*.json`, `v07_repeat_dev_v20j_*.json`, `v01_reader_audit_dev_v20j_p000.json` | V20 開發讀值（p000 兩個窗口：連續、只用比值、收緊、重黏；舊算例逐位元不變的證明；讀檔稽核）。不是註冊結果 | 主線 |
| `../biocage-evo/results/gpufe_verify/v2/V6_LITERATURE_NOTES.md` | V6（停止條件）與黏滑收斂問題的文獻筆記（Abaqus、ANSYS、FEBio 的預設收斂準則、彈性滑移、增量大小規則），附出處網址；開發筆記，不是結論 |
| `../biocage-evo/gpufe/xplt_write.py`, `gpufe/verify/v19_plot.py`, `gpufe/verify/statefp.py` | gpufe 寫 FEBio 繪圖檔的程式；V19 的五種檢查模式（roundtrip、recompute、gpufe、onoff、state）；求解器整體狀態的逐位元指紋 |
| `../biocage-evo/results/gpufe_verify/v2/GPUFE_V21D_PREREGISTRATION.md`, `GPUFE_V21D_CONCLUSION_AUDIT.md`, `v20_window_v21d_*.json`, `v21d_readout.json` | V21D（V21a 第二次：gpufe 在動態步驟踩 FEBio 的時間點，三份新保留窗口 p093 屈曲、p105 伸展、p110 屈曲）的預先註冊、結果與結論稽核 |
| `../biocage-evo/results/gpufe_verify/v2/GPUFE_STAGE1A_PREREGISTRATION.md`, `GPUFE_STAGE1A_CONCLUSION_AUDIT.md`, `v04_objectivity_stage1a_*.json`, `v05b_stick_slip_normal_stage1a.json` | 階段 1A（V4 客觀性、V5b 黏滑切換時法向力連續）的預先註冊、結果與結論稽核：通過 |
| `../biocage-evo/results/gpufe_verify/v2/GPUFE_V3_PREREGISTRATION.md`, `GPUFE_V3_CONCLUSION_AUDIT.md`, `v03_materials_v3_*.json` | V3（材料應力在生產應變範圍內對 FEBio 單元素模型，兩份保留狀態 12 種材料）的預先註冊、結果與結論稽核：通過 |
| `../biocage-evo/gpufe/verify/v_ctl2x.py`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_CTL2X_PREREGISTRATION.md`, `GPUFE_CTL2X_CONCLUSION_AUDIT.md`, `v_ctl2x_*.json` | V3、V4、V5b 的補做對照（注入門檻 2 倍與 0.5 倍的錯）：2 倍 49 列全抓到、0.5 倍 49 列沒誤報；不新增通過項目；結論稽核通過 |
| `../biocage-evo/gpufe/verify/v06_floor_count.py`, `../biocage-evo/results/gpufe_verify/v2/v06_floor_count_explore.json` | V6 的探索性計數（不是判定）：六個已註冊窗口裡，結束時殘餘力不大於 0.05 牛頓絕對下限的增量數（靜態 1286／1293、動態 647／770；上限） |
| `../biocage-evo/results/method/fric/REL49_PREREGISTRATION.md`, `../biocage-evo/ops/rel49_lane.sh`, `../biocage-evo/ops/rel49_read.py` | 待決第 48、49 題的 FEBio 單一設計測試（p014；C3 放開步驟的增量、製程 G、母流程靜摩擦記憶、剛體靜止修補）：預先註冊、執行 lane、讀數程式 |
| `human_study/al_v2/pilot_rel49_lanes.log`, `third_party/FEBio_rk9/README.txt` | 上述測試的執行紀錄（各臂的資料夾：human_study/al_v2/ 底下 pilot_rel49 加臂名 b、d、e、s、G、Gd、k0、k1，窗口再加 r）；測試用 FEBio 執行檔（cbuild_fric 加修補 9，不是正式程式庫）的說明 |
| `../biocage-evo/gpufe/verify/febio_time_points.py`, `v21c_matched_points.py`, `v21_holdout_readout.py` | 讀 FEBio 紀錄檔裡動態步驟的收斂時間點（給求解器選項 `time_points`）；V21C 的讀出；V21A／V21D 註冊讀數（R1、R2、容許值）的讀出。都不跑求解器 |
| `../biocage-evo/results/gpufe_verify/v2/v20_window_dev_p014_inc*.json`, `v20_window_dev_p014_mp.json`, `v21a_offset_subtracted_explore.json`, `v21_target_moment_explore.json` | 開發與探索性讀數（不是證據）：調參設計 p014 隨動載荷步驟的增量大小掃描（0.05／0.025／0.01／0.0025）、踩 FEBio 時間點的整窗結果、扣掉窗口起點差之後的窗口差、目標力矩那一刻的滑動量 |

## 5. 結果檔（匯報的數字只能從這裡引）
| 檔案 | 內容 |
|---|---|
| `../biocage-evo/results/method/split/best_by_design_merged.json` | 每設計每視窗最佳 tied 結果 |
| `../biocage-evo/results/method/split/comp_by_design_merged.json` | 壓縮測試合併 |
| `../biocage-evo/results/method/split/manual_overrides.json` | 人工覆寫（須有 DECISIONS 依據） |
| `../biocage-evo/results/method/fric/compare.json` | 每個摩擦視窗：reached 旗標、t_rom、u_h、posterior |
| `../biocage-evo/results/method/fric/verdicts.json` | 閘 4 滑出判定（fail／pass／open＋理由） |
| `../biocage-evo/results/method/fric/e07_summary.csv`, `../biocage-evo/results/method/fric/e07_verdicts.json` | 介面剪力值與判定 |
| `../biocage-evo/results/method/obs01/` | OBS-01 讀值：每勝出窗口的 T19 與 e06 json、`obs01_summary.json` |
| `../biocage-evo/results/method/obs01/e06_location_check.json` | e06 高應力元素是否在硬軟介面（三個窗口的檢查） |
| `../biocage-evo/results/method/numconv/num16_metric_check.json` | NUM-16 網格比較結果（p062 前屈） |
| `../biocage-evo/results/method/fric/shortcut_consistency.json` | PHY-05 捷徑一致性重算（73 設計，2026-11-18） |
| `../biocage-evo/results/method/split/div04_noncomputable_bias.json` | DIV-04：算不出設計在家族／梯度／製法／E_soft 分位的比例（149 設計） |
| `../biocage-evo/results/method/fric/eval_point_sensitivity.json` | 評估點（1.5 N·m vs ROM）敏感度 |
| `../biocage-evo/results/method/fric/c3_reactions_t3.json` | C3 在 t 3 的反力（漸放用） |
| `../biocage-evo/results/method/fric/static_release_stops_lastJ.json` | 6 個 t<3 停算 run 末態軟層壓縮（T05 檢查，≤2 %） |
| `human_study/figures/mu_requirement/` | h46 輸出：`fig_mu_poster`、`fig_mu_gaps`（pdf/png/svg）、`fig_mu_legends.md`、`mu_face_scan.json`（505 窗口）、`figure_numbers.json` |
| `human_study/figures/main_results/` | h41 輸出：`fig1_model_and_screen`、`fig2_why_none_pass`、`fig3_cage_design_ideas`、`fig4_methodology`、`fig5_multiagent_loop`（pdf/png/svg）、`figure_legends.md`、`fig3_fig4_legends.md`、`figure_numbers.json`、`fig3_representatives.json` |
| `human_study/figures/gpu_solver_agreement/` | h40 輸出：`fig_gpu_solver_vs_febio.pdf/.png/.svg`、`figure_legend.md`、`process_table.csv`、`group_tests.json`；`newton_reverify/`（h39 結果）、`gate2_fine/`（第 2 關細步長重跑） |
| `human_study/figures/febio_agreement/` | h38 輸出：`fig_febio_agreement.pdf/.png/.svg`、`figure_legend.md`、`equivalence_tests.csv`（每列檢定）、`figure_data.json`（配對與 gate 2 紀錄）、`same_input_scan.json`（輸入雜湊掃描）、`gate2_rerun_20261105/`（gpufe gate 2 今日重跑紀錄，未覆蓋 evo repo 的 results/） |
| `../biocage-evo/results/method/fric/retired_wrong_faces_20261104/` | 作廢的舊介面版 e07 輸出（勿引用） |
| `../biocage-evo/results/method/e10/pilot_cyc8vrN_p036.json`, `../biocage-evo/results/method/e10/pilot_cyc8vrN_p124.json`, `../biocage-evo/results/method/e10/pilot_cyc8vGN_p140_partial.json` | 8 圈前屈＋後伸循環的讀值（2026-12-07 讀出；PI 第 14 項）：p036、p124 每圈持續往後累積，p140 只到第 2 圈 |
| `../biocage-evo/results/method/e10/CYC8_CONCLUSION_AUDIT.md` | 8 圈循環結論的稽核紀錄（帳號工具 `postflight --check` 通過） |
| `../biocage-evo/results/method/e10/CYC8M03_PREREGISTRATION.md` | 8 圈（摩擦 0.3）判定規則的預先註冊（2026-12-08 開跑前提交 5f0c025）：讀法 e10 不改、穩定或收斂中才算通過、持續累積 → 設計問題、未滿 8 圈 → 數值問題；輸出 `results/method/e10/cyc8m03/` |
| `../biocage-evo/results/method/fric/pipeline_item26.log`, `../biocage-evo/results/method/fric/pipeline_item26b.log` | 第 26 題（同一批運算取最保守）與第 28(b) 題（旗標）套用後的判定流程重跑紀錄：判定與類別零變動、新旗標 5 個窗口；26b = 稽核 D-20261208-13 後改為先比 mu_squeeze 的重跑（只有產生時間不同） |
| `../biocage-evo/results/method/numconv/num14_force_residual.json` | NUM-14 結果（2026-12-08）：140 個路線 E 判定窗口，力殘差門檻 10 %／20 % 下讀值變化 0.000 毫米、類別變動 0 |
| `../biocage-evo/results/method/fric/compression_under_friction.json`, `../biocage-evo/results/method/fric/compression_under_friction_cache/` | PHY-05 結果（2026-12-08）：73 個設計在真實摩擦下的壓縮讀值；通過名單 24／25 守得住，p039 守不住（前屈峰值 28.6 %）；黏死在前屈一律偏低（中位 5.1、最大 14.3 個百分點）；快取為每窗口一檔 |
| `../biocage-evo/results/method/numconv/NUM16_LAYERFIX_PREREGISTRATION.md`, `../biocage-evo/results/method/fric/MU03_DT_PILOT_PREREGISTRATION.md` | 2026-12-08 兩份預先註冊（提交 2e04eed，運算前）：交錯設計厚度加密（NUM-16）；p104 後伸窗口小時間步試算（DIV-03，待決第 29 題） |
| `../biocage-evo/results/method/fric/MU03_DT_PILOT2_PREREGISTRATION.md`, `../biocage-evo/results/method/fric/mu03_dt_pilot_p104.json`, `../biocage-evo/results/method/fric/MU03_DT_PILOT_CONCLUSION_AUDIT.md` | 2026-12-08 p104 試算：第一次的作廢紀錄與結論稽核（判定「無法判定」）；第二次的預先註冊（提交 d5c6da2，運算前；判準補上「只有正常結束不算算得出」、單調性檢查從 t 3.55 起算、時限 12 小時） |
| `../biocage-evo/results/method/numconv/NUM16_LAYERFIX_CONCLUSION_AUDIT.md`, `../biocage-evo/results/method/numconv/num16_multi_1208.log` | 2026-12-08 NUM-16 交錯設計厚度加密的結論稽核（判定「不通過」：5 % 容差沒達到；逐面 p99 相對差 −15.8 %…+19.0 % → 使用限制 R21）與讀值程式的執行紀錄 |
| `../biocage-evo/results/method/fric/mu03_dt_pilot2_p104.json`, `../biocage-evo/results/method/fric/MU03_DT_PILOT2_CONCLUSION_AUDIT.md` | 2026-12-08 p104 第二次試算的結果與結論稽核：算得出，位移 −0.012 毫米（小於不確定度），R20 上界維持；單調檢查規則的改寫見待決第 39 題 |
| `../biocage-evo/results/method/fric/MU03_DT_EXT_PREREGISTRATION.md`, `../biocage-evo/ops/mu03_dt_ext_summary.py`, `human_study/al_v2/gap_1208/gap_lane3.sh`, `human_study/al_v2/gap_1208/lane3.log` | 2026-12-08 其餘 8 個流程 G 後伸窗口的小時間步試算：預先註冊與彙整程式（提交 4072912）、跑道 3（tmux `biocage_gap3`，結束標記 GAP_LANE3_DONE）；輸出 `../biocage-evo/results/method/fric/mu03_dt_ext/`、`mu03_dt_ext.json` |
| `../biocage-evo/results/method/fric/mu03_dt_ext.json`, `../biocage-evo/results/method/fric/MU03_DT_EXT_CONCLUSION_AUDIT.md`, `../biocage-evo/ops/mu03_dt_ext_window_detail.py`, `../biocage-evo/results/method/fric/mu03_dt_ext/window_detail.json` | 2026-12-09 8 個小時間步窗口的結果：8 個全部算得出，位移 −0.025 到 +0.016 毫米；結論稽核（postflight 通過，判定「維持」）；事後加的檢查程式（無效狀態與力矩下降的位置）與其輸出 |
| `human_study/al_v2/gap_1208/RESUME_CHECKPOINT.md` | 2026-12-09 接續用的檢查點：依序列出每一步的狀態、證明檔、完成標記。中斷後（用量上限、伺服器重啟）從第一個不是 done 的步驟接著做，不重跑 |
| `human_study/al_v2/gap_1208/closeout_checks.sh`, `human_study/al_v2/gap_1208/closeout/`, `human_study/al_v2/gap_1208/stale_list.py` | 2026-12-09 收尾檢查（過期標籤清單、計分表、屬性測試、帳本、完整品質檢查、專案狀態、配對盤點），在 tmux `biocage_closeout` 依序跑；每項寫一個 `.done` 檔（內含結束碼），重啟時跳過已完成的項目 |
| `human_study/al_v2/gap_1208/archive_batch3.sh` | 2026-12-09 第三批歸檔（12-08 跑完的小時間步試算與 5 個舊小測試集合）；結束標記 ARCHIVE_BATCH3_DONE 在 `human_study/nas_archive.log` |
| `human_study/al_v2/gap_1208/evidence_local/` | 2026-12-09 原本只在暫存區的證據，搬到這裡（不進 git）：舊快取試跑的三份判定流程（使用限制 R22、待決第 34 題的依據）、歸檔後的判定流程比對、屬性測試全跑紀錄、各檔修改前的備份 |
| `../biocage-evo/ops/num0708_fresh_read.py`, `../biocage-evo/results/method/numconv/num0708_fresh_read.json` | 2026-12-08 NUM-07（連續對獨立窗口）與 NUM-08（靜態對慢速動態）兩邊都以現行讀值程式重讀的比對（不經舊快取）；讀值在 `results/method/numconv/num0708_fresh/` |
| `../biocage-evo/ops/split_cache_recheck.py`, `../biocage-evo/results/method/numconv/split_cache_recheck.json` | 2026-12-08 獨立窗口的黏死讀值（236 個在用）以現行程式全部重讀並與現存值比對：236／236 相同（壓縮與脫位）；重讀檔在 `results/method/numconv/split_cache_fresh/` |
| `human_study/qa/audits/QA_AUDIT_2026-12-08c.md`, `human_study/qa/audits/QA_AUDIT_2026-12-08d.md` | 2026-12-08 兩次窄範圍第二層稽核：R20、閘門檔改動、重新確認、PHY-05（c）；修正複查、h30、作廢試算與第二份註冊、R21、R22（d） |
| `human_study/qa/audits/QA_AUDIT_2026-12-09.md` | 2026-12-09 獨立稽核第四次（接續 12-08d）：前次兩條不符經稽核員複查改為符合；8 個小時間步窗口的先後、分類、位移由稽核員重算相同；兩條新的低嚴重度數字錯已更正並複查；7 點待負責人簽核 |
| `human_study/qa/audits/QA_AUDIT_2026-12-13_gpufe.md` | 2026-12-13 獨立稽核（gpufe 自製求解器當天的全部說法）：與 PI 決策不符 0 條、R04 完好；六份預先註冊先後、數字、判定規則、保留設計紀律逐份核對；發現高 0、中 6、低 15（共 21 條）（都是說法強於證據），已更正（evo bb1d82e 與平台紀錄 DECISIONS 18:1x-18:4x、待決第 50 題） |
| `human_study/qa/audits/QA_AUDIT_2026-12-17.md` | 2026-12-17 獨立稽核（G56 閘門 1、CYC8DTR、NUMSTAB、TIEDCOV2 判讀，collect_split 的 NUMSTAB 與 CYC8P036 規則，滑脫總表 TIEDCOV2 合併，h37 ROUTE_E）：20 條新登記；不符 2 條（D-20261217-12 p039 排序值未用 TIEDCOV2 值，當天已修；D-20261215-13 能力標籤過期，G56 切換後一次更新）；判定、類別、通過名單沒有被悄悄改動 |
| `human_study/qa/audits/QA_AUDIT_2026-12-18.md` | 2026-12-18 獨立稽核（PI 12-18 簽核、G56 第 2 階段與切換、能力標籤更新、CYC8G 預先註冊與程式）：20 條新登記；不符 4 條（D-20261218-20 滑脫總表沒重建、D-20261218-16 CYC8G 閘門 2 不過的處理、D-20261217-20 8 圈母流程揭露、D-20261215-13 標籤日期與 NUM-14 證據），當天處理見 DECISIONS 2026-12-18 15:xx |
| `../biocage-evo/ops/service_check.sh`, `../biocage-evo/work/ops/services.log` | 2026-12-09 每小時的服務檢查（由 `../biocage-evo/roles/run_foreman.sh` 在工頭之前呼叫，工頭跑不起來時也照跑）：看門程式不在就重開；其他常駐服務（排程器、起跑前檢查、顯示卡取樣、品質檢查、核心分配、兩個保活、演化常駐程式）不在就寫 ALERT；每次一行 |
| `tests/property/test_x5_solver_plugin.py` | 2026-12-09 起跑紀錄記下顯示卡求解外掛指紋（`scripts/5_compute/h24_preflight.py` 的 solver_plugin）與品質規則 R25 的屬性測試，含故意寫錯的對照 |
| `../biocage-evo/results/method/e10/cyc8m03/`, `../biocage-evo/results/method/e10/cyc8m03_summary.json`, `../biocage-evo/results/method/e10/CYC8M03_CONCLUSION_AUDIT.md`, `../biocage-evo/ops/cyc8m03_summary.py` | 2026-12-11 8 圈運算（25 個通過設計、摩擦係數 0.3）的逐設計讀值、彙整、結論稽核（已通過檢查）與彙整程式（運算結束後才寫，稽核內已揭露）。算完 7 個；算不出 18 個；待決第 42 題 |
| `human_study/al_v2/gap_1208/smoke_1211/` | 2026-12-11 平台試車：新設計執行程式的驗收用設計檔與紀錄（accept_p061）、全新設計 smoke_A 的設計檔、跑道腳本 `lane.sh`、跑道紀錄與完成標記。不是判定來源 |
| `human_study/al_v2/pilot_cyc8m03rNdt/`, `human_study/al_v2/pilot_cyc8m03GNdt/`, `../biocage-evo/ops/cyc8dt_lane.sh`, `../biocage-evo/ops/cyc8dt_drive.sh`, `../biocage-evo/results/method/e10/CYC8DT_PREREGISTRATION.md` | 2026-12-11 起：8 圈運算的小時間步試算 CYC8DT（PI 待決第 42 題「試新算法」）：4 個設計（p065、p094 一般插入；p064、p082 流程 G），窗口時間步 0.005，每個設計一次、上限 7 天；預先註冊單獨提交（cbcb607）；跑道在 tmux biocage_cyc8dt，`gate1.txt` 是與原 8 圈模型只差時間步的比對，`lanes.log` 是跑道紀錄。判定流程不讀。 |
| `../biocage-evo/ops/div04_bias.py`, `../biocage-evo/results/method/split/div04_noncomputable_bias_20261211.json` | DIV-04（算不出設計無偏）的重算程式與 2026-12-11 結果：先用 11-18 的 open 名單重現舊計數（逐項相同），再數現在的 open 設計（24／149，沒有類別超過 2 倍整體比例）。 |
| `tests/property/test_x6_cycle_gate.py` | 判定流程 8 圈條件（未結發現 FE-799 的修正，PI 待決第 42 題 (a)）的屬性測試：穩定／收斂中 → 通過、持續累積 → 設計失敗、算不出 → 數值、沒有紀錄 → 觀測；含故意關掉條件的對照與資料測試。 |
| `human_study/al_v2/gap_1208/closeout/cyc8m03_xplt_delete_manifest_1211.json` | 2026-12-11 依 PI 待決第 35 題 (b) 刪除的 25 個 8 圈窗口原始結果檔（603 GB）清單：路徑、大小、時間，與刪後 25 個讀值逐位元相同的比對結果。 |
| `../biocage-evo/ops/alloc_case_ids.py`, `../biocage-evo/results/round2/case_ids.json` | 第二輪新設計的編號（p150 起）唯一的配號程式與對照表（編號 → 批次、設計、高度；PI 2026-12-11 待決第 43 題 U2）。讀 `ops/propose_round.py` 的 proposals.json；p000–p149 與 p900–p999 不配。 |
| `tests/property/test_x7_case_ids.py` | 新設計編號規則的屬性測試：執行程式 h63 的 check_case_id 與配號程式（不重複、不撞資料夾、重跑不多配），含故意寫錯的對照。 |
| `../biocage-evo/docs/ROUND2_RUNBOOK.md` | 2026-12-23 第二輪操作手冊（英文在前、中文完整對照）：每一站由哪個指令做、寫出什麼、兩種求解器共用的資料夾合約、測了什麼、還沒做什麼、啟動第一輪的指令。先讀這一份。 | 設計演化線 |
| `../biocage-evo/ops/r2_round.py`, `../biocage-evo/ops/r2_ideation.py`, `../biocage-evo/ops/r2_score.py`, `../biocage-evo/ops/r2_agent_stub.py` | 2026-12-23 第二輪的驅動程式（有標記檔、可接續）、點子鏈（naive → tagger → 上限 → senior → mentor → 編譯 → 抽籤 → 稽核道，含隔離檢查）、程式裁判（新穎度、實驗卡、各臂統計）、自我測試用的替身角色程式。判定不在這裡做，判定仍由判定鏈產生。 | 設計演化線 |
| `../biocage-evo/ops/r2_eval.py`, `../biocage-evo/ops/r2_lane.sh`, `../biocage-evo/ops/r2_gpufe_lane.sh`, `../biocage-evo/ops/r2_start.sh`, `../biocage-evo/ops/r2_cap_run.sh`, `../biocage-evo/ops/r2_lane_selftest.sh` | 2026-12-23 第二輪與求解器的接口：設計檔產生、單一窗口的讀數紀錄（FEBio + cuDSS 與 gpufe 兩種來源、欄位相同；gpufe 的紀錄註明限制 R04）、FEBio 跑道（摩擦／黏死）、gpufe 跑道、跑道啟動器（tmux + 共用排程器佔位）、置入時間上限（只計置入；到上限時由置入紀錄檔決定）與它的替身自我測試。 | 設計演化線 |
| `tests/property/test_x10_compiled_mesh_gate.py` | 2026-12-23 發射關卡對編譯網格（格網文法）的屬性測試：重建比對通過、改過的網格／缺規格／錯高度被擋，含「一律放行」「一律擋下」兩個故意寫錯的對照；家族網格規則與五個指紋鍵不變。 | 設計演化線 |
| `../biocage-evo/results/round2/R2IO_PREREGISTRATION.md`, `../biocage-evo/results/round2/R2IO_PREREGISTRATION_AMENDMENT_1.md`, `../biocage-evo/results/round2/R2IO_CONCLUSION_AUDIT.md`, `../biocage-evo/results/round2/R2IO_timing.json`, `../biocage-evo/results/round2/eval/io_check_1223/`, `../biocage-evo/work/round2/io_check_1223/` | 2026-12-23 輸入輸出接線測試 R2IO：預先註冊與修訂 1、結論稽核（第一次嘗試「未接通」，修正後重跑「部分接通」）、各步驟耗時表、兩種求解器的讀數紀錄、測試設計 io_R01（測試編號 p911／p912）與 io_C02（p913）的設計檔與 gpufe 跑道紀錄。平台接線測試，不是任何設計的結論。 | 設計演化線 |
| `../biocage-evo/results/round2/chain_set_lines_prepared.txt` | 2026-12-23 判定鏈要讀第二輪集合之前必須加的 11 行集合清單（已備妥、**未套用**；等主線 stage-2 的結果稽核完、和第一批真正的運算一起套用）。 | 設計演化線 |
| `human_study/al_v2/evoio_dry/`, `human_study/al_v2/evoio_dry_tied/` | 2026-12-23 測試設計 io_R01 的試建輸入檔（摩擦與黏死預跑；未登記的集合，不能發射、不進 git）。只用來確認編譯網格過 R17 與發射關卡。 | 設計演化線 |
| `human_study/al_v2/dryrun_b10b/`, `human_study/al_v2/gap_1208/smoke_1211/accept_p061_b.log` | 2026-12-11 11:2x 執行程式改版（第 43 題）後重做的 p061 驗收：參數與模型檔與第一次驗收相同（13 個指紋欄位全同）。不發射。 |
| `human_study/al_v2/gap_1208/tied_1212/`, `human_study/al_v2/dryrun_tied_a/`, `human_study/al_v2/dryrun_tied_b/`, `human_study/al_v2/dryrun_tied_c/` | 2026-12-12 執行程式黏死篩選段（`build-tied`，第 43 題 U4）的驗收：重建 physio_v3/p062、physio_rot_split2/p062、physio_rot_split4/p036，全部逐位元相同；驗收設計檔 accept_*.json 與紀錄。另有試車 smoke_A 的黏死篩選：成功判準 `SMOKE_TIED_CRITERION.md`（起跑前寫）、跑道 `lane.sh`、跑道紀錄與完成標記。不是判定來源。 |
| `human_study/al_v2/smoke_tiedP/`, `human_study/al_v2/smoke_tiedS/` | 2026-12-12 試車設計 smoke_A（p901、p902）的黏死預跑與黏死拆窗運算（平台試車，不在任何判定清單）。 |
| `human_study/al_v2/pilot_muramp/`, `human_study/al_v2/pilot_murampr/`, `human_study/al_v2/pilot_murampS/`, `human_study/al_v2/pilot_murampSr/` | 2026-12-13 摩擦係數下降試驗 MURAMP（保持姿勢、係數由 0.3 降到 0.03，量起滑係數與方向）：插入集合與窗口集合；S = 慢一倍的速率對照。預先註冊 `../biocage-evo/results/method/fric/MURAMP_PREREGISTRATION.md`；跑道 `../biocage-evo/ops/muramp_lane.sh`；讀數 `../biocage-evo/ops/muramp_read.py` → `../biocage-evo/results/method/muramp/`。判定流程不讀。 |
| `../biocage-evo/ops/slipout_sheet.py`, `../biocage-evo/results/method/slipout/` | 2026-12-13 每個設計的滑脫總表（最少摩擦係數、決定動作、0.3 下的位移與方向、8 圈逐圈讀值、觀察標記、各層可計算性）；`forecast_holdout.json` 與 `SLIPSHEET_CONCLUSION_AUDIT.md` = 固定速率推算的留出檢查（撤回）。只整理既有讀值，不改判定。 |
| `../biocage-evo/ops/reread_tied_cache.py`, `../biocage-evo/results/method/reread_stage/` | 2026-12-13 待決第 34 題 (a)(c)：整段黏死快取比讀數程式舊就重讀（stage／status／install）；暫存區的新讀值。 |
| `../biocage-evo/ops/cyc8dt_summary.py`, `../biocage-evo/results/method/e10/cyc8dt/`, `../biocage-evo/results/method/e10/cyc8dt_summary.json`, `human_study/al_v2/gap_1208/closeout/cyc8dt_xplt_delete_manifest_1213.json` | 2026-12-13 CYC8DT（8 圈、窗口時間步 0.005）的讀值、彙整與刪檔清單；結論稽核 `../biocage-evo/results/method/e10/CYC8DT_CONCLUSION_AUDIT.md`（4 個中 2 個算完）。 |
| `human_study/al_v2/tied_cov_split/`, `human_study/al_v2/gap_1208/tiedcov_1213/`, `../biocage-evo/ops/tiedcov_lane.sh`, `../biocage-evo/ops/tiedcov_read.py`, `../biocage-evo/results/method/slipout/TIEDCOV_PREREGISTRATION.md` 、`../biocage-evo/results/method/slipout/tiedcov_summary.json`、`../biocage-evo/results/method/slipout/tiedcov_cost.json`、`../biocage-evo/results/method/slipout/TIEDCOV_CONCLUSION_AUDIT.md` | 2026-12-13 涵蓋運算 TIEDCOV（2026-12-14 判讀：不通過，42 個中 33 個六個方向都有讀值，門檻 34；讀值多半是下界）：55 個沒有所需摩擦係數的設計（多半被壓縮關擋住）加 p039、p121、p131，照原樣跑黏死拆窗一輪；不進判定流程，只給滑脫總表用 | 主線 |
| `../biocage-evo/results/method/fric/REL56_PREREGISTRATION.md`, `../biocage-evo/ops/rel56_lane.sh`, `../biocage-evo/ops/rel56_read.py`, `human_study/al_v2/pilot_rel56*`, `human_study/al_v2/pilot_rel56_lanes.log`, `human_study/al_v2/gap_1208/rel56_build_report.json` | 2026-12-14 REL56：待決第 56 題甲的量測，3 個一步放開設計 × 增量上限 0.05／0.0125／0.005；結果檔 results/method/fric/rel56_readout.json（跑完後產生） | 主線 |
| `../biocage-evo/ops/verdict_chain.sh`, `../biocage-evo/results/method/verdict_chain.log` | 2026-12-13 判定流程的固定順序（真實摩擦下的壓縮 → 彙整 → 所需摩擦係數表 → 一致性 → 觀測彙整） | 主線 |
| `tests/property/test_x9_compression_under_friction.py` | 2026-12-13 屬性測試：真實摩擦下壓縮守住是通過的必要條件（FE-800） | 主線 |
| `human_study/al_v2/gap_1208/evidence_local/backups_before_change/item34_1213/` | 2026-12-13 待決第 33、34 題套用前的備份：被換掉的 852 個讀值檔、判定流程的輸出、暫存試跑的預期結果、比對程式 compare_chain.py | 主線 |
| `human_study/al_v2/gap_1208/speed_1213/` | 2026-12-13 各集合各階段的運算成本（由起跑紀錄彙整） | 主線 |
| `tests/property/test_x8_tied_stage.py` | 黏死篩選段的屬性測試：組參數程式重現第一輪每個參數檔、沒有預跑就拒絕（含故意改成默默用估計值的對照）、第二輪黏死集合擋試車與舊編號、第二輪類別與第一輪相同。 |
| `human_study/al_v2/pilot_smokeG/`, `human_study/al_v2/pilot_smokeGrN/`, `human_study/al_v2/dryrun_b10/` | 2026-12-11 試車用集合：pilot_smokeG＝smoke_A 兩個高度的流程 G 插入；pilot_smokeGrN＝它的路線 E 全牛頓窗口（06:33 跑完，結果見 DECISIONS 2026-12-11 06:4x）；dryrun_b10＝執行程式重建 p061 的驗收結果（只建模、沒有發射）。待決第 43 題 |
| `../biocage-evo/results/method/obs01/*.src` | 觀測讀值快取的來源紀錄（2026-12-08）：每個快取標籤一行，寫產生它的窗口資料夾；來源不同就重讀。726 個既有標籤已用快取檔內的來源欄位或評估時間核對後補上 |
| `../biocage-evo/results/method/fric/item19_impact.json`, `../biocage-evo/results/method/fric/pipeline_item19.log` | 第 19 項（精準度帶寬 = 擴展不確定度 U）套用前後的逐項比對：判定與類別零變動、「邊界」標示 3 → 17 個設計；重跑紀錄 |
| `../biocage-evo/results/method/e09/push2_summary.json` | 整籠推出重試的彙整（43 個運算；只供排名） |
| `../biocage-evo/results/surrogate/validation_2026-12-07.json` | 快速估算器的驗證重跑（批次 e 之後的輸入表；h37 R23） |

## 6. 模擬資料夾（human_study/al_v2/）
命名：`pNNN` 是未跑的建置副本，`pNNN_gpuK`（或無後綴但有 case.log）才是跑過的；視窗在其下 `w_flexion/`、`w_extension/`。
| 資料夾 | 內容 |
|---|---|
| `human_study/al_v2/physio_fric3/` | 生產（1e-6 版）：70 個通過 tied 的設計，摩擦前屈＋後伸；PI 2026-11-05 第 8 項後為「偏低 12–26 %」的歷史依據 |
| `human_study/al_v2/physio_fric4/`, `human_study/al_v2/physio_fric4dt/` | 新生產參考：真實密度 1e-9、不漸放（fric4dt = 時間步 0.025 收斂對照）；先 5 設計收斂，再全量 |
| `human_study/al_v2/physio_fric/`, `human_study/al_v2/physio_fric2/` | 早期摩擦 run（六向） |
| `human_study/al_v2/physio_rot_split2/`…`split4/` | tied 篩選主力（分視窗） |
| `human_study/al_v2/numconv_dt/`, `numconv_hz01/`, `numconv_pen05/`, `numconv_pen20/` | 數值收斂（時間步、網格、罰則） |
| `human_study/al_v2/physio_degr010/`, `physio_degr020/`, `physio_degr050/` | 退化敏感度（E_soft ×0.1/0.2/0.5） |
| `human_study/al_v2/pilot_c3rampR9/` | pilot：真實密度 1e-9＋C3 漸放（p061 p062 p083 p120 p129） |
| `human_study/al_v2/pilot_c3ramp2/` | pilot：生產密度 1e-6＋漸放（p062 重現生產；其餘在 t 3.05 停） |
| `human_study/al_v2/pilot_rho9/` | pilot：真實密度、不漸放（p048 p061 p068 p062） |
| `human_study/al_v2/pilot_c3rampS/` | pilot：純靜態＋漸放（已放棄） |
| `human_study/al_v2/pilot_dynrel/`, `pilot_static/`, `pilot_c3ramp/`, `pilot_tie/`, `pilot_tie3/` | 早期 pilot |
| `human_study/al_v2/*_invalid*/`, `human_study/al_v2/cases_invalid/` | 作廢 run（保留供追溯） |
| `human_study/queue/` | job 檔（待跑在根目錄，執行中 `human_study/queue/running/`，完成 `human_study/queue/done/`，失敗 `human_study/queue/failed/`） |
| `human_study/verify_patch/`, `human_study/verify_patch3/` | FEBio 補丁回歸測試案（NUM-10，2026-10-21 基準） |
| `human_study/verify_patch_20261105/` | NUM-10 重跑（2026-11-03 重編執行檔）：fsu 六向＋C0-C7 前屈／後伸，與 10-21 基準比對 |

## 7. QA 系統
| 檔案 | 內容 |
|---|---|
| `human_study/qa/QA_SYSTEM.md` | 兩層 QA 設計說明 |
| `human_study/qa/QA_SPEC.json` | B 層登記表：每條決策 ↔ 程式位置 ↔ 狀態（符合／不符／未實作／實作時自選／PI待決） |
| `human_study/qa/audits/QA_AUDIT_2026-11-13.md` | 層 B 稽核 2026-11-13 04:1x–04:4x（DECISIONS 2026-11-11 14:44 至 2026-11-13 04:07）：5 條不符（fric_compare 勝出規則未看是否到達評估點、繼承後頂層殘留鎖死欄位、DIV-03／OBS-10／NUM-17 標籤數字過期）→ 04:5x 修正；登記表 242 條 | qa-auditor |
| `human_study/qa/audits/QA_AUDIT_2026-11-17.md` | 層 B 稽核 2026-11-17 04:1x（路線 E 重跑後狀態）：7 條不符（第一增量 0→1、流程 G／生產分項計數、ROM 窗口數、window_drive 欄、DIV-03 TIED 數字、NUM-13 退回部分、窗口數文字）→ 同日修正；新待決：PASS 類是否排除摩擦 fail | qa-auditor |
| `human_study/qa/audits/QA_AUDIT_2026-11-17b.md` | 第 B 層稽核（2026-11-18 02:03）：邊界灰區規則、p102／p149 完成、簽結 S7/S8/26(c)；5 不符（p093 灰區清單假句、p149 步數敘述、「唯一窗口」聲稱、標籤規則欄位、DIV-03 TIED 數字）| 2026-11-18 |
| `human_study/qa/audits/QA_AUDIT_2026-12-08.md`, `human_study/qa/audits/QA_AUDIT_2026-12-08b.md` | 第 B 層稽核 2026-12-08：02:09（11-22 以後的決策、第 19 項）與 04:48（PI「都依照建議」第 20–28 題的實作；19 條新登記，1 不符已修；複查段在文末） | 2026-12-08 |
| `human_study/qa/QA_STATUS.json`, `human_study/qa/QA_STATUS.md` | h37 最新結果（匯報前先看） |
| `human_study/qa/RETRACTED.json` | 已撤回的說法（出現在文件中即 FAIL） |
| `human_study/qa/audits/` | B 層稽核報告（`QA_AUDIT_2026-11-04.md`） |
| `human_study/qa/qa.log` | h37 daemon 日誌 |
| `tests/property/README.md`, `tests/property/run.py`, `tests/property/_harness.py`, `tests/property/conftest.py` | 修過的錯誤的屬性測試（PI 2026-12-07）：做法說明、執行程式（`python3 tests/property/run.py`；不要用 `python -m pytest`）、共用工具（不匯入、不修改正式程式，從原始碼取出函式執行；`assert_catches` 證明測試抓得到原錯誤） |
| `tests/property/ledger.py`, `human_study/qa/FIXED_ERRORS.json`, `human_study/qa/FIXED_ERRORS.md` | 修過的錯誤登記表（一列一個錯誤：來源、違反的通則、測試狀態）；`.json` 是原始檔，`.md` 由 `ledger.py render` 產生，不要手改 |
| `tests/property/test_v6_fric_flags.py` | 摩擦判定檔的旗標（FE-793，待決第 28(b) 題）：0.3 算不出來的窗口，0.35→0.3 的位移會碰到判定線時必須帶旗標 |
| `human_study/qa/property_tests.json` | 屬性測試最近一次完整執行的結果（h37 的 R24 讀它） |
| 代理設定檔 qa-auditor、qa-auditor-weak 與稽核技能 qa-audit（h52 的輸出；本機設定資料夾，不進版本控制） | B 層 agent（h52 產物；`-weak` 為 Sonnet 級變體）與 `/qa-audit` |
| 代理設定檔 pi-report、pi-report-weak（h52 的輸出；本機設定資料夾，不進版本控制） | 匯報 agent（h52 產物；先讀 QA 狀態、數字只引結果檔） |
| `human_study/agent_prompts/` | 代理設定原始檔：每個代理的 `core.md`（所有模型：最終目標＋必守規則）、`patch-weak.md`（較弱模型補丁）、`meta.json`；只改這裡 |
| `scripts/8_audit/h52_agent_prompts.py` | 由原始檔產生本機代理設定檔；`--check` 比對（h37 R18） |

## 8. FEBio
| 檔案 | 內容 |
|---|---|
| `febio_patches/` | 對 FEBio 4.13 的補丁 |
| `febio_cudss/` | cuDSS GPU 求解器整合 |
| `human_study/febio_rebuild_2026-11-03.log`, `human_study/febio_cmake_opts_2026-11-03.txt` | 最近一次重編 |

## 9. 暫存（session 結束可能消失；重要的要搬進 repo）
2026-11-04／05 工作階段的暫存區（本機 /tmp，可能已被清掉）：
`p062_control_eval.py`（p062 對照評估；數字已抄進 DECISIONS 11-05 02:55）、`qa_sim/`、`qa_verdict/`、`qa_labels/`（三份稽核原稿）、
`current_settings.backup_1415.json`、`platform_capabilities.backup_1450.json`（11-04 修改前備份）。

## 10. 記憶（主線的跨工作階段規則）
存在帳號家目錄的本機設定資料夾，不進版本控制。

## 2026-11-08 新增（重啟保持試算、FEBio 補丁 7）
| 檔案 | 內容 | 更新者 |
|---|---|---|
| `scripts/5_compute/h47_restart_pilot.py` | 重啟保持試算：從既有 t 3.5 存檔（pilot_holdA／holdE）重啟後伸窗口，用補丁版 FEBio 與環境變數切換摩擦修法（`restart_env`）；build 需 h14 重建與存檔 case.feb 逐位元相同並通過 h24 | 主線 |
| `scripts/5_compute/h48_fric5_batch.py`, `human_study/al_v2/physio_fric5/` | 決定 1 重算：physio_fric3 有 t 3.5 存檔的 run 以 h47 重建為 `physio_fric5/pNNN`（裸名，案例目錄即 run 目錄，無 `_gpuK` 後綴；`pNNN_params.json` 在旁），兩個窗口以黏著記憶律重啟；`run_<window>.out`、`launch_<window>.json`、`resources_<window>.json`、`stderr_<window>.log` 為每窗紀錄（2026-11-09） | 主線 |
| `human_study/al_v2/pilot_relE/` | 議題二試算：release_all_dofs（釋放步把 C3 固定端六個反力一起 ramp 到零）+ physio_static_until_windows（跟隨力步靜態、窗口動態），黏著記憶律；p068、p129（原本在 t 3.05 死）、p062、p094（存活者，等價性對照）（2026-11-09） | 主線 |
| `human_study/al_v2/pilot_fric5ctl/` | 議題一對照診斷：fric5 批次 9 個 solver error（軟籠面元素負 Jacobian）的同窗口對照，與 physio_fric5 完全相同但 `BIOCAGE_STICK_MEMORY=0`（舊摩擦律 + 窗口 min_residual 1e-4），由 h47 自 fric3 存檔重建；p142 前屈先跑（DECISIONS 2026-11-09 18:10） |
| `human_study/al_v2/pilot_relF/` | 議題二流程 F 試算：流程 E + `follower_in_release [2.0, 2.5]`（釋放儲存力矩前先把 100 N 跟隨壓力加滿，C3 在受壓下被釋放）；p068 先跑（DECISIONS 2026-11-09 18:35） |
| `human_study/al_v2/pilot_relE2/` | 議題二流程 E + 主 deck `min_residual 1e-4`（靜態跟隨力步的靜止位移判準陷阱；DECISIONS 2026-11-09 19:10）；p062 先跑 |
| `human_study/al_v2/pilot_relE3/` | 議題二流程 E′：只改釋放步（release_all_dofs，力矩靜態 ramp 到零）＋主 deck min_residual；跟隨力步維持正式 run 的動態，窗口自動態狀態重啟（E2 的窗口在靜態→動態切換時 R0 1.8e4 發散；DECISIONS 2026-11-09 19:35） |
| `human_study/al_v2/pilot_relF2/` | 議題二流程 F‴：E′（靜態釋放力矩、動態跟隨力步）＋ `follower_in_release [2.0, 2.5]`（釋放時同步加壓，避免 C3 在零負載下擺動 −4…−7°）；p129、p068 先跑（DECISIONS 2026-11-09 21:10） |
| `human_study/al_v2/pilot_relG/` | 議題二流程 G：F‴ ＋ `all_dynamic`（從 t 0 全程動態，不再有靜態→動態切換；切換在 100 N 下會殺掉 d 1.5 radial 設計）；p068、p094 先跑（DECISIONS 2026-11-09 22:10） |
| `scripts/5_compute/h51_relG_fallback.py`, `human_study/al_v2/physio_relG_pl/` | 流程 G 窗口的舊法則替代讀值（PI 2026-11-10 第 1 項延伸到流程 G）：黏著記憶律下在評估點前中止就反轉（軟面鎖死）的 physio_relG 窗口，從同一個 t 3.5 存檔用舊法則（`BIOCAGE_STICK_MEMORY=0`）以 h47 重跑；只作為替代來源（fric_compare `FALLBACK_SRC`、h37 R17），`+pNNN:window` 為對照窗口（量測流程 G 存檔上的法則差異）；`run_batch.log` 為驅動程式紀錄 | 主線；2026-11-11：撤銷「第一增量否決」（複本 p050/p068/p084/p127 證明那是跨次執行的數值變異）、流程 G 替代餘量改用 0.0581 mm（max 規則）、日誌加印 FEBio normal、通用模式 H51_DST/H51_KEYS |
| `../biocage-evo/ops/relG_drive.py`, `../biocage-evo/ops/relG_drive_tuning.json`, `human_study/al_v2/physio_relG/drive.log` | physio_relG 批次第二驅動程式（工頭 2026-11-10 14:55）：每 60 s 一輪，最多 5 個 run × 6 核（32 核配額），GPU 4/1/3/2，中斷的 run 目錄在原 GPU 續跑；結束標記 RELG DRIVE DONE | 主線 |
| `../biocage-evo/ops/law_shift.py`, `../biocage-evo/results/method/fric/relG_law_shift.json` | 兩種摩擦律在同一存檔上的讀值差異產生器：fric3→fric5（替代讀值餘量 abs_p90 0.0431 mm 的來源；percentile 取觀測值）與 relG_pl→relG（流程 G 存檔上的轉移檢查） | 主線 |
| `../biocage-evo/ops/replicate_agreement.py`, `../biocage-evo/results/method/fric/replicate_agreement.json` | 複本一致性檢查（PI 2026-11-11 決定 4 的平台面驗收）：同模型（模型檔雜湊分組）的設計在指定窗口集（預設路線 E 的 physio_fric5r／physio_relGr）讀值差距；判準 = 同評估點且差 ≤ 0.005 mm（驗證試跑看到的讀值雜訊），超過者為 [數值] 項目而非設計結果 | 主線 |
| `../biocage-evo/ops/newton_confirm.py`, `../biocage-evo/results/method/fric/newton_confirm.json`, `human_study/al_v2/pilot_mu03/drive_newton_confirm.sh`, `human_study/al_v2/pilot_mu03/fill_newton_e.sh` | 全牛頓法確認（PI 2026-11-22 第 12 項）：5 個已通過設計從同一存檔以擬牛頓法與全牛頓法各算一次，判定點讀值比對（10/10 ≤ 0.0009 mm，判準 0.005 mm）；fill_newton_e.sh＝批次 e 中擬牛頓法沒算到判定點的窗口以全牛頓法補算（pilot_mu03rN／pilot_mu03GrN，紀錄 fill_N_G.log） |
| `human_study/al_v2/pilot_relGdt0/`, `human_study/al_v2/pilot_relGdt0/run_batch.log` | 試跑類別 pilot_relGdt0（2026-11-11 00:08）：流程 G 檔點以黏著記憶律重啟、窗口第一個增量步長 0.005（h30 鍵 window_dt0；dtmax 0.05 與結束時間不變），對象 = 兩種摩擦律都在第一增量中止的 12 個窗口 + 2 個對照（p068 前屈、p039 後伸）；由 h51 通用模式驅動（H51_DST=pilot_relGdt0 H51_KEYS=window_dt0=0.005），結果在各 pNNN/resources*.json 與 w_*/case.log |
| `human_study/al_v2/pilot_relGnull/`, `human_study/al_v2/pilot_relGnull/run_batch.log` | 試跑類別 pilot_relGnull（2026-11-11 00:2x）「空重啟」：流程 G 檔點以黏著記憶律重啟、旋轉驅動為零（窗口專用鍵 window_null（h30：重啟檔的 prescribe 值設 0、0.2 s 窗口 4 步；physio_hold 會改主模型檔，h47 擋下）），跟隨壓力照常；若 p050/p084/p109/p127 仍在第一增量發散而 p068 不會，根因在重啟再平衡而非驅動；對象 = 4 個第一增量失敗窗口 + p048 前屈 + 對照 p068 前屈；h51 通用模式 H51_DST=pilot_relGnull | 主線 |
| `human_study/al_v2/pilot_relGnull2/`, `human_study/al_v2/pilot_relGnull2/run_batch.log` | 試跑類別 pilot_relGnull2（2026-11-11 00:5x）「無關節重啟」：window_null = nojoint，重啟步不宣告剛性關節驅動（只保留跟隨壓力、0.2 s 窗口）；pilot_relGnull（關節在、驅動 0）六個窗口含對照 p068 全部第一增量中止，此變體切分「關節接上」與「存檔重載」兩個假說；對象 p050 前屈、p068 前屈、p084 後伸 | 主線 |
| `human_study/al_v2/pilot_relGdrv/`, `human_study/al_v2/pilot_relGdrv/run_batch.log` | 試跑類別 pilot_relGdrv（2026-11-11 01:0x）「驅動從目前轉角起算」：window_drive = from_state；h47 build 讀來源插入段 C3pot.txt 的 thy(3.5)，呼叫 `h30 offset` 在各 w_*/restart.feb 重新定義驅動曲線（值×曲線 = thy + 振幅×爬坡），case.feb 不動；provenance 在 pNNN/window_drive.json 與 w_*/window_drive.json。對象 p050/p068/p048 前屈、p084/p039 後伸（p039/p068 為有讀值的對照） | 主線 |
| `human_study/al_v2/pilot_relGpen/`, `human_study/al_v2/pilot_relGpen/run_batch.log` | 試跑類別 pilot_relGpen（2026-11-11 01:2x）「關節改罰函數」：window_joint = {laugon 0, penalty 1e6}，重啟步的剛性關節驅動由 Lagrange 乘子（laugon 2，正式設定）改為罰函數，其他不變；測試第一增量的衝擊是否來自乘子鞍點方程（偏移驅動曲線的 pilot_relGdrv 對第一次迭代範數完全沒影響）。對象 p050 前屈、p068 前屈、p084 後伸 | 主線 |
| `human_study/al_v2/pilot_relGfix/`, `human_study/al_v2/pilot_relGfixA/`（各含 run_batch.log） | 試跑類別 pilot_relGfix（2026-11-11 01:2x）= 兩個修正合併：關節罰函數（window_joint laugon 0、penalty 1e6）＋驅動從目前轉角起算（window_drive from_state）；pilot_relGfixA 同但關節用增廣拉格朗日（laugon 1、penalty 1e6、tolerance 0.01）。依據：Lagrange 乘子版（正式 laugon 2）第一次迭代的解與驅動值無關（鞍點方程在 GPU 直接解法下給出垃圾步，位移範數 1e6），罰函數版第一次迭代殘差 1e9 = 接上瞬間 0.0202 rad 的拉回 × 1e6。對象 p050 前屈、p068 前屈、p084 後伸（fix 另加 p039 後伸對照） | 主線 |
| `human_study/al_v2/pilot_relGlc/`（含 run_batch.log） | 診斷試跑 pilot_relGlc（2026-11-11 01:3x）：無關節重啟 ＋ 在重啟檔重新定義跟隨壓力曲線 lc 21 為 0（鍵 window_lc_redefine）；若 C3pot.txt 的 Fz 由 −100 N 變 0，表示 FEBio 重啟檔的 LoadData 重新定義有效（pilot_relGdrv／relGfix 的偏移曲線第一次迭代完全沒變，疑似未被採用；LoadData 現改放在 Step 之前） | 主線 |
| `human_study/al_v2/pilot_relGrel/`（含 run_batch.log、pNNN/w_*/window_drive.json） | 試跑類別 pilot_relGrel（2026-11-11 01:4x，路線 E）：窗口驅動改為 C3 pot 剛體的「相對」指定轉角（FEBio 2.5 格式 `<rigid_body><prescribed bc="Ry" lc=22/23 type="relative">`，啟動時以當下轉角為參考），不再用通用剛性關節（Lagrange 乘子、相對 t=0 絕對角）；曲線與振幅不變；force/moment 讀值仍由 C3pot.txt。對象 p050/p068 前屈、p084/p039 後伸 | 主線 |
| `human_study/al_v2/pilot_fric5rel/`（含 run_batch.log） | 路線 E 驗證試跑（PI 2026-11-11 決定 1a）：正式插入設計的檔點（physio_fric3 插入段 dump）以黏著記憶律＋C3 剛體相對指定轉角重啟（類別 = physio_fric5 + window_drive_mode rigid_relative；h51 以 H51_SRC=physio_fric3 建案）；對象 p002 兩向、p036 前屈、p100 後伸、p026 兩向；與 pilot_relGrel（流程 G 設計 p039/p068/p048/p109/p084）合計 8 設計 13 窗口，讀值與現行判定比較後決定正式化與 142 窗口重跑 | 主線 |
| `human_study/al_v2/physio_fric5r/`, `human_study/al_v2/physio_relGr/`（各含 run_batch.log、pNNN/w_*/window_drive.json） | 正式集（PI 2026-11-11 決定 1a，路線 E，2026-11-13 啟動）：全部生理窗口以「C3 剛體相對指定轉角」驅動重跑——physio_fric5r = 43 個正式插入設計（檔點 physio_fric3 插入段 dump；類別 = physio_fric5 + window_drive_mode rigid_relative），physio_relGr = 27 個流程 G 設計（檔點 physio_relG；類別 = physio_relG + window_drive_mode）；共 140 個窗口，h51 通用模式驅動（H51_SRC/H51_DST/H51_KEYS）；fric_compare／e07 最高優先集，h37 R19 守門；路線 E 算不出的窗口由關節驅動結果（標 window_drive 絕對關節／拉回）接手 | 主線 |
| `human_study/al_v2/physio_relG/gpu5_incident_20261110_p061_stderr.log` | 2026-11-10 14:36 GPU 5 被其他使用者佔滿（39.7/40 GB）、cuDSS status 4 立即失敗的證據；23 個 `_gpu5` 無效目錄已刪 | 主線 |
| `../biocage-evo/ops/mu_req_field.py`, `../biocage-evo/results/method/mu_req_field.json`, `../biocage-evo/results/method/mu_req_field.csv` | mu_req 場：每個設計的超參數 → 六個窗口的 mu_req（tied 篩選 mu_squeeze）、governing window、over_max／lower_bound／computable 旗標、摩擦檢查結果；ML 演化 agent 的訓練表（PI 2026-11-09） | 主線 |
| `../biocage-evo/results/method/mu_req_vs_fric5.json` | （另有同名 .csv）mu_req 捷徑（tied）對 physio_fric5 金標準的一致性（43 設計）：等級相關、線性對應殘差、0.5 mm 門檻對應的 mu_req；PI 待決第 3 項（容差）資料（DECISIONS 2026-11-09 18:18、18:26） |
| `../biocage-evo/results/method/fric/e07_fric3_vs_fric5_shear.json` | 同設計同窗口 ROM 時點軟側 p99 介面剪力，fric3 vs fric5（71 對；法則效應中位 +6 %） |
| `../biocage-evo/results/method/fric/fric3_to_fric5_shift.json` | 同設計同窗口讀值位移 fric3 → fric5（74 窗口；後伸 ROM 後方、前屈 1.5 N·m）；中位 0.011、p90 0.043、最大 0.200 mm（DECISIONS 2026-11-09 18:26） |
| `scripts/8_audit/h49_insertion_equiv.py` | 議題二等價性：兩個 run 在 t 3.5 的 cage 相對 C4 位置、C3 pot 姿態與反力比較（`h49 <A> <B>`） |
| `human_study/al_v2/pilot_holdH/`, `human_study/al_v2/pilot_holdHf/` | 重啟保持試算案例（H：粗步，holdA 存檔；Hf：細步，holdE 存檔）；`launch_wave*.sh`、`wave*.log` 為各波啟動紀錄（wave 5/6：flexion 窗口，輸出為 `*_flexion.json`、`done_flexion`）；失敗波的輸出在各案例 `_wave*_fail/` | 主線 |
| `human_study/al_v2/pilot_holdR/` | 路線 E（相對驅動）之下的保持段漂移試算（holdA 存檔、黏著記憶、window_min_residual、window_drive_mode rigid_relative；p062／p139 兩方向）；`launch_wave1.sh`、`wave1.log`；讀取器 biocage-evo/gpufe/verify/v17g_hold_restart.py | 2026-11-18 NUM-13 補證據 |
| `human_study/al_v2/pilot_holdRh/` | 同 pilot_holdR 但保持段步長減半（window_dt 0.025）：NUM-13 第 2 款（步長／半步長差 ≤ 0.005 mm）在路線 E 之下的證據；`launch_wave1.sh`、`wave1.log` | 2026-11-18 |
| `human_study/al_v2/pilot_holdQ/`, `human_study/al_v2/pilot_holdQR/` | 真正半步長保持插入模型（保持段 dtmax 0.025，holdE 式曲線；生產二進位、關節窗口＝生產律半步對照）與其 t 3.5 存檔的路線 E 黏著記憶重啟（QR）：NUM-13 第 2 款在路線 E 之下的證據；Q：`launch.sh`、`launch.log`；QR：`launch_wave1.sh`、`wave1.log` | 2026-11-18 |
| `human_study/al_v2/pilot_rep3/` | C2 選項乙：兩組不一致複本（p093／p145 後伸、p051／p075 前屈）的第三次計算，設定同 physio_fric5r；`launch_wave1.sh`、`wave1.log` | 2026-11-18 |
| `human_study/al_v2/pilot_rep3G/` | 全牛頓法（restart Control max_ups 0）試跑：兩個算不出的摩擦窗口 p048 後伸、p115 前屈（流程 G 存檔、physio_relGr 設定）；`launch_fullnewton.sh`、`fullnewton.log` | 2026-11-18 |
| `febio_patches/febio-4.13-biocage-patch6-stick-memory.patch` | 補丁 6+7：黏著記憶／回映；`stick_memory` 改由環境變數 `BIOCAGE_STICK_MEMORY` 開啟（參數數量與正式版一致，存檔可互讀）、`BIOCAGE_CAGE_LAUGON` 增廣拉格朗日；凍結狀態不再換接觸元素；輪廓含錨點元素 | 主線 |
| `../biocage-evo/gpufe/verify/v17g_hold_restart.py`, `../biocage-evo/results/gpufe_verify/v2/v17g_hold_restart.json` | 重啟保持試算的讀數腳本與結果（對照、增廣拉格朗日、黏著記憶；起終點差與 t 3.95–4.4 線性趨勢、振幅、升降步數） | 主線 |
| `../biocage-evo/gpufe/verify/v17h_block_slip_onset.py`, `../biocage-evo/results/gpufe_verify/v2/v17h_block_slip_onset.json` | 區塊滑移起始測試：位移驅動平板，摩擦力平台／庫倫極限，生產 vs 黏著記憶、兩種步長（2026-11-08） | 主線 |
| `../biocage-evo/ops/restart_daemon.sh` | 重啟 evo daemon（含 foreman 閒置暫停，PI 2026-11-07 決定 6a） | 主線 |
| `human_study/TIERS_AND_SPEED_2026-12-14.md` | 2026-12-14 篩選層／精算層與速度：瓶頸是 CPU 配額；每個運算 2 執行緒約 3 倍吞吐；執行緒數改變會改變加總順序（結果不逐位元相同）；各集合成本表與同一存檔的執行緒基準 | 主線 |
| `human_study/al_v2/gap_1208/speed_1213/bench_copies/`, `core_bench.sh`, `core_bench_p000_gpu5_flexion.txt` | 上述執行緒基準（同一重啟存檔，6／4／2／1 執行緒各跑一次）的副本、腳本與結果 | 主線 |
| `../biocage-evo/results/method/e10/CYC8DTR_PREREGISTRATION.md`, `../biocage-evo/ops/cyc8dtr_lane.sh`, `../biocage-evo/ops/cyc8dtr_read.py`, `../biocage-evo/results/method/e10/cyc8dtr/`（讀值 cyc8dtr.json 跑完才寫，與本資料夾同層） | F14：p094 八循環小步長的同輸入重做（FE-803：只有重做確認，p094 才能從待定回到通過）。預先註冊（含 15:4x 判讀前修正）、執行 lane、讀數程式、讀值 | 主線 |
| `human_study/al_v2/pilot_cyc8m03rNdt/p094r1` | 上述重做的算例（與 p094 輸入逐位元相同；集合是指向 NAS 的符號連結） | 主線 |
| `../biocage-evo/results/method/fric/NUMSTAB_PREREGISTRATION.md`, `../biocage-evo/ops/numstab.py`, `../biocage-evo/ops/numstab_lane.sh`, `../biocage-evo/results/method/fric/numstab/` | F12：通過設計 p036、p110 的數值穩定重做（窗口＋八循環，另一個執行緒數）。依 PI 2026-12-14 規則：通過的設計要確認數值穩定與正確 | 主線 |
| `human_study/al_v2/pilot_numstab_r/`, `human_study/al_v2/pilot_numstab_c/` | 上述重做的窗口集合與循環集合 | 主線 |
| `../biocage-evo/results/method/fric/TIE5357_PREREGISTRATION.md`, `TIE5357_CONCLUSION_AUDIT.md`, `tie5357_readout.json`, `tie5357/`, `../biocage-evo/ops/tie5357.py`, `../biocage-evo/ops/tie5357_lane.sh` | 待決第 53、57 題的黏死測試：預先註冊、讀值、結論稽核 | 主線 |
| `../biocage-evo/results/method/split/div04_noncomputable_bias_20261214.json`, `../biocage-evo/ops/div04_bias.py` | DIV-04 算不出的偏差重算（FE-803 之後：待定 12／149） | 主線 |
| `../biocage-evo/gpufe/verify/v12_stick_hold.py`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_V12_PREREGISTRATION.md`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_V12_CONCLUSION_AUDIT.md`, `../biocage-evo/results/gpufe_verify/v2/v12_reg_readout.json` | 計畫 V12（定力拉住時黏著不漂移）的程式、註冊（2026-12-14 18:35）、結論稽核與讀出檔：預設設定在軟塊 0.9 倍摩擦極限漂 0.047 到 0.115 mm，不通過；打開 `friction_anchor='return_map'`（預設關）四格都過。要不要改預設：待決第 63 題 | 主線 |
| `../biocage-evo/gpufe/verify/v15_frame_energy.py`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_V15_PREREGISTRATION.md`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_V15_CONCLUSION_AUDIT.md`, `../biocage-evo/results/gpufe_verify/v2/v15_reg_readout.json` | 計畫 V15（摩擦接觸的座標不變與能量帳）的程式、註冊（2026-12-14 19:55）、結論稽核與讀出檔：通過（出廠預設）；能量兩項離門檻不到 3 倍 | 主線 |
| `../biocage-evo/gpufe/verify/v16_anchor_rule.py`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_V16_PREREGISTRATION.md`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_V16_CONCLUSION_AUDIT.md`, `../biocage-evo/results/gpufe_verify/v2/v16_reg_readout.json` | 計畫 V16（gpufe 與 FEBio 的摩擦差異能否用黏著點規則解釋）的程式、註冊、結論稽核與讀出檔：不通過（三個算例 0.32 %、0.31 %、1.05 %，門檻 1 %）；考法偏離見待決第 65 題 | 主線 |
| `../biocage-evo/gpufe/verify/vrm_candidate.py`, `../biocage-evo/gpufe/verify/vrm_summary.py`, `../biocage-evo/results/gpufe_verify/v2/vrm_candidate_dev_summary.json`, `../biocage-evo/results/gpufe_verify/v2/dev_rm_gates/` | 待決第 63 題第一步的工具與彙整（開發，不算判定）：把 `friction_anchor='return_map'` 當成預設重考已通過的項目；出廠預設沒有改 | 主線 |
| `../biocage-evo/gpufe/verify/v16_stickmem_hold_facts.py`, `../biocage-evo/results/gpufe_verify/v2/v16_facts_hold_stickmem.json` | 有黏著記憶的 FEBio 版本在 V12 方塊算例上的事實（不算判定）：0.5 倍極限不漂；0.9 倍的 12 個運算停在 t 0.5（Max nr of reformations reached） | 主線 |
| `../FEBio_all_on_GPU/` (public repo, remote astcgt/FEBio_all_on_GPU), `../biocage-evo/publish/febio_all_on_gpu/export.py`, `../biocage-evo/publish/febio_all_on_gpu/compare_gates.py`, `../biocage-evo/publish/febio_all_on_gpu/static/`, `../biocage-evo/publish/febio_all_on_gpu/translations/` | gpufe 的公開 repo（求解器＋檢查＋驗證流程）；由 export.py 從 evo 已 commit 的版本產生；EXPORT_MANIFEST.json 列出每處改動與沒放的檔案；translations/ 是中文紀錄的完整英文翻譯（附來源雜湊，過期就匯出失敗）；待決第 67 題（已決定） | 主線 |
| `../biocage-evo/ops/muroot.py`, `ops/muroot_kin.py` | MUROOT root-cause read (per-face demand, onset mode, rigid-fit share; mode re-measured against the bone surfaces) | 2026-12-14 |
| `../biocage-evo/results/method/fric/MUROOT_PREREGISTRATION.md`, `MUROOT_CONCLUSION_AUDIT.md`, `muroot.json`, `muroot_kin.json` | MUROOT pre-registration, audit (撤回 of the within-face guess) and results | 2026-12-14 |
| `../biocage-evo/ops/slipvec.py` | SLIPVEC / SLIPVEC2: contact-output slip profile (utilisation, slipping and contact area per face) | 2026-12-14 |
| `../biocage-evo/results/method/fric/SLIPVEC_PREREGISTRATION.md`, `SLIPVEC_CONCLUSION_AUDIT.md`, `slipvec.json` | SLIPVEC (void: gate) | 2026-12-14 |
| `../biocage-evo/results/method/fric/SLIPVEC2_PREREGISTRATION.md`, `SLIPVEC2_CONCLUSION_AUDIT.md`, `slipvec2.json` | SLIPVEC2 (不通過) and the slip-profile fill read by `ops/slipout_sheet.py` | 2026-12-14 |
| `../biocage-evo/ops/muramp_rule.py`, `results/method/muramp/` | MURAMP rule application and per-window read-outs | 2026-12-14 |
| `../biocage-evo/gpufe/verify/v05c_taylor_normals.py`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_V5_PREREGISTRATION.md`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_V5_CONCLUSION_AUDIT.md`, `../biocage-evo/results/gpufe_verify/v2/v05c_reg_readout.json`, `v05c_regsym_readout.json` | gpufe V5 (tangent): Taylor test with held vertex normals, registered 2026-12-22 (無法判定) | 2026-12-22 |
| `../biocage-evo/gpufe/verify/v05d_tangent_ad.py`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_V5D_PREREGISTRATION.md`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_V5D_CONCLUSION_AUDIT.md`, `../biocage-evo/results/gpufe_verify/v2/v05d_reg_readout.json`, `v05d_regsym_readout.json` | gpufe V5 (tangent): step-free check, registered 2026-12-22 (void: method gate); pending item 73 | 2026-12-22 |
| `../biocage-evo/gpufe/verify/v01b_echo_check.py`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_V1B_PREREGISTRATION.md`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_V1B_CONCLUSION_AUDIT.md`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_V1B_decks.list`, `../biocage-evo/results/gpufe_verify/v2/v01b_echo_reg.json` | gpufe V1: echo check of the reader against the FEBio log, registered 2026-12-22 (通過, 110 hold-out folders) | 2026-12-22 |
| `../biocage-evo/gpufe/verify/v01c_auto_penalty_error.py`, `../biocage-evo/results/gpufe_verify/v2/v01c_auto_penalty_error.json` | gpufe V1: test of the auto-penalty error path (facet without an owning element) | 2026-12-22 |
| `../biocage-evo/gpufe/verify/v01d_stage_switch.py`, `../biocage-evo/gpufe/verify/v01f_mesh_plot.py`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_V1D_PREREGISTRATION.md`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_V1D_CONCLUSION_AUDIT.md`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_V1D_decks.list`, `../biocage-evo/results/gpufe_verify/v2/v01d_stage_switch_reg.json`, `../biocage-evo/results/gpufe_verify/v2/v01_reader_audit_v1d_reg.json`, `../biocage-evo/results/gpufe_verify/v2/v01f_mesh_plot_reg.json` | gpufe V1, registration GPUFE_V1D (passed): stage-switch check, tag audit and mesh against the FEBio plot file on hold-out inputs | 2026-12-22 |
| `../biocage-evo/gpufe/verify/v01e_step_load_error.py`, `../biocage-evo/results/gpufe_verify/v2/v01e_step_load_error.json` | gpufe V1: test of two error paths (surface load inside a step; rigid degree of freedom fixed after it moved) | 2026-12-22 |
| `../biocage-evo/gpufe/verify/v06c_cycle_unit.py`, `../biocage-evo/results/gpufe_verify/v2/v06c_cycle_unit.json`, `../biocage-evo/results/gpufe_verify/v2/v06_meas2_dev_D.json`, `../biocage-evo/results/gpufe_verify/v2/v20_window_dev_v6c_tight3_p014.json` | gpufe V6 development (no verdict): unit test of the cycle rule, gates and full run at tolerances / 10; the other run reports are listed in the V6 row of VERIFICATION.md | 2026-12-22 |
| `../biocage-evo/gpufe/verify/v06d_release_separation.py`, `../biocage-evo/results/gpufe_verify/v2/v06d_release_separation_dev_p014.json`, `../biocage-evo/results/gpufe_verify/v2/v20_window_dev_v6c_fine_p014.json` | gpufe V6 development: release step, tolerance effect and increment effect on the slip separated (no verdict) | 2026-12-22 |
| `../biocage-evo/gpufe/verify/v05e_tangent_gate.py`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_V5E_PREREGISTRATION.md` | gpufe V5, third registration: tangent against the derivative of the residual, instrument checks as a gate inside the program | 2026-12-22 |
| `../biocage-evo/publish/scan_private.sh` | Scan before a push of the evo repository (gate = what the unpushed commits add; one fixed exemption for the working-directory folder name, PI item 74) | 2026-12-22 |
| `../biocage-evo/results/gpufe_verify/v2/GPUFE_V5E_CONCLUSION_AUDIT.md`, `../biocage-evo/results/gpufe_verify/v2/v05e_reg_readout.json`, `../biocage-evo/results/gpufe_verify/v2/v05e_regsym_readout.json` | gpufe V5, third registration: audit and read-outs (no verdict: the tied design was not reached) | 2026-12-23 |
| `../biocage-evo/results/gpufe_verify/v2/GPUFE_V5F_PREREGISTRATION.md`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_V5F_CONCLUSION_AUDIT.md`, `../biocage-evo/results/gpufe_verify/v2/v05f_reg_readout.json`, `../biocage-evo/results/gpufe_verify/v2/v05d_dev_regress_p007.json` | gpufe V5, fourth registration (three more tied designs, none reached; no verdict) and the regression check on p007 | 2026-12-23 |
| `../biocage-evo/results/method/e10/CYC8G3_PREREGISTRATION.md`, `../biocage-evo/ops/cyc8g3_start.sh`, `../biocage-evo/results/method/split/window_replacements.json` | 2026-12-23 p131 的 8 圈（CYC8G3，待決第 72 題甲）：預先註冊（含執行紀錄：run B 先啟動）、發射程式（挑沒人用的卡、向共用排程器登記佔位）、黏死窗口替換檔（上線版） |
| `../biocage-evo/gpufe/verify/v06e_stall_probe.py`, `../biocage-evo/gpufe/verify/v06f_anchor_probe.py`, `../biocage-evo/gpufe/verify/v06g_anchor_law_hook.py`, `../biocage-evo/gpufe/verify/v06h_anchor_equal.py`, `../biocage-evo/results/gpufe_verify/v2/v06e_stall_probe_log1.json`, `../biocage-evo/results/gpufe_verify/v2/v06f_anchor_probe_e25_tiny.json`, `../biocage-evo/results/gpufe_verify/v2/v06h_anchor_equal_dev_p014.json` | gpufe V6 (item 76), development: stall log of the release step, residual at the increment start under five anchor rules, the development hook of the rule with the normal of the force law, and the check that the solver option equals the hook | 2026-12-23 |
| `../biocage-evo/gpufe/verify/v12b_law_flat.py`, `../biocage-evo/gpufe/verify/v16b_law_flat.py`, `../biocage-evo/results/gpufe_verify/v2/v12b_dev_E10_r09.json`, `../biocage-evo/results/gpufe_verify/v2/v16b_dev_a.json` | gpufe option `friction_anchor='return_map_law'` on flat master surfaces (V12 block decks, V16 sliding decks), development; also the repeat check of the two old anchor rules | 2026-12-23 |
| `../biocage-evo/results/gpufe_verify/v2/v06d_release_separation_dev_E_p014.json`, `../biocage-evo/results/gpufe_verify/v2/v20_window_dev_v6h_fine_p014.json`, `../biocage-evo/results/gpufe_verify/v2/v20_window_dev_v6g_law_fine_p014.json` | gpufe V6 (item 76), candidate E (stop rule C + new anchor option) on p014, development: release-step separation and full runs | 2026-12-23 |
| `../biocage-evo/gpufe/verify/v02a_state_forces.py`, `../biocage-evo/gpufe/verify/v02a_read.py`, `../biocage-evo/gpufe/verify/v02a_lane.sh`, `../biocage-evo/results/gpufe_verify/v2/v02a_dev_p014_all.json`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_V2A_PREREGISTRATION.md` | gpufe V2a (item 77): element stress of gpufe on FEBio's own state (12-digit log records), program, read-out (the only judge), lane, development report, pre-registration | 2026-12-23 |
| `../biocage-evo/results/gpufe_verify/v2/GPUFE_V2A_CONCLUSION_AUDIT.md`, `../biocage-evo/results/gpufe_verify/v2/v02a_reg_readout.json`, `../biocage-evo/results/gpufe_verify/v2/v02a_reg_p066.json`, `../biocage-evo/results/gpufe_verify/v2/v02a_reg_p146.json` | gpufe V2a registered result (passed with a proviso: element stress only): conclusion audit, read-out, the two design reports | 2026-12-23 |
| `../biocage-evo/results/gpufe_verify/v2/GPUFE_V6W_PREREGISTRATION.md`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_V6W_CONCLUSION_AUDIT.md`, `../biocage-evo/results/gpufe_verify/v2/v06w_window_read_v6w_reg.json`, `../biocage-evo/gpufe/verify/v06w_window_read.py`, `../biocage-evo/gpufe/verify/v06_block_lane.sh` | gpufe V6 windows, registered (pending item 83 step 1): tolerance ladder on a fixed list of increments, p014; verdict cannot be judged (the list could not be held); lane script and read-out program | 2026-12-23 |
| `../biocage-evo/results/gpufe_verify/v2/GPUFE_V6R_PREREGISTRATION.md`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_V6R_CONCLUSION_AUDIT.md`, `../biocage-evo/results/gpufe_verify/v2/v06r_release_read_v6r_reg.json`, `../biocage-evo/gpufe/verify/v06r_release_read.py` | gpufe V6 release step, registered (pending item 83 step 3): stop rule E on three designs gpufe had not computed; verdict not passed (increment effect 22 to 58 times the bound, made in the first increment); read-out program | 2026-12-23 |
| `../biocage-evo/results/gpufe_verify/v2/GPUFE_HEADROOM_PREREGISTRATION.md`, `../biocage-evo/results/gpufe_verify/v2/GPUFE_HEADROOM_CONCLUSION_AUDIT.md`, `../biocage-evo/results/gpufe_verify/v2/v06i_headroom_read_headroom_reg.json`, `../biocage-evo/gpufe/verify/v06i_headroom_read.py` | gpufe, pending item 81 (2), registered: iterations saved with stop rule E when the first iterate of an increment is the accepted state (first dynamic step of p014, two repeats: 1.236 and 1.592, rule 2); verdict not passed by the written rule, but this start is not the upper limit (a start at 90 % does better), so the true limit was not measured; read-out program | 2026-12-23 |
| `../biocage-evo/results/gpufe_verify/v2/v06j_first_increment_dev.json`, `../biocage-evo/gpufe/verify/v06j_first_increment_read.py`, `../biocage-evo/gpufe/verify/refine_check.py`, `../biocage-evo/publish/febio_all_on_gpu/static/harness/WORKFLOW.md`, `human_study/qa/audits/QA_AUDIT_2026-12-24_gpufe_closing.md` | gpufe closing of 2026-12-24 (pending items 92 and 93, option A, read from a general answer). Development block on V6 (no registration, no verdict): first increment of the release step halved three times on three designs; overall class "mixed"; no level inside the bound. `refine_check.py`: exits non-zero when a refinement comparison does not refine the first increment. `WORKFLOW.md`: source of the public harness text. The plan is closed with accepted open items: the solver is NOT verified and restriction R04 stays (`../biocage-evo/results/gpufe_verify/status.json` block `closed`; `VERIFICATION.md` section "Closing"; plan section 11). The audit file is the independent check of the closing records, made before the public push (public commit f9c8f6b) | 2026-12-24 |
| `human_study/qa/audits/QA_AUDIT_2026-12-23_gpufe_v2a.md` | Narrow independent audit of the V2a records and of the option re-checks of the gpufe line (48 rows: 37 hold, 8 do not, 3 cannot be verified); corrections in DECISIONS of the same day | 2026-12-23 |
| `human_study/qa/audits/QA_AUDIT_2026-12-23b.md` | Layer-B audit of the changes since 04:27 (MURAMPG, RELAYT, two settings edits, round-2 files, record entries): 3 items 不符 (ramp read program without gate 3; relay read program without the second-leg checkpoint condition; round-2 insertion limit times the whole step), the auditor's view on the isolation check of batch r1 | 2026-12-23 |
| `../biocage-evo/results/method/fric/F13FRIC_CONCLUSION_AUDIT.md`, `../biocage-evo/results/method/fric/f13fric.json`, `../biocage-evo/results/method/fric/f13fric_before/`, `../biocage-evo/results/method/fric/f13fric_void_1223/` | F13FRIC read of 2026-12-23: void (作廢) by its gate 2; conclusion audit, study record, reference copies of the scan, and the chain outputs that were NOT adopted (evidence only) | 2026-12-23 |
| `../biocage-evo/results/method/fric/F13FRIC2_PREREGISTRATION.md`, `../biocage-evo/ops/f13fric2_read.py`, `tests/property/test_x13_f13reread.py` | F13FRIC2: re-read of the F13FRIC runs with a reference built without the four designs (gate R, gate 2R); read program in three one-time steps; its property tests (PI pending item 88) | 2026-12-23 |
| `human_study/qa/audits/QA_AUDIT_2026-12-23c.md` | Narrow layer-B re-audit (ended 11:26): the three 不符 of audit 23b are 符合; one new 不符 D-20261223-71 (F13FRIC read program took "the checkpoint file exists" for "the insertion reached t 3.5"; no number changes); answers to two lane statements of the design-evolution line (D-20261223-69, -70); register 740 items. |
| `human_study/qa/audits/QA_AUDIT_2026-12-23d.md` | Narrow layer-B audit (11:40–12:10) of two corrections: D-20261223-71 (main line, checkpoint test of the F13FRIC read program) and D-20261223-66 (design-evolution line, a case that never started). 不符 0; new 未實作 D-20261223-72 (three paths around the run-gap check of the round-2 score); sign-off items D-20261223-73, -74; register 745 items. |
| `human_study/qa/audits/QA_AUDIT_2026-12-23e.md` | Narrow layer-B audit (12:38–13:17) of the F13FRIC2 result, CUFONE (pending item 90) and three commits of the design-evolution line. 不符 3: D-20261223-77 (PHY-05 [TIED] left at 部分 with its threshold not met), -81 (stale scale numbers in the CUFONE audit), -84 (a record statement of the other line). Sign-off item D-20261223-80 (item 90 in effect before the PI read it). Register 760 items. |
| `human_study/al_v2/gap_1208/f13fric2_live_chain.log`, `../biocage-evo/results/method/fric/F13FRIC2_GO` | F13FRIC2 live step and the chain after it (started once 2026-12-23 12:07:55): step start / end lines with exit codes; the go file holds the PI's words and time for pending item 88. Log lines are not results; the result is `f13fric2.json` after its conclusion audit. |
| `../biocage-evo/results/method/fric/F13FRIC2_CONCLUSION_AUDIT.md`, `../biocage-evo/results/method/fric/f13fric2.json`, `../biocage-evo/results/method/fric/f13fric2_before/` | F13FRIC2 result (2026-12-23 12:21): gates R and 2R met; p003 fail by compression under friction, p048 and p115 friction single motion pass (cycles not run, open), p027 unchanged at that read; study verdict 不通過 (1 of 4 left the open list); conclusion audit passes the check. `f13fric2_before/` = the three result files before the live step. |
| `../biocage-evo/results/method/fric/CUFONE_PREREGISTRATION.md`, `../biocage-evo/ops/cufone_read.py`, `../biocage-evo/results/method/fric/cufone.json`, `../biocage-evo/results/method/fric/cufone_ref/`, `../biocage-evo/results/method/fric/CUFONE_CONCLUSION_AUDIT.md` | CUFONE (pending item 90, 2026-12-23): the compression gate under real friction answers "not holding" when one value is over its limit, also with a window missing (`ops/fric_compression.py` `holds_of`). Reference step (old rule, gate A), live step (gate B: only p027 differs), verdict 通過; p027 -> DESIGN/compression-under-friction. Logs `human_study/al_v2/gap_1208/cufone_reference.log`, `cufone_final.log`. |
| `tests/property/test_x14_insertion_checkpoint.py` | Property tests of the corrected test "the insertion reached its t 3.5 checkpoint" (solver log by name: normal end, last converged time 3.5, plus the file), the lane command `f13fric_read.py reached`, and the one-read guard of `final` (24 tests). |
| `../biocage-evo/results/method/fric/f13fric_void_1223/byproduct_read_files_moved.txt`, `../biocage-evo/results/method/fric/f13fric_void_1223/results/method/` | Evidence of the void F13FRIC read: the 16 result files the chain rewrote, and (moved 2026-12-23 11:36) the 47 per-window read files it left in the live folders. Not a verdict source; the F13FRIC2 live step reads the windows anew (registration note 1). |
| `human_study/al_v2/gap_1208/f13fric_read_chain.log` | Log of the F13FRIC read chain of 2026-12-23 10:09 to 10:24 (void read) | 2026-12-23 |
| `../biocage-evo/results/gpufe_verify/v2/v20_window_dev_guard_p011_on.json`, `../biocage-evo/results/gpufe_verify/v2/v12b_dev4_E10_r09.json` | gpufe option `diverge_guard` (pending item 80, second half; development, no result): partial report of the one run that started (tied p011), and the default-path regression on the flat V12 deck | 2026-12-23 |
| `../biocage-evo/results/method/fric/MURAMPG_PREREGISTRATION.md`, `../biocage-evo/ops/murampg_build.py`, `../biocage-evo/ops/murampg_lane.sh`, `../biocage-evo/ops/murampg_start.sh`, `../biocage-evo/ops/murampg_read.py`, `tests/property/test_x11_murampg.py` | 2026-12-23 通過名單的摩擦係數遞減試驗（MURAMPG，製程 G 置入，p036、p094、p110，六個動作）：預先註冊、建構程式（模型閘門）、跑道、發射程式（等 p131 run A、挑沒人用的卡、登記佔位）、讀數與規則程式、屬性測試 | 主線 |
| `human_study/al_v2/gap_1208/throttle_log.csv` | 2026-12-23 起每 10 分鐘記一次帳號配額群組的限速計數、共用排程器已保留執行緒數、FEBio 行程數（tmux `biocage_throttle_log`）；F13FRIC 與 MURAMPG 的結論稽核引用 | 主線 |
| `../biocage-evo/results/method/e10/RELAYT_PREREGISTRATION.md`, `../biocage-evo/ops/relayt_build.py`, `../biocage-evo/ops/relay_run.py`, `../biocage-evo/ops/relayt_lane.sh`, `../biocage-evo/ops/relayt_read.py`, `tests/property/test_x12_relay.py` | 2026-12-23 多圈接力小試驗（RELAYT，待決第 82 題甲案；p094 第 1 到 3 圈，與既有 run A 從同一個接續檔比較）：預先註冊、建構程式（只允許宣告的改動）、單段啟動程式（h47 的啟動加 -dump=2）、跑道、讀數與判定、屬性測試 | 主線 |
| `tests/property/test_x15_round2_class_marker.py` | Property tests of the rule "a round-2 friction set is composed from its own settings class, which may differ from its base class only by the one name BIOCAGE_WINDOWS_BY_RESTART inside restart_env" (new-design runner `scripts/5_compute/h63_new_design_runner.py`: set_classes, only_mark_differs, compose, window_keys; pending item 89 (b)); 8 tests, with the runner before the correction as the failing twin. | 2026-12-23 |
| `scripts/5_compute/run_after_hold.sh` | 啟動包裝（2026-12-24，負責人「放入harness」）：先在共用排程器登記佔位，等佔位顯示存活才在 tmux 裡啟動程式；日誌最後一行 `RUN_AFTER_HOLD DONE rc <n>` 是完成標記，有完成標記的步驟拒絕重跑 | 主線 |
| `scripts/5_compute/lane_events.sh` | 事件監看（2026-12-24）：在自己的 tmux `biocage_events` 裡跑，工作階段結束也不會停；條件寫在 `human_study/al_v2/gap_1208/events_spec.tsv`，每個事件只寫一次到 `human_study/al_v2/gap_1208/events.log`；排程器佔位非正常結束也算事件 | 主線 |
| `tests/property/test_x16_route_e_class_pin.py` | Property tests of the R19 class pin of the round-2 window class (h37 ROUTE_E, `route_e_want`): the decided class with the marker passes; any other `restart_env` or any other key changed fails; no other row takes the marker (PI pending item 89 (b)) | 主線 |
| `../biocage-evo/ops/r2_autopilot.py`, `../biocage-evo/results/round2/autopilot_selftest.json`, `../biocage-evo/work/round2/r1/autopilot/` | Round-2 autopilot (PI 2026-12-24): takes one batch from design files to "every lane ended, gaps listed" without a session (marker wait, build with a check of the first design, audit gate file, one lane per tick under the scheduler and placeholder rules, alert lines); its self-test record on stand-ins; its event log, state and alert files for batch r1 | 2026-12-24 |
| `../biocage-evo/ops/r2_tied_table.py` | Round 2, read-only: one row per tied case of a batch (first stage, second stage, ok / open / outcome / hole); run after the autopilot's end; lists a first-stage run that ended with a solver error, left `C3pot.txt` and has no second-stage deck or end record, which the driver's gap list did not list before evo 6dd583c (DECISIONS 2026-12-24 02:36); stand-in self-test inside |
| `../biocage-evo/ops/r2_retarget.py`, `../biocage-evo/results/round2/retarget_selftest.json`, `../biocage-evo/results/round2/prereg_amendment_2026-12-25a.json`, `../biocage-evo/work/round2/r1/retarget/` | Round 2, retarget passes of the tied screening without a session (second-stage passes b and c of pending item 43 U4, amplitudes by the first-round rule through the new-design runner): per pass the stages need / build / run with done-markers, one lane start per tick under the scheduler and placeholder rules, alert and stop lines, `--plan`, stand-in self-test; its self-test record; the registration amendment written before any pass (which cases, card reading, report limits); event log, state, need lists and final record of batch r1 (untracked) | 2026-12-25 |
| `../biocage-evo/ops/r2_chain_mirror.py`, `../biocage-evo/results/round2/chain_r1/`, `../biocage-evo/results/round2/prereg_amendment_2026-12-25b.json` | Round 2, verdict chain read in a mirror: copies the chain programs and tables to `../r2_chain_mirror_<batch>/`, applies a recorded patch (round-2 sets added to the set lists of three chain programs), runs the chain there, compares every table with the live one for designs outside the batch (cause per changed design, stop on an unexplained change), scores the batch from the mirror tables; the live production tables are not written; build record (patch lines, program hashes), run log, outside-design comparison and score source of batch r1; the registration amendment written before any read | 2026-12-25 |
| `../biocage-evo/results/method/muramp/murampg.json` | MURAMPG（通過名單 p036、p094、p110 的摩擦係數遞減試驗）讀數，2026-12-24 00:46 只讀一次；判定「撤回」（六個動作都有解的設計 0 個；旋轉 6 個窗口都在到達姿勢前停住）；下限 0.167、0.206、0.208；同資料夾 `pilot_murampGr__<設計>__<窗口>.json` 18 個窗口讀值 | 主線 |
| `../biocage-evo/results/method/fric/MURAMPG_CONCLUSION_AUDIT.md` | MURAMPG 結論稽核（postflight 檢查通過）；不能宣稱十條 | 主線 |
| `tests/property/test_x17_ramp_g_sheet.py` | Property tests of how the pass-list ramp study enters the slip-out sheet (`ops/slipout_sheet.py` `ramp_g_rows`): gate 2, gate 4, stopped windows, no overwrite | 主線 |
| `human_study/al_v2/gap_1208/murampg_read.log` | MURAMPG 讀數那一次呼叫的紀錄（啟動包裝 `run_after_hold.sh` 的日誌，含完成標記）；同資料夾 `chain_1224.log`、`estimator_refresh_1224.log` 是當天判定鏈重跑與估計器驗證更新的紀錄 | 主線 |
| `../biocage-evo/results/method/fric/ARDIAG_PREREGISTRATION.md`, `../biocage-evo/ops/ardiag_build.py`, `../biocage-evo/ops/ardiag_lane.sh`, `../biocage-evo/ops/ardiag_start.sh`, `../biocage-evo/ops/ardiag_read.py`, `tests/property/test_x18_ardiag_rule.py` | ARDIAG：軸向旋轉遞減窗口的有上限診斷（待決第 94 題甲；p094 左旋一個窗口，三個只改小面關節模型的嘗試，置入 1620 秒與窗口 7920 秒的上限由跑道執行）；預先註冊、建構（模型檔只差註冊的改動才放行）、跑道、驅動、讀數（只讀一次）與規則的性質測試。2026-12-24 註冊，尚未發射 | 主線 |
| `tests/property/test_x19_goal_counts.py` | 能力計分表「平台目標對照」的計數由程式從滑出總表數出來（`h33_capability_audit.py` 的 `goal_facts`、`fill_answer`）的性質測試；起因是稽核 D-20261224-19（兩個手寫的數字過期） | 主線 |
| `human_study/al_v2/gap_1208/ardiag_build.log` | ARDIAG 三個嘗試的建構紀錄（模型檔閘門與 h24 的結果、結束碼） | 主線 |
| `../biocage-evo/gpufe/verify/fit_inventory.py`, `../biocage-evo/gpufe/verify/fit_read.py`, `../biocage-evo/gpufe/verify/fit_path.py`, `../biocage-evo/gpufe/verify/fit_cost.py`, `../biocage-evo/gpufe/verify/fit_table.py`, `../biocage-evo/gpufe/verify/fit_lane.sh`, `../biocage-evo/gpufe/verify/fit_extract.py`, `../biocage-evo/results/gpufe_verify/v2/fit_inventory.json`, `../biocage-evo/results/gpufe_verify/v2/fit_cost.json`, `../biocage-evo/results/gpufe_verify/v2/fit_table_dev_fit3_.json` | gpufe reopened work of 2026-12-24 (fit for one purpose; development, no verdict): the production friction read-out and class rule applied to a gpufe run and to FEBio's window (`fit_read.py`), difference by deck part (`fit_path.py`, the tool that found the release-step defect; option `rigid_force_sum` of `gpufe/solver.py`), FEBio cost per design from its logs, table over a lane's list (a window counted once), lane, displacement extract for the start-guess study; tuning table with the option (17 windows) | 2026-12-25 |
| `../biocage-evo/results/gpufe_verify/v2/GPUFE_SCREEN_PREREGISTRATION.md`, `../biocage-evo/results/gpufe_verify/v2/fit_split.json`, `../biocage-evo/gpufe/verify/fit_split.py`, `../biocage-evo/gpufe/verify/fit_screen_rule.py`, `../biocage-evo/gpufe/verify/fit_screen_lists.py`, `../biocage-evo/gpufe/verify/fit_gate.py`, `../biocage-evo/gpufe/verify/fit_screen_read.py`, `../biocage-evo/gpufe/verify/fit_pick_card.sh`, `../biocage-evo/gpufe/verify/fit_screen_autopilot.sh` | gpufe screen check, registered 2026-12-25 before any run of a test design (pending item 96 carries the result): can gpufe settle designs as "pass" of the friction verdict with a guard (post below 0.40 mm, u_h below 0.90 mm), with no unsafe settle and a net saving of FEBio time. Split of the designs (tuning 27, test 33, sealed 15), frozen rule, gate on tuning-side runs, list builder, read program, card pick that takes the lowest place among the account's work, autopilot that finishes without a session (tmux `gpufe_screen`; markers in `../biocage-evo/results/gpufe_verify/v2/logs/screen/`, not tracked) | 2026-12-25 |
| `../biocage-evo/results/gpufe_verify/v2/GPUFE_V18M_PREREGISTRATION.md`, `../biocage-evo/gpufe/verify/v18m_six.py`, `../biocage-evo/gpufe/verify/v18m_read.py` | gpufe, intact segment in six directions under moment control against the stored FEBio curves (5 %), registered 2026-12-25 before any run; NOT the rotation-controlled V18 of the plan; run program and read program; started by the screen autopilot as its last stage | 2026-12-25 |
