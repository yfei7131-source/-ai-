# P05.04 前置工程技术摘要与规格书来源（Tasks A–D）

- **状态**：`PRE-ENGINEERING TECHNICAL HANDOFF / NOT FROZEN / NOT FOR FAB`（GitHub `main` HEAD 实测维持 `7664797c8e09ed8db46172a7aede51d8af5be614`，`STATE.md` 未改动）

## 核心技术结论（供 WP2/WP3/WP4/WP5 直接继承）
1. **Task A（WP2 动态 FPC）**：
   - `wp2_fpc_constant_length_model.py` 验证 15.000 mm 恒长滚动 U 环全行程（91 态）弧长漂移 `0.0033% ≤ 0.5%`，含端点 `R_min = 1.5000 mm`，模拟双向表面误差 `0.001919 mm ≤ 0.005 mm`，需预留 `10.77 × 3.00 mm` 滚动松弛腔。
   - **关键叠层约束**：按 [IPC-2223](https://www.flexiblecircuit.com/wp-content/uploads/2026/06/Flexible_Circuit_Technologies_Design_Tips.pdf) 与 [DuPont Pyralux AP](https://www.bestfpc.com/news/dupont-flex-pcb-material.html)（无胶 PI + 压延 RA 铜），单层 RA 铜（`T ≈ 0.10 mm`）动态最小半径 `10×T = 1.00 mm`（`1.50 mm` 理论通过）；若为双层（`T ≈ 0.13 mm`，`15–20×T = 1.95–2.60 mm`）则 `1.50 mm` **不安全**，铰链弯折窗必须采用单层 RA 铜或分层非粘合结构。厂商叠层与 ≥50,000 次疲劳实测维持 `BLOCKED`。
2. **Task B（WP3 止挡与密封）**：
   - `wp3_stop_seal_wc_model.py` 基于 [ASTM A240 SUS304](https://gangsteel.net/product/Stainless/astma240/A240-Grade-304.html)（`σ_y ≥ 205 MPa`）核算：当前 `1.2×2.0 mm` 止挡耳根在操作扭矩 `0.25 N·m` 下安全系数 `2.84 ≥ 1.5`（通过），但在 `0.80 N·m` 滥用扭矩下剪切安全系数仅 `0.89 < 1.1`（**不达标**），后续 WP3 需将止挡耳根增厚至 `≥ 1.6 mm` 或增大力臂至 `≥ 3.1 mm`。
   - 基于 [EOS PA 2200 / JLC3DP PA12](https://jlc3dp.com/help/article/pa12-hp-nylon)（实测公差 `±0.30 mm`）与 [Parker ORD 5700](https://nianticseal.com/wp-content/uploads/2024/04/ORD-5700.pdf)（静态压缩 15%–30%、填充 70%–85%）最坏公差叠算：R3 `0.26×0.48 mm` 槽配 Ø0.35 mm O 圈在 SLS 公差下最坏最小压缩跌至 `-59.4%`、在精密模 `±0.02 mm` 下最坏填充达 `109.4%`（**均不通过**）；WP3 必须扩宽沟槽（精密模 `≥ 0.56 mm`）且 A0 SLS 样机需改用高压缩软硅胶垫或 CNC 嵌件。物理 IP65 维持 `BLOCKED`。
3. **Task C（WP4 机电接口）**：
   - 通过后脑环内集成 [TI BQ27427](https://www.ti.com/lit/gpn/BQ27427) / [TI TMP112NAIDRLR (`$0.565`)](https://www.ti.com/product/TMP112/part-details/TMP112NAIDRLR) 上报数字温度，彻底消除 Pin6 `I2C_SCL`/`NTC_10K` 冲突（见 `WP4_CANDIDATE_8PIN_ICD_v1.0.md`）。
   - 市售标准 SMT Pogo-Pin 最小间距为 `1.27 mm`（[CFE](https://cfeconn.com/pogo-pin-connectors-2/) / [Mill-Max](https://www.mill-max.com/engineering-notebooks/spring-loaded-pogo-pins-connectors)），建议评估 `1.27 mm` 2×4 阵列以避开 `0.70 mm` 定制 NRE；IEC 62368-1 合规、600 mAh 定制电芯与 UN38.3 维持 `BLOCKED`。
4. **Task D（WP5 碰撞算法修复）**：
   - `wp5_ccd_collision_v2.py` 彻底修复 V2.2.1 在 `max_evals` 或超时耗尽时未清空 `stack` 导致误报 `CERTIFIED_SAFE` 的缺陷，并强制断言 100% 构型空间面积守恒（误差 `≤ 3.73e-13`）。
   - 5 项回归测试全部实跑通过（见 `pre_engineering_test.log`）：`TEST_1` 无碰撞 `CERTIFIED_SAFE`、`TEST_2` 碰撞 `COLLISION_CONFIRMED`、`TEST_3` 临界接触 `UNRESOLVED_BLOCKED`、`TEST_4` 算力耗尽（`max_evals=50`）准确返回 `UNRESOLVED_BLOCKED (MAX_EVALS_EXCEEDED)`、`TEST_5` 超时（`0.5 ms`）准确返回 `UNRESOLVED_BLOCKED (TIMEOUT_EXCEEDED)`。**注：仅验证算法管线，非真实 98 件产品验证。**
