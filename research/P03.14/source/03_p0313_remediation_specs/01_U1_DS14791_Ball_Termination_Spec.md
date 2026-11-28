# P03.13 遗留技术问题原厂整改规范 A：STM32N657A0H3Q (VFBGA169) 逐球与 101 项 AF 对齐规范

- **原厂依据**: [ST DS14791 (STM32N657A0 Datasheet)](https://www.st.com/resource/en/datasheet/stm32n657a0.pdf) Figure 8 (VFBGA169 Ballout) & [ST AN5967](https://www.st.com/resource/en/application_note/an5967-getting-started-with-hardware-development-for-stm32n6-mcus-stmicroelectronics.pdf)
- **使用方式**: 本规范为 **桌面原生 KiCad 8 / EasyEDA Pro / STM32CubeMX 录入依据**（本次不生成未经验证的原理图/PCB）。

## 1. `audit_gate.py` 检出的 U1 致命球位错配原厂修正表

| 球位 | ST DS14791 官方定义 | P03.12 错误连接 | P03.14 原厂合规接法（AN5967） | 电气风险消除说明 |
| :--- | :--- | :--- | :--- | :--- |
| **A1** | `PDR_ON` | `GND` | 接 **`VDD_1V8_AON`**（使能内部掉电复位监控） | 接 GND 会关闭内部 PDR 并引发上电不确定态 |
| **A2** | `NC` | `VDD_1V8_DIG` | 严格 **`NO_CONNECT (DNC)`** | 严禁将芯片内部 NC 球接电源轨 |
| **A3** | `OTG2_HSDM` | `GND` | 未用 USB2 HS 时 **悬空 `NO_CONNECT`** | 接 GND 违反 USB PHY 焊盘电气规范 |
| **D3** | `BOOT0` | `VDD_1V8_DIG` | **`10 kΩ (01005)` 下拉至 `GND`** + 测试点 | 强拉 1.8V 会锁死进系统 Bootloader 无法从 XSPI 启动 |
| **E4** | `NRST` | `VDD_1V8_DIG` | **`100 nF (01005)` 对地 + `10 kΩ (01005)` 上拉至 `VDD_1V8_AON`** + SWD 复位 | 强拉 1.8V 导致无法硬件复位与调试器连接 |
| **E5** | `VSSAON` | `VDD_CORE_0V81` | **直接单点星形接 `GND`** | **致命错误修复**：P03.12 将模拟常开地短接至 0.81V 内核电源！ |
| **E7** | `VDDCORE` | `VDD_CORE_0V81` | 接 `VDD_CORE_0V81` (`U16 TPS62826DMQR` 3A) + 就近 01005/0201 去耦 | 合规，需按 AN5967 补齐全部 VDDCORE/VSS 球位去耦 |
| **M2/N2** | `CSI_D1N / CSI_D1P` | 空网 (`null`) | 100 Ω 差分对直连 `J1`（眉心 12MP CIS 通道 1） | 解除 CSI 空网报错 |
| **M3/N3** | `CSI_CKN / CSI_CKP` | 空网 (`null`) | 100 Ω 差分对直连 `J1`（眉心 12MP CIS 时钟） | 完整补齐 2-Lane MIPI CSI-2 |
| **M4/N4** | `CSI_D0N / CSI_D0P` | 空网 (`null`) | 100 Ω 差分对直连 `J1`（眉心 12MP CIS 通道 0） | 完整补齐 2-Lane MIPI CSI-2 |
| **N5** | `CSI_REXT` | 空网 (`null`) | **`200 Ω 1% (01005)` 精密电阻接地 (`GND`)** | ST AN5967 强制 CSI PHY 基准电阻 |

## 2. 101 项 AF 网名与 66 器件实例一致性规则（消除 56 项失配）

1. **严格同名字典**：在原生 EDA 原理图中，`U1` 的全部 101 颗信号球网络名必须与 `P03.12_STM32N657A0H3Q_VFBGA169_Ball_AF_Map.csv` 的 `Assigned_Signal` 字段逐字符一致（例如 `K1/D10/A11/L7` 在 MCU 侧命名 `SPI2_SCK / SPI2_MISO / SPI2_MOSI / SPI2_NSS`，经 `U18` 电平转换后再命名 `SPI2_SD_SCK_3V3` 等），以消除 4 项 SPI2 命名偏差。
2. **补齐 52 项未连线 AF**：在原生原理图中补全 `LTDC_R3..B7` (16 线至 `J1`)、`USB1_OTG_HS_DM/DP/ID/TXRTUNE` (4 线)、`DEBUG_JTMS-SWDIO/JTCK-SWCLK` (2 线至测试点)、`RCC_OSC_IN/OUT` (至 `Y1 48MHz`)、`RCC_OSC32_IN/OUT` (32.768kHz)、`IMU_INT1`、`USART1_RTS/CTS`、`SAI1_MCLK_A`、`PWR_KEY_WKUP3`、`PMIC_INT_N`、`PRIVACY_SW_STAT`、`CAM_RESET_XSHUT` 及 `FPGA_SSPI_*` (3 线)，使 `audit_gate.py` 达成 **101/101** 精确匹配。
3. **66 器件全实例化**：原生原理图必须包含 PCB1 (36) + PCB2 (30) 全部 **66 颗器件**（使用原厂完整符号库，含全部 01005 阻容与未连接引脚的 `no_connect` 显式标记），确保原生导出网表 0 悬空焊盘。
