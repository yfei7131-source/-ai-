# ZYD HALO Rev 3.0（路线 A）— P03.16 未闭环阻塞清单 (`BLOCKED_P03.16.md`)

本清单如实保留 P03.13–P03.16 全部技术、工具链、NDA 与实物验证阻塞项，严禁虚假闭环。

| 门禁 ID | 阻塞类别 | 具体阻塞内容与影响 | 解除条件 | 状态 |
|---|---|---|---|---|
| `G-EDA-01` | EDA 工具链缺失 | 沙箱无本地 `kicad-cli` / `pcbnew` / 嘉立创EDA / `STM32CubeMX` / `diamondc` / `ngspice`；P03.13 暴露的 `U1` DS14791 Figure 8 端接错、`M2–N5` CSI 未连接、`45/101` AF 不一致及 `26` 处跨层盲孔尚无原生 ERC/DRC 闭环 | 在具备真实 EDA + 原厂库的本机执行重建并导出原生 ERC/DRC 0 错日志 | `BLOCKED_TOOLCHAIN_MISSING` |
| `G-OPT-02` | NDA 与光学 RFQ | JBD Roadrunner II Polychrome (`0.18cc`) 与定制 30° 全彩树脂波导（单片 `≤1.9g`）缺正式 NDA 报价、光学机械公差图与单片实称重量 | 签署 NDA 获取正式 RFQ 与实样称重 | `BLOCKED_NDA_RFQ` |
| `G-AUD-03` | 声学 NDA | xMEMS Sycamore-W + Alta-S 缺正式单价、参考封装与声学腔体声阻验证 | 获取 xMEMS NDA 资料与样片评估 | `BLOCKED_NDA_RFQ` |
| `G-MEM-04` | 存储 POD NDA | `APS256XXN-OB9-WA` (WLCSP-24) 缺官方 POD 机械封装图与量产交期 | 代理商/原厂提供正式 POD | `BLOCKED_NDA_POD` |
| `G-BAT-05` | 电芯倍率与公差 | A1/A2 异形窄幅电芯（`45mAh + 2×105mAh`，需 `≥3C` 脉冲放电）缺定制厂 RFQ 与尺寸公差；A0 候选 `PL 401030` (`4.0×10.0×30.0mm`) 在 9.6mm 镜腿竖装下需实物核实电芯铝塑膜公差与热胀余量 | 电芯厂确认 3C 倍率规格书与实物公差 | `BLOCKED_BATTERY_SPEC` |
| `G-CAM-06` | 相机模组定制 | 眉心 12MP 超薄模组（水平像素 `≤4094px`，严禁 13MP 以守住 STM32N6 Pipe0 上限）缺模组厂定制 RFQ 与 FPC 弯折半径确认 | 模组厂确认 Sensor 型号、FPC 尺寸与报价 | `BLOCKED_RFQ` |
| `G-RF-07` | 射频与热实物 | `CYW43012` 双频天线（`2450AD14/2450DP14`）在 `PA12-CF/GF` 双料壳与镁锂内梁下的 S11/TRP/TIS 及整机表面温升未做 VNA 与热像仪实测 | A0/A1 样机完成后执行暗室 RF 与热像实测 | `BLOCKED_PHYSICAL_TEST` |
| `G-CAD-08` | 参数化 CAD 编译 | 沙箱无 `openscad` / `freecadcmd`，本次 44 固体 0 干涉由 Python AABB 脚本真实执行；STEP/STL 实体布尔曲面检查需在本地 CAD 运行 `ZYD_HALO_P03.16_Full_3D_Assembly.scad` | 本机 OpenSCAD/FreeCAD 渲染与导出 STEP 复检 | `BLOCKED_CAD_BINARY` |
