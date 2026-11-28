# ZYD HALO Rev 3.0（路线 A）— P03.15 阻塞清单（完整保留 P03.13 全部技术阻塞项）

| 阻塞 ID | 阶段来源 | 阻塞项 | 状态 | 阻塞说明 |
| :--- | :--- | :--- | :--- | :--- |
| **BLK-EDA-01** | P03.13 保留 | 本地 KiCad 8 (`kicad-cli`) / EasyEDA Pro 原生 ERC/DRC、全板布通与 26 处相邻微孔整改 | `BLOCKED_TOOL_MISSING` | 本次禁止启动 EDA 与生成未验证工程；待桌面工具链解锁 |
| **BLK-EDA-02** | P03.13 保留 | Windows STM32CubeMX 6.18.0+ `.ioc` 与 Lattice Diamond STA | `BLOCKED_TOOL_MISSING` | 沙箱无对应原生工具 |
| **BLK-SIM-01** | P03.13 保留 | `ngspice` 瞬态、HFSS/CST 人头近场 EM、SolidWorks 曲面镜腿全干涉 | `BLOCKED_TOOL_MISSING` | 已交付可编辑参数化 `.scad` 模型供桌面端导入验证 |
| **BLK-NDA-01** | P03.10–P03.15 | JBD Roadrunner II、30° 树脂波导（≤1.9g）、xMEMS Alta-S/Sycamore-W、12MP ≤4094px CIS、APS256XXN-OB9-WA POD | `BLOCKED_NDA_RFQ` | 需原厂 NDA 获取规格书与正式报价 |
| **BLK-BAT-01** | P03.13–P03.15 | A1/A2 45mAh 15C / 2×105mAh 3C 电芯及 A0 `PL 401030` 竖装公差/实测内阻（或 Grepow <6.5mm 定制 RFQ） | `BLOCKED_SUPPLIER_CHECK` | 维持预算候选状态，非采购确认 |
| **BLK-PHY-01** | P03.10–P03.15 | 全项物理实板、热假模 35°C 温箱、VNA/OTA 暗室及 A0 实采装配称重 | `BLOCKED_PHYSICAL_TEST` | 严格遵守不采购、不开模约束 |
