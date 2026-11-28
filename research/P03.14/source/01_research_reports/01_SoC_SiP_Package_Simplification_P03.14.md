# P03.14 专题研究一：高集成 SoC/SiP/PoP、极小封装与外围电路精简

> **研究边界**：严格保留路线 A 全部核心功能（12MP 拍照、720p30/1080p 录像直播、3 麦波束成型、开放式声学、6 轴 EIS、最终双目全彩 AR），`01005` 最小无源封装（禁 `008004`），不擅自删减功能，不生成未经验证的原理图/PCB。

## 1. 主控 SoC / SiP / PoP 路线量化对比（2025–2026 原厂证据）

| 维度 | 方案 S1：STM32N657A0H3Q + LIF-MD6000 + CYW43012（P03.14 保留主推） | 方案 S2：Qualcomm Snapdragon AR1 / AR1+ Gen 1 SiP | 方案 S3：BES2800 (6nm FinFET SiP) + 外置 ISP |
| :--- | :--- | :--- | :--- |
| **原厂证据** | [ST DS14791](https://www.st.com/resource/en/datasheet/stm32n657a0.pdf) / [DigiKey LIF-MD6000](https://www.digikey.com/en/products/detail/lattice-semiconductor-corporation/LIF-MD6000-6MG81I/6233202) | [Qualcomm AR1 Gen 1](https://www.qualcomm.com/xr-vr-ar/products/ar-series/snapdragon-ar1-gen-1-platform) / [AR1+ Gen 1](https://www.qualcomm.com/xr-vr-ar/products/ar-series/snapdragon-ar1-plus-gen-1-platform) / [Dymesty Guide](https://dymesty.com/blogs/articles/smart-glasses-processor-chip-guide) | [EEWORLD BES2800](https://en.eeworld.com.cn/news/qrs/eic699587.html) / [Lisleapex Deep Research](https://www.lisleapex.com/solution-ai-smart-glasses-chip-solutions) |
| **集成度与封装** | 5 颗核心 IC 合计占板 ~95.5 mm²（N6 6×6 + PSRAM 4.2×3.2 + NOR 6×5 + FPGA 4.5×4.5 + RF 4.43×3.76） | 单主控 SiP 集成双 ISP + 双目显示 + Hexagon NPU + Wi-Fi 7/BT 5.3；**AR1+ 较 AR1 封装再缩 26%、功耗降 7%、镜腿高度可降 ~20%** | 6nm FinFET 集成 RTOS/BT/低功耗 Wi-Fi/音频 DSP/4×NPU/合封存储；**缺 12MP ISP 与双目 MIPI DSI，仍需外挂 ISP+桥接芯片** |
| **QTY=1 独立研发可得性** | **PASS（公开渠道现货/ST eStore，无百万级 NRE 门槛）** | **BLOCKED**（严苛高通 NDA + 100K+ MOQ + 百万美元级 NRE/授权费） | **BLOCKED**（恒玄原厂 NDA/SDK 门槛，且无法单芯闭环双目 AR） |
| **P03.14 裁决** | **维持 A1/A2 唯一开放生态主控**，通过外围极小封装与电路精简逼近苹果级集成度 | 仅列为 **百万台级 B 轮量产架构参考**，不替代当前独立研究主线 | 仅作音频/AI 协处理参考，不满足双目全彩 AR 主控需求 |

## 2. 极小 IC 封装与外围电路精简清单（零功能删减）

| 位号 | P03.12 现行封装/面积 | P03.14 极小封装/精简方案 | 单颗面积变化 | 原厂核实与工艺依据 |
| :--- | :--- | :--- | :--- | :--- |
| **U16 (VDDCORE)** | `TPS62825DMQR` (2A, 1.5×1.5mm) | **`TPS62826DMQR` (3A, 1.5×1.5mm 6-VFDFN)** | 0.00 mm²（同脚位） | [DigiKey TPS62826DMQR](https://www.digikey.com/en/products/detail/texas-instruments/TPS62826DMQR/9428261)：QTY=1 **$1.46** / 9K **$0.693**；较 AN6000 1.85A 峰值余量由 7.5% 提至 **+62%** |
| **U15A (IO 扩展)** | `TCA6416A` QFN-24 (3.0×3.0 = 9.00 mm²) | **`TCA6416A` DSBGA-24 (1.6×1.6 = 2.56 mm²)** | **-6.44 mm² (-71.6%)** | 0.40mm 球距适配嘉立创 `0.075/0.225mm` 激光微孔 VIPPO |
| **U18 (SD 电平转换)** | `SN74AXC4T774RSVR` UQFN-16 (2.6×1.8 = 4.68 mm²) | **`TXU0304 / SN74AXC4T774` DSBGA (1.4×1.8 = 2.52 mm²)**；A2 远期若换 1.8V SD NAND 可整颗取消 | **-2.16 mm² (-46.2%)**（取消则 -7.5 mm²） | 保留 3.3V SD NAND 兼容性下缩至最小 DSBGA；同步消除 2 颗冗余上拉 |
| **U5 (本地存储)** | `CSNP64GCR01-AOW` 8GB (8.5×7.0 = 59.5 mm²) | **架构双档**：A1/A2 8GB 维持 8.5×7.0；窄板优化档 **`CSNP32GCR01-AOW` 4GB (8.0×6.2×0.75mm = 49.6 mm²)** | **-9.90 mm² (-16.6%)**（Y向缩 **-0.80mm**） | [LCSC C2841139](https://www.lcsc.com/product-detail/C2841139.html) 证实 6.2×8.0mm；使 PCB1 板宽具备 `7.8→7.2mm` 压缩空间 |
| **U3 (QSPI NOR)** | `W25Q256JWPIM` WSON-8 (6.0×5.0 = 30.0 mm²) | **公开现货维持 6×5mm WSON-8**；A2 10K 阶段向代理 RFQ **TFBGA-24 / WLCSP** 变体 | 待 RFQ（B/C 变体可缩 ~40%） | [DigiKey W25Q256JWPIM](https://www.digikey.com/en/products/detail/winbond-electronics/W25Q256JWPIM/15182271) 证实 6×5 为最小公开现货 WSON-8 |
| **无源器件阵列** | 混合 0201/0402/01005 | **信号去耦/上拉/RF 匹配全面 01005（严禁 008004）**；功率大容保留 0402/1206 聚合物 | 综合省 ~12 mm² | 严守 01005 最小底线，平衡嘉立创 SMT 良率与面积 |
