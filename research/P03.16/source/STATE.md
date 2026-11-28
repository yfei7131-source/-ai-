# ZYD HALO Rev 3.0（路线 A）— P03.16 研究纠错、供应链降本与 P03→P04 准入判定 (`STATE.md`)

- **当前版本**: `P03.16_Closure_Audit_SupplyChain_Opt` | **P03.13 EDA 阻塞项全部保留 (`BLOCKED_TOOLCHAIN_MISSING`)** | **`NOT FOR FAB`**
- **独立研究仓库**: `https://github.com/yfei7131-source/-ai-`（严格隔离旧正式研发基线 `AI-AR-codex-Claude-`；不推送 GitHub、不启动 EDA、不生成未经验证的原理图/PCB、不采购、不开模）
- **P03 → P04 联合指标核算准入判定**: **`CONDITIONAL_PASS_FOR_P04_SYSTEM_MODELING` / `BLOCKED_FOR_P04_FAB_OR_FREEZE`**（P03 理论架构、原版 G01–G12 定义、44 固体 0 干涉三维空间、0 错统一 BOM 与峰值功耗/C-rate 模型已闭环，可进入 **P04 系统级联合指标核算与敏感性分析**；但因 8 项硬件/供应链/EDA 门禁未闭环，严禁进入投板、打样采购或量产冻结）。

## 1. P03.16 核心纠错与单一真相表（SSOT）

| 维度 | P03.16 唯一统一口径 | 较 P03.15 纠偏与优化 | 状态 |
|---|---|---|---|
| **原版 G01–G12 定义** | 100% 恢复 `P03.10.1-E` 原始编号与逐条定义（`G01` 语音唤醒与AI对话 … `G12` 第一视角直播研究），零重编、零删减 | 纠正 P03.15 中 `G03–G12` 编号漂移 | `RESTORED_EXACT` |
| **A2 BOM 用量乘数修正** | `OPT-01` (`2×$47.5/$92`)、`OPT-02` (`2×$32.5/$48`)、`AUD-01` (`2×$6.75`)、`AUD-02` (`3×$1.1125`) 严格执行 `扩展价 = 用量 × 单价` | 分离单价与扩展价，LibreOffice 复算 **0 公式错** | `FORMULA_VERIFIED` |
| **A0 现金预算 (QTY=1)** | **¥2,065.29**（直接小计 ¥1,877.54 + 10% 预备金 ¥187.75；相对 ¥3,000 结余 **+¥934.71**） | 立创/深圳国内合单 + 预烧录 `AC6965A/BT201` 模块，较 P03.15 (`¥2,263.61`) 再降 **-¥198.32** | `BUDGET_PASS` |
| **A1 / A2 成本口径** | A1 (QTY=1): **¥34,597.33**（较 P03.15 降 -¥105.76）；A2 (10K 含 NRE): **¥2,971.80（基线）/ ¥3,835.80（保守）** | A2 直接 COGS `$359.25 / $479.25` + NRE `$53.50/套`；光学/电芯/xMEMS 仍待 RFQ | `ESTIMATE / RFQ_BLOCKED` |
| **AC6965A 规格与 SDK 规避** | [杰理 AC6965A](https://www.yunthinker.net/wp-content/uploads/2024/08/AC6965A-Datasheet-V1.0.pdf) 原生支持 BT 5.1 `HFP/A2DP/AVRCP/BLE`，但裸片 SDK 需保密授权 → A0 采用**预烧录 AT/HFP 音频模块（~¥16）** | 零 SDK 门槛补齐 `ESP32-S3` 缺失的 G07 免提通话与音频播放 | `MITIGATED_A0` |
| **峰值功耗与放电 C-rate** | A0: 峰值 `820 mW` (`222 mA` @3.7V) / `2×120mAh` (`240mAh`) → **`0.92C`（限 15dBm 稳态 `≤0.88C ≤ 1.0C`）**；A1/A2: 峰值 `2.65 W` (`716 mA` @3.7V) / `255mAh` → **`2.81C`**（需 3C 高倍率电芯+聚合物缓冲） | 补齐 A0 与 A1/A2 瞬态峰值与电芯倍率硬约束 | `BUDGET_CLOSED` |
| **TXU0304 & TCA6408A 核实** | [TXU0304](https://www.ti.com/lit/ds/symlink/txu0304.pdf) 最小实封 `RUT` UQFN-12 `2.00×1.70×0.55mm`（`TXU0304DTR` 量产数据单向 3出1入，仅限 4线 SPI2）；[TCA6408ARSVR](https://www.ti.com/lit/ds/symlink/tca6408a.pdf) UQFN-16 `2.60×1.80×0.55mm` 8-IO 覆盖 PCB2 全部 7 路慢速 GPIO（留 1 路余量） | 彻底消除假封装与 IO 数量疑义 | `DATASHEET_VERIFIED` |
| **PCB1 TOP 占位率修复** | **PCB1 TOP `72.5% → 61.3%`** (`190.50/310.80 mm²`)；BOT `27.0% → 38.1%` (`118.57/310.80 mm²`)；PCB2 TOP `61.5%` / BOT `8.1%` | 将 `J1`、`U18`、`FL1`（均 `≤0.65mm`）迁至 PCB1 BOT，四面均 `< 70%` | `OCCUPANCY_PASS` |
| **全器件 3D 模型与干涉核查** | 镜腿 `84.00×9.60×7.60 mm`；双板 `614.20 mm²`；`Z_nom=6.50 / Z_worst=6.88 ≤ 7.60mm (+0.72mm)`；**44 个 3D 实体碰撞检测 = 0 干涉** | 修正 `CONN_1x4_POGO_R` 与 `CONN_8PIN_R` 0.5mm X 轴干涉（现净距 `1.0 mm`） | `PASS_ZERO_3D_INTERFERENCE` |
| **整机重量预算 (≤50g)** | A1/A2: **45.16 g** 名义 / **48.77 g** (+8% ≤ 50.0 g，余量 +1.23 g)；A0: **41.67 g** 名义 / **45.00 g** (+8% ≤ 50.0 g) | 与 BOM、614.20 mm² PCB 及 44 固体模型完全同源 | `WEIGHT_PASS` |

## 2. 本次交付清单（`ZYD_HALO_Rev3_RouteA_P03.16_Closure_Audit_Package.zip`）

- `01_incremental_research/01_P03.16_Corrections_G01_G12_Power_Budget.md`：原版 G01–G12 恢复映射、AC6965A/TXU0304/TCA6408A 核实、PCB1 占位率整改与整机峰值功耗/C-rate 预算
- `02_full_3d_spatial_model/ZYD_HALO_P03.16_Full_3D_Assembly.scad` & `P03.16_3D_Interference_Report.json`：含双 PCB、核心 IC、双侧电池、声学、连接器、双目光学与眉心相机的 44 固体参数化三维模型及 0 干涉检测报告
- `03_unified_bom/P03.16_Unified_BOM_A0_A1_A2.xlsx`：乘数修正、国内合单降本与重量预算统一工作簿（LibreOffice 复算 0 公式错）
- `04_p03_to_p04_gate/P03_Summary_Open_Gates_&_P04_Verdict.md`：P03.1–P03.16 技术成果总汇、8 项未闭环门禁清单与 P04 准入正式判定
- `BLOCKED_P03.16.md` & `STATE.md`：全量保留的阻塞清单与最新单一真相状态文件
