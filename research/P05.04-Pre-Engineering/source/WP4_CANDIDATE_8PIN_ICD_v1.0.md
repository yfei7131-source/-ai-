# WP4 候选 8-Pin 机电接口规范（WP4_CANDIDATE_8PIN_ICD_v1.0）

- **文档状态**：`CANDIDATE ICD / NOT FROZEN / NOT FOR FAB`
- **适用边界**：眼镜本体侧 8-Pin 连接器与线束全数计入眼镜本体 `≤ 50 g`；可拆卸 600 mAh 后脑环独立计重，成本单列按配置计入 A0 预算。

## 1. Pin6 冲突根治方案（消除 `I2C_SCL` / `NTC_10K` 复用）
- **历史冲突**：R3 将模拟热敏电阻 `NTC_10K` 与数字开漏总线 `I2C_SCL` 复用在同一 Pin6，会导致测温分压与 I2C 时钟双向破坏。
- **根治架构**：将 10 kΩ NTC 保留在 **600 mAh 后脑环内部**，直接接入后脑环内置电量计 **TI `BQ27427`**（9-pin DSBGA，原生支持外置 NTC 并通过 400 kHz I2C 上报温度/SoC/电压，[TI BQ27427](https://www.ti.com/lit/gpn/BQ27427)）或挂接 I2C 数字温感 **TI `TMP112NAIDRLR`**（SOT-563，`$0.565` QTY=1–99，[TI TMP112](https://www.ti.com/product/TMP112/part-details/TMP112NAIDRLR)），**跨接 8-Pin 接口不再传输模拟 NTC 信号**。

## 2. 候选 8-Pin 唯一无冲突映射表

| Pin | 信号名 | 电气类型 | 额定电流 / 电压 | 工程说明 |
|---:|---|---|---|---|
| **1** | `VBAT_EXT_1` | 电源输入/输出 | 1.5 A / 3.0–4.45 V | 后脑环供电正极 1（与 Pin2 并联实现 3.0 A 裕度） |
| **2** | `VBAT_EXT_2` | 电源输入/输出 | 1.5 A / 3.0–4.45 V | 后脑环供电正极 2（冗余载流，降低接触温升） |
| **3** | `GND_1` | 电源地 | 1.5 A / 0 V | 回流地 1 |
| **4** | `GND_2` | 电源地 | 1.5 A / 0 V | 回流地 2（低阻抗屏蔽参考） |
| **5** | `I2C_SDA` | 1.8 V 开漏数据 | < 5 mA / 1.8 V | 挂接后脑环 `BQ27427` 电量计 + 温度/在位身份读取 |
| **6** | `I2C_SCL` | **1.8 V 专用时钟** | < 5 mA / 1.8 V | **彻底移除 `NTC_10K` 冲突，单信号专用** |
| **7** | `DET_INT#` | 1.8 V 热插拔中断 | < 1 mA / 1.8 V | 短针设计（Last-Make / First-Break），拔出前提前通知降频切换至缓冲电 |
| **8** | `VBUS_5V_PASS` | 5 V 透传充电 | 1.0 A / 5.0 V | 透传直充预留（支持后脑环侧或底面直充协同） |

## 3. 真实微型 Pogo-Pin 选型约束与风险提示
- **公开规格核实**：主流市售 SMT/DIP 弹簧触点阵列最小标准间距为 **`1.27 mm`**（如 [CFE Pogo Pin](https://cfeconn.com/pogo-pin-connectors-2/) 1.27–3.0 mm 间距、1–5 A；[Mill-Max](https://www.mill-max.com/engineering-notebooks/spring-loaded-pogo-pins-connectors) 典型接触阻抗 `20 mΩ`、2–9 A @ `30°C` 温升、寿命最高 `100万次`）。
- **关键冲突预警（0.70 mm vs 1.27 mm）**：R3 假定的 `0.70 mm` 间距**低于标准市售 1.27 mm 阵列下限**，需定制模具/加工（CFE 定制需单独 RFQ 与 NRE，当前 **`BLOCKED_POGO_VENDOR_SPEC`**）。**推荐工程备选**：改用 **`1.27 mm` 间距 2×4 双排交错阵列**（外廓约 `5.08 × 2.54 mm`，可装入镜腿端面 `7.40 × 5.40 mm` 可用腔内），既可用标准现货又能大幅提升爬电距离与载流余量（修改需联动 WP3 8-Pin 密封槽）。
- **电气安全与电池 `BLOCKED` 项**：在取得绝缘体材料 CTI 组别、穿戴汗液环境污染等级（PD2/PD3）及实际 Pogo-Pin 规格书前，**IEC 62368-1 间隙/爬电合标性保持 `BLOCKED`**；600 mAh 定制电芯规格书、UN38.3/IEC62133 及 BMS 保护实测保持 **`BLOCKED`**。
