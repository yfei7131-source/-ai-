# ZYD HALO Rev 3.0 Route A · P05.04 WP1

**2026-11-30 · 研究工程交付 · 未冻结 · NOT FOR FAB**

原始 R3 为 131,513 字节、110 条目。SHA256 与历史独立审查一致。两份恢复副本同哈希，归档一份。V2.2.1 和 WP7 分别通过包内 5/5、3/3 项 SHA256 校验。三份 ZIP 均经远端提交回读校验。V2.2 的本地原包 6/6 项 SHA256 校验通过。研究仓快进保留同日新增的前置工程归档和审查。其 1.27 mm 2×4 触点方案仍为候选，WP1 CAD 依据 R3 的 0.70 mm 单排几何。

- [输入原件与 SHA256](https://github.com/yfei7131-source/-ai-/blob/5ead47176a226ee933dce99e4bd368bed732b05f/research/P05.04_INPUT_ARCHIVE.md)
- [V2.2 独立审查](https://github.com/yfei7131-source/-ai-/blob/7664797c8e09ed8db46172a7aede51d8af5be614/research/P05.04-V2.2/GPT_INDEPENDENT_REVIEW.md)
- [前置工程独立复核](https://github.com/yfei7131-source/-ai-/blob/2b63ac327ffb8a708552d1de9383981eaba1a903/research/P05.04-Pre-Engineering/review/GPT_INDEPENDENT_REVIEW.md)

## 实际验收

| 项目 | 观测值 |
|---|---|
| R3 A0 双腿 90° 基线 | 343 条 WARNING 和 1 条 EXPORT-WARNING。普通模式退出码 0，严格模式退出码 1 |
| WP1 A0 同姿态 | 作用域相关警告由 342 条降至 0，保留 2 条装配 C 类警告 |
| 单件严格导出 | 98/98。WARNING、ERROR、无效法向、退化面、重复面、非流形边与非流形点均为 0 |
| 单件体积与封闭性 | 98/98 封闭且绕序一致。各壳体有向体积为正，逐文件体积 0.050003–3435.019728 mm³ |
| 关键尺寸反测 | 铰链销及双侧耳端部圆环的中心、直径、轴向位置与径向拟合最大偏差 0.004398 mm。FPC 在 0/45/90° 投影边界最大偏差 0.000043 mm。判据为 0.01 mm |
| 装配逐实例 | A0/A1/A2 各 0°、45°、90° 双侧同步态，合计 744/744。每个姿态分别有 78/85/85 个实例。刚体变换边界与原生输出最大偏差 0.000008 mm |
| 装配 C 类告警 | 18 条，9 态均完成逐行复现与接缝配对。合并 STL 用于装配拓扑诊断 |
| 合并 STL 退化面 | 三种形态的 0° 合并 STL 各有 4 个共线三角面和 4 个零记录法向。45° 和 90° 的退化面均为 0 |

工具为 OpenSCAD 2021.01（Windows 原生 CGAL）、Python 3.12.16、NumPy 2.2.6、trimesh 4.7.4。网格检查以相同坐标索引顶点，面积阈值为 1e-12 mm²。逐独立壳体检查边关联、顶点邻面、有向体积及 STL 法向。每个装配实例另经主装配选择器单独导出并检查位姿、边界、网格与体积。A1 和 A2 延用 R3 共同的 A1_A2 几何，分别实际编译。两者逐姿态的实例、矩阵与三角形集合均一致。

## 整改与接缝复现

- 保留 R3 主装配入口、零件编号和维修参数。HNG-PIN/FIX/MOV、FPC-DYN-FLEX 改为显式接收铰链坐标及相关参数。共享接口库为两侧触点使用同一组 R3 名义尺寸。
- R3 中 90 个可用单件在前后构建中的 STL 边界一一相同，有向体积差小于 1e-8 mm³。其余 8 件原导出存在作用域警告，修订后的完整几何、位姿和尺寸见逐件审计。布尔偏移为 0。源码补丁已验证正反向应用后文件逐字节匹配。
- 每侧 LID_TMP/LEG_BAT_SHL 和 SHL_TMP/LEG_BAT_LID 在局部 x=86.20 mm、y=±65.25 mm 沿边相接。四对逐姿态复现内核和导出告警。仅在诊断对照中省略四个电池舱壳/盖后，九态告警均消失。
- 0° 的退化面位于盖板与卡扣的共面边界 y=±65.25 mm、z≈−3.70 mm。仅在诊断对照中省略两侧卡扣后，退化面消失，接缝告警保留。交付保留实际装配、原始网格与日志。下游使用 ICD 的独立零件及 4×4 位姿矩阵，动态 FPC 使用相应姿态的原生网格。
- R3 既有电子件外形按原模型保留。供应商实体与性能证据按历史门禁处理。

## 工程包文件

| 文件 | 内容 |
|---|---|
| cad_scad/ | 完整可编辑 SCAD 工程及参数回读入口 |
| stl/parts/ | 98 个严格导出的单件 STL |
| stl/fpc_pose/ | 4 个非零角度动态 FPC 网格 |
| stl/master/ | 9 个合并装配诊断 STL |
| ssot/P05.04_SHARED_ICD_v1.0.json | 未冻结接口候选。源文件与网格哈希、三轴、轴销与轴孔、FPC、8-Pin、相关壳/盖/止挡/锚点的尺寸和变换矩阵 |
| ssot/part_dimensions.csv | 98 件实测外廓尺寸 |
| WP1_OPENSCAD_AUDIT.json | 运行汇总。基线、零件和装配的详细量测另见对应 AUDIT JSON |
| WP1_ASSEMBLY_WARNINGS.csv | 逐告警行、零件对和复现日志 |
| WP1_CONTACT_REPLAYS.json | 原生配对与对照结果 |
| logs/ | 原始 stdout 和 stderr。Windows 版 CLI 诊断实际出现在 stdout |
| WP1_BOOLEAN_REPAIR_LOG.csv | 逐件源码、网格和体积变化 |
| WP1_CAD_R3_to_WP1.patch | 从 R3 到 WP1 的可应用源码差异 |
| WP1_R3_INGESTION_SHA256.txt、SHA256SUMS.txt | 原件条目哈希、工程包内容哈希 |

审计中的临时 wrapper 与 STL 路径记录实际调用。交付 STL 以包内相对路径标识。原生 STL 的 SHA256 绑定本次交付字节。CGAL 面序可在重跑时变化，几何复核使用实际网格和数值判据。

## 复跑

使用 Python 3.12 与 OpenSCAD 2021.01。Windows 使用发行包中的 openscad.com。取回已归档的 R3 原包，在新目录中运行。

~~~~powershell
python -m pip install -r requirements.txt
python verify_openscad_p0504.py --openscad 'C:\tools\OpenSCAD\openscad.com' --original-r3 'C:\inputs\ZYD_HALO_Rev3_RouteA_P05.03_R3_Final_Closure_Package.zip' --out '.\wp1-replay' --jobs 6
python package_wp1.py verify 'ZYD_HALO_P05.04_WP1_Engineering_Package.zip'
~~~~

OpenSCAD Windows x64 便携包的实测 SHA256 为 fb0caabf5bbc89f8f2f80c10b79ae64d697aaff6efd58b2756f5d6270edb7ba7，与官方发布值一致。[官方发行包校验值](https://files.openscad.org/OpenSCAD-2021.01-x86-64.zip.sha256)

## 约束与门禁

眼镜本体含本体侧接口及线束，质量上限 50 g。可拆卸 600 mAh 后脑环独立计重并按配置计入 A0 QTY=1 实际现金 3,000 元上限。继承苹果级集成度、01005 最小无源、禁用 008004、最终双目透明全彩 AR、A0 空间及接口预留与 G01–G12。

本次为 WP1 原件与工具链提供实测证据。候选共享 ICD 待审。完整碰撞、FPC 恒长与寿命、止挡载荷、密封/IP65、8-Pin 电气及供应商规格、公差、质量和 WP7 的 A0 实际现金门禁按历史状态保留。历史状态和本轮证据见 WP1_INHERITED_BLOCKERS.csv。交付范围为 WP1 与原件归档，状态为 NOT FOR FAB。

- [产品硬约束](https://github.com/yfei7131-source/-ai-/blob/7664797c8e09ed8db46172a7aede51d8af5be614/docs/DESIGN_REQUIREMENTS.md)
- [历史门禁](https://github.com/yfei7131-source/-ai-/blob/7664797c8e09ed8db46172a7aede51d8af5be614/docs/TECHNICAL_GATES.md)
