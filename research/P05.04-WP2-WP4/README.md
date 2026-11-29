# ZYD HALO Rev 3.0 Route A · P05.04 WP2～WP4 工程整合

**NOT FOR FAB · 候选 · 未冻结**

工程基线为 `1f1884726044d0d1ff5012e5d57e06011207c137`。输入为 WP2＋WP3 已验证工程包、共享 ICD v1.2 和 Gemini WP4 原始 ZIP。输入记录列明上游 SHA256 和逐项校验数量。

## CAD

打开 `cad_scad/ZYD_HALO_P05.03_R3_Master_Assembly.scad`。主装配按原右手坐标系，+X 向耳后、+Y 向佩戴者右侧、+Z 向上。选择 `VARIANT` 为 A0、A1 或 A2。左右折叠角独立，0°～90°沿原同向倾斜轴。默认 `PORT_MODE="DUAL"`。选 `"RIGHT_ONLY"` 可对比左侧保留机械接口的方案。两腿就位且全开时可设 `BAND_ATTACHED=true`，包含两颗既有镜腿电芯和独立后脑环。后脑环安装方案通过可换薄靶插片、侧向槽与锁扣带出线束。端口有实体锁舌与座。短锁舌的弹性筛算不支持按压即释放的结论，完整解锁行程、保持力和带电互锁均为 BLOCKED。

`stl/parts` 提供原生或按源依赖与网格哈希继承的单件。`stl/fpc_pose` 提供左右 0°～90°每 3° 的原生实体。`stl/master` 提供 A0/A1/A2 的 0°/45°/90°原生合并预览及接口方案对比。每个主装配的组成、姿态、日志与缺陷坐标在 `ASSEMBLY_AUDIT.json`，逐零件体积交叠另见 `INTERFERENCE.json`。预览 STL 的拓扑结果和逐零件干涉结果按实际记录，两者都纳入验收。离散折叠样本不构成任意独立角度或装拆轨迹证明。

## WP2 材料与边界

`fpc_material.py` 从 15 mm 中性层材料坐标求解幅值并生成 SCAD 与 SSOT。带宽沿共享铰链轴，两个中性面边缘使用相同的材料弧长坐标。候选对称叠层为 25/12/12/12/25 μm 的 PI/粘结/压延铜/粘结/PI，名义总厚 86 μm。铜表面的估算应变是曲率乘离中性面距离。它与上游三维边缘长度差是两种量。实际铜路图样、夹持、动态形状平衡、疲劳、附件强度和佩戴外形保留 BLOCKED。当前空间候选把走带移到同轴铰链下侧，有实体夹持件、路径护座和保留原轴线的加长带头销。

## WP3＋WP4 接口

Mill-Max 型号 855-22-008-30-004101 使用 1.27 mm 2×4 阵列。原厂图名义壳体 Y×Z 为 3.048×5.461 mm。原厂自由、全压及行程与候选工作高分别列在 `ssot/WP4_INTERFACE_PARAMETERS.json`。机械模型包含壳、0950 接触组件自由/工作/全压三态、封闭槽、轴向定位、薄靶板及八个触点、带键薄靶支架与有源/无源端。标准配对件作为轴深对比独立输出。PCB 体和器件为机械封装候选，电路功能来自前置接口定义。现有 VBAT/GND、I²C、DET、独立 5 V 透传及各光学预留继续适用。

`ENVIRONMENT_AND_POWER.json` 记录连接器公差及 DET 序差、密封温度敏感性和电芯负载。保留盖板原 0.465×0.790 mm 槽，端口采用 0.465×0.776 mm 槽，两处自由截面为 0.600 mm。制造精度、胶料、老化和实体 IP65 仍需证据。现有 WP3 止挡几何保留，超行程干涉回归、截面负载和锁扣接合见 `WP3_MECHANICAL_READBACK.json`。候选 Jauch 600 mAh 电芯的连续放电 0.60 A 小于前置 A1/A2 的 2.65 W 极端脉冲工况在 3.2 V 理想转换下的 0.828 A。原厂持续限值无法证明本机脉冲供电。电源资格、缓冲分担和保护行为维持 BLOCKED。

## 复现

在 PowerShell 中设置 `$scad`（OpenSCAD 2021.01 的 openscad.com）、`$base`（已比对 SHA256 解包的 WP2＋WP3 包）、`$gemini`（已核验的 Gemini 原包解包目录）、`$scratch`（现有的 ASCII 路径）和 `$review`（尚未创建的结果目录）。依赖版本在 `requirements.txt`。逐件原样截获 stdout/stderr，单独读回含隐蔽内壳的合并网格。脚本验证真实命令与 mesh SHA，保留所有诊断。

```powershell
python tools/fpc_material.py
python tools/cad_readback.py --openscad $scad --scratch $scratch --base $base --gemini $gemini
python tools/verify_native.py --openscad $scad --scratch $scratch --base $base --out $review --jobs 6
python tools/verify_fit.py --base $base --out $review
python tools/make_evidence.py --base $base --gemini $gemini --out $review
```

## 关键资料

- [Mill-Max 855 精确料号尺寸和标准公差](https://www.farnell.com/datasheets/4127768.pdf)
- [Mill-Max 0950 原厂接触组件图](https://www.mouser.com/datasheet/2/273/Mill_Max_0950_0_15_20_64_14_11_0_DSL-3371731.pdf)
- [Mill-Max 855/857 系列官方应用资料](https://www.mill-max.com/sites/default/files/external/assets/2023-12/pr709_-_low_profile_.050_spring-loaded_contacts_ms.pdf)
- [Jauch LP503040JH 原厂规格与保护参数](https://www.jauch.com/downloadfile/5bf529d2b6c3061ac0d91eb97d1d37b22/matd_246508_20200507_600mah_-_lp503040jh_1s1p_2_wire_50mm.pdf)

沿用本体 ≤50 g、A0 单套现金 ≤3000 元、苹果级集成目标、01005 最小常规无源封装、禁止 008004、双目全彩透明 AR 预留和 G01～G12。候选状态与旧门禁详见 `BLOCKED.csv` 及上游清单。
