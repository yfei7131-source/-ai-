# ZYD HALO Rev 3.0（路线 A）— P03.14 硬件技术深化研究状态 (`STATE.md`)

- **当前阶段**: `P03.14_Deep_Research_Complete` | **P03.13 EDA 阻塞项全部保留 (`BLOCKED_TOOLCHAIN_MISSING`)** | **`NOT FOR FAB`**
- **独立研究仓库**: `https://github.com/yfei7131-source/-ai-`（暂不推送 GitHub，不修改旧正式研发仓库，不采购、不开模，未生成任何未经验证的原理图或 PCB）
- **核心约束守恒**: 苹果级硬件集成度、`01005` 最小无源（禁 `008004`）、整机 `≤ 50 g`、A0 `≤ ¥3,000`、最终双目全彩 AR 扩展能力完整保留、零功能擅自删减

## 1. P03.14 核心量化优化成果（相对 P03.12）

| 维度 | P03.12 基准 | P03.14 深化优化结果 | 净优化 / 状态 |
| :--- | :--- | :--- | :--- |
| **主控架构裁决** | `STM32N657A0H3Q` + `LIF-MD6000` + `CYW43012` | **维持主推**（量化对比 `AR1+ Gen 1` 与 `BES2800`，两者受 NDA/MOQ 或缺双目 ISP 阻塞） | 开放生态最优，无百万级 NRE 门槛 |
| **VDDCORE 电源峰值** | `TPS62825DMQR` (2A, +7.5% 余量) | **`TPS62826DMQR` (3A, 1.5×1.5mm, DigiKey $1.46/9K $0.693)** | **峰值余量提至 +62%**，同封装零增面积 |
| **双板总面积** | `678.6 mm²` (`44×7.8 + 43×7.8`) | **`590.4 mm²`** (`41.5×7.2 + 40.5×7.2`) | **-88.2 mm² (-13.0%)**（`TCA6416A` DSBGA-24 + `U18` DSBGA + `U5` 窄板化） |
| **固定主镜腿外包络** | `84.0 × 7.8 × 9.6 mm` | **`82.0 × 7.4 × 9.0 mm`**（Z 堆叠 6.605mm ≤ 7.40mm） | 宽 -0.4mm / 高 -0.6mm，Z 余量 +0.795mm |
| **全彩 AR 日常净重 (+8%)** | 45.80 g (**49.46 g**, 余量 0.54g) | **44.65 g** (**48.22 g**, 余量 **+1.78 g ≤ 50 g**) | **减重 -1.24 g**（波导实称仍 BLOCKED） |
| **A0 无显示样机实付现金** | ¥2,232.81（误估 LCSC SD NAND ¥22） | **¥2,243.81 ≤ ¥3,000**（结余 **¥756.19**，LibreOffice 0 公式错） | 纠正 LCSC `CSNP32G` $42.86 陷阱（改尾舱 TF 卡）；核实 `CMS-16093` 现货喇叭；`401030` 竖装电芯标预算候选 |
| **A2 10K 量产含 NRE** | ¥2,981.30 / ¥3,845.30 | **¥2,973.17（基线光学）/ ¥3,837.17（保守光学）** | 面积缩减降本，仍保持 `ESTIMATE / 待RFQ` |

## 2. P03.13 遗留技术问题原厂级工程方案（交付文档，未生成未验证 EDA）

1. **`U1 STM32N657A0H3Q` 逐球与 101 项 AF 对齐规范** (`03_p0313_remediation_specs/01_U1_DS14791_Ball_Termination_Spec.md`)：依据 [ST DS14791](https://www.st.com/resource/en/datasheet/stm32n657a0.pdf) Figure 8 与 AN5967，给出 `A1(PDR_ON)→VDD_1V8_AON`、`A2(NC)→DNC`、`A3(OTG2_HSDM)→NC`、`D3(BOOT0)→10k PD`、`E4(NRST)→100nF+10k PU`、`E5(VSSAON)→GND`、`M2–N4(CSI-2)` 100 Ω 差分对、`N5(CSI_REXT)→200 Ω 1% GND` 及全部 56 项失配 AF 网名/66 器件全实例化规则。
2. **26 处跨非相邻层微孔合规整改表** (`03_p0313_remediation_specs/02_26_Microvia_8L_242_HDI_Remediation.csv`)：逐行将 P03.12 全部 26 处非法微孔坐标映射至嘉立创 8L `2+4+2` HDI 合法叠层（相邻激光微孔 `0.075/0.225mm` 错位 `≥0.25mm` + `In2↔In5` `0.15/0.30mm` 树脂塞孔机械埋孔）。

## 3. 保留的阻塞项 (`BLOCKED_P03.14.md`)

- **P03.13 全部 EDA/工具阻塞原样保留**：`kicad-cli`/KiCad 8 原生 ERC/DRC、STM32CubeMX `.ioc`、Lattice Diamond STA、`ngspice`/HFSS/SolidWorks。
- **供应链/NDA/物理阻塞原样保留**：JBD Roadrunner II、30° 树脂波导、xMEMS Alta-S/Sycamore-W、12MP ≤4094px CIS、APS256XXN-OB9-WA POD、45mAh 15C/105mAh 3C 电芯及 A0 窄条电芯公差核实、全项物理样机与暗室/温箱实测。
