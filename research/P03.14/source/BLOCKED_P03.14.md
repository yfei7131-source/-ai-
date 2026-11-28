# ZYD HALO Rev 3.0（路线 A）— P03.14 阻塞清单（完整保留 P03.13 全部技术阻塞项）

| 阻塞 ID | 来源阶段 | 阻塞项 | 状态 | 说明 |
| :--- | :--- | :--- | :--- | :--- |
| **BLK-EDA-01** | P03.13 保留 | 本地真实 KiCad 8 / EasyEDA Pro 工具链与原生 ERC/DRC | `BLOCKED_TOOL_MISSING` | 本次暂停 EDA 执行，未启动工具，未生成未经验证的原理图/PCB |
| **BLK-EDA-02** | P03.13 保留 | STM32CubeMX 6.18.0+ 官方 `.ioc` 与 Lattice Diamond STA | `BLOCKED_TOOL_MISSING` | 待桌面原生工具链解锁后按 `03_p0313_remediation_specs/` 执行 |
| **BLK-SIM-01** | P03.13 保留 | `ngspice` 全网表瞬态、HFSS/CST 人头近场 EM、SolidWorks 曲面干涉 | `BLOCKED_TOOL_MISSING` | 沙箱无对应工具 |
| **BLK-NDA-01** | P03.10–P03.14 | JBD Roadrunner II、30° 树脂波导（≤1.9g）、xMEMS Alta-S/Sycamore-W、12MP ≤4094px CIS、OB9-WA POD | `BLOCKED_NDA_RFQ` | 需原厂 NDA 获取规格书与正式报价 |
| **BLK-BAT-01** | P03.13–P03.14 | A1/A2 45mAh 15C / 2×105mAh 3C 电芯与 A0 窄条电芯（401030 竖装公差 vs Grepow <6.5mm 定制 RFQ） | `BLOCKED_SUPPLIER_CHECK` | 维持预算候选状态，非采购确认 |
| **BLK-PHY-01** | P03.10–P03.14 | STM32N6570-DK Pipe0、示波器瞬态/热插拔/湿态 0V、35°C 温箱、VNA/OTA 暗室及 A0 实采装配称重 | `BLOCKED_PHYSICAL_TEST` | 严格遵守不采购、不开模约束 |
