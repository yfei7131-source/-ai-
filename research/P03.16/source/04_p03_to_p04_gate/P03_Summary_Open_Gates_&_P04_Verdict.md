# P03 全部研究成果汇总、未关闭门禁与 P04 准入判定

## 1. P03（P03.1–P03.16）已闭环技术研究成果总览

1. **架构与逐球配置（P03.10–P03.14）**：锁定 `STM32N657A0H3Q (VFBGA169)` + `LIF-MD6000-6MG81I` + `CYW43012TC0EKUBGT (SPI4 gSPI)` + `3× TDK MMICT5838-00-012 (MDF1_CCK0/SDI0/SDI4)`；建立 101 项 AF 与 [ST DS14791](https://www.st.com/resource/en/datasheet/stm32n657a0.pdf) Figure 8 逐球终端规范及 26 处 8L `2+4+2` HDI 微孔合法叠层表；12MP RAW10 剥离解拜耳 C11 经 `gcc` 实测 12,192,768 像素 0 误码。
2. **电源树与热安全（P03.10–P03.16）**：外置 `TPS62826DMQR (3A, +62% 峰值余量)` + `TPS62824DMQR (1A)` + `TPS63802DLAR (2A BB)` 卸载大流，`MAX77658` SIMO 3.2V 下峰值 `240 mA`、**TDM = 74.6% ≤ 80%** 且严守 Lattice PCN04A-20；升级 `2×150uF` 聚合物电容（Ceff≥280uF）与 `MAX20342+2×TPS22916` 湿态 0V 隔离；贴肤 ≤41°C / 外壳 40.5°C 触发 T2 降帧。
3. **苹果级三维集成与零干涉（P03.15–P03.16）**：修正全部实封（`TCA6408ARSVR` `2.6×1.8mm`、`TXU0304RUTR/DTR` `2.0×1.7mm`、5 核心 IC = `116.35 mm²`）；消除 XYZ 轴向矛盾（`84.0×9.6×7.6 mm` 镜腿，`42×7.4 + 41×7.4 = 614.2 mm²` 双板，PCB1 TOP 占位降至 **61.3% < 70%**，Z 堆叠 `6.50/6.88mm ≤ 7.60mm`）；44 项全组件 3D AABB 干涉实测 **0 碰撞**；全彩 AR +8% 净重 **48.77 g ≤ 50 g**。
4. **原版 G01–G12 与 A0 极限降本（P03.16）**：完整恢复原版 G01–G12 零删减；以预烧录 `AC6965A/BT201` 模块（免 SDK）补齐 A0 G07 HFP/A2DP；国内立创合单将 A0 QTY=1 实付现金降至 **¥2,053.72 ≤ ¥3,000**（结余 **¥946.28**，含 10% 预备金、0 免费券依赖）；修正 A2 乘数确保单价×用量=扩展价完全一致。

## 2. 未关闭门禁清单（全部保留，零虚假闭环）

| 门禁类别 | 未闭环项 | 状态 |
| :--- | :--- | :--- |
| **G-EDA (P03.13 阻塞)** | 本地 KiCad 8 / EasyEDA Pro 原厂库导入、U1 101 球签核、26 处相邻微孔布线与原生 ERC/DRC；STM32CubeMX `.ioc`；Lattice Diamond STA | `BLOCKED_TOOL_MISSING` |
| **G-NDA (光学/声学/存储)** | JBD Roadrunner II、30° 树脂波导（≤1.9g）、xMEMS Alta-S/Sycamore-W、12MP ≤4094px CIS、APS256XXN-OB9-WA POD | `BLOCKED_NDA_RFQ` |
| **G-BAT (电芯实测)** | 45mAh 15C / 2×105mAh 3C 窄条电芯 UN38.3/内阻；A0 `PL 401030` 竖装公差或 3C 替代核实 | `BLOCKED_SUPPLIER_CHECK` |
| **G-PHY (物理/法规)** | STM32N6570-DK Pipe0、示波器瞬态/热插拔/湿态 0V、35°C 温箱、VNA/OTA 暗室、A0 实采装配称重 | `BLOCKED_PHYSICAL_TEST` |

## 3. 进入 P04 联合指标核算的正式准入判定

- **判定结论**: **`CONDITIONAL_PASS_FOR_P04_ANALYTICAL_MODELING / HOLD_FOR_P04_FREEZE_AND_FAB`**
  - **允许进入 P04 联合指标核算（系统级理论建模）**：P03 的系统架构、原版 G01–G12 边界、实封尺寸库、44 固体 0 干涉三维空间、≤50g 重量模型、SIMO TDM≤80% 与 3A VDDCORE 电源峰值、以及乘数闭环的 A0/A1/A2 BOM 均已收敛统一，**满足启动 P04 联合指标核算（重量/功耗/续航/热/成本多工况灵敏度与总目标对账）的数据完备性条件**。
  - **禁止进入 P04 工程冻结或 EVT 打板 (`NOT FOR FAB`)**：上述 `G-EDA`、`G-NDA`、`G-BAT`、`G-PHY` 四类硬门禁未关闭前，严禁将 P04 核算结论作为打板、采购或开模依据。
