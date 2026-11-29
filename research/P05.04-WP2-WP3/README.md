# ZYD HALO Rev 3.0 Route A · P05.04 WP2＋WP3

**2026-11-30 · 候选 CAD · 未冻结 · NOT FOR FAB**

工程从研究仓的 WP1 提交 615d6dabe6046790b96201b55403ee8cd26dba5c 继承。WP1 工程包的 2,244 个清单条目、ICD 协调包的 6 个条目和前置工程包的 7 个条目均通过 SHA256 及 ZIP CRC 校验。针对改动域实际复跑 18 个 WP1 单件和 9 个 WP1 装配状态，复现 18 条警告和每个 0° 合并 STL 的 4 个退化面。交付模型中 24 个受影响零件重新严格编译，74 个其余零件直接继承已校验的 WP1 STL 字节。

## WP2 三维动态 FPC

- 沿用实测左右枢轴与固定、移动端点。根据样条端点方向更新两侧锚点夹口。FPC 是由 2.00 mm 宽、0.12 mm 厚矩形截面扫掠得到的封闭实体，采用左右独立的三维控制点。OpenSCAD 及 Python 都由 FPC_PATH_SSOT.json 生成。夹口出口坐标及方向在候选 ICD 中逐侧列出。
- 双侧各按 0.25° 抽样，共 722 个几何状态。15.00 mm 中性线最大绝对长度误差 0.001679 mm，约 0.0112%。计入两个端点和样条节点的最小曲率半径为 1.531 mm。使用实际零件三角网格检查，最小净空为 0.327 mm，采样中未检出 FPC 与硬件或两侧锚点的相交。
- 每隔 1° 独立生成原生实体，共 182 个严格 STL。原生与 Python 重建曲面的最大误差不超过 0.000004 mm。相同三角面对应关系的完整曲面误差由顶点最大误差上界给出。离散非邻接条带相交检测为 0。原 WP1 Bézier 曲线由相同长度积分法复核，结果在 BEFORE_AFTER_QUANTITATIVE.json。
- 矩形截面的几何映射显示，最不利的局部边缘长度与对应中性线段长度相差约 65%。该量是几何指标。实际叠层、可展性、应变和耐久仍为 BLOCKED。0.25° 同步扫掠是采样证据，双腿任意独立轨迹的连续碰撞验证仍为 BLOCKED。

## WP3 铰链、盖板与密封

- WP1 原生 STL 的三角面与实体相交体积检查显示，镜像左轴在 30°–90° 抽样范围内引入跨腿重叠，最大各对相交体积之和 534.307 mm³。选择同向倾斜轴，左侧上缘加工局部止挡扫掠槽。该对比覆盖 A0 与 R3 共享 A1/A2 结构中的已列举承力件。
- 新挡块、转子凸耳、支撑根部和键座均在 SCAD 中建模。两侧在 0° 与 90° 的名义接触已用 STL 量化。反向超程 −1° 和折叠超程 91° 检出约 0.354 mm³ 实体相交。区间内部每 0.25° 抽样未检出大于 0.0001 mm³ 的止挡对重叠。止挡与镜腿壳、盖板在整数角度的目标接触检查无正体积相交。
- 加强后的最弱截面在 0.80 N·m 过开筛算下，若材料实测 0.2% 屈服强度达到 1,100 MPa，模型安全系数约 1.15。模型采用候选 17-4PH H900、双轴弯曲、剪切和 1.45 估计应力集中系数。紧固与键座受力、材料证明、应力集中、整机载荷及破坏试验仍为 BLOCKED。[ATI 17-4PH 材料数据](https://www.atimaterials.com/Products/Documents/datasheets/stainless-specialty-steel/precipitationhardening/ati_17-4_tds_en_v2.pdf)
- 盖板采用独立卡扣、配对安装槽和连续圆角密封槽。槽深 0.465 mm，宽 0.790 mm，候选密封截面 Ø0.600 mm。候选精密公差叠加下，压缩 17.80–25.41%，填充 70.46–82.35%，卡扣槽最小尺寸间隙 0.030 mm。加入环境直径敏感性后，最低填充 68.37%，低于 70% 目标。工艺、材料老化、卡扣力和物理 IP65 继续 BLOCKED。密封实体是按面积守恒的压缩轮廓，材料受力使用单独的待验证模型。[Parker O-Ring Handbook](https://www.parker.com/content/dam/Parker-com/Literature/O-Ring-Division-Literature/ORD-5700.pdf?BtThxW=gAjJMV)
- 前后舱接缝采用局部边角退让，盖板使用独立卡扣安装槽。A0 后舱接缝和定位销座额外复现了零厚度相切，使用尾舱始端局部退让以及 Ø1.0 mm 定位销座机械避让处理。最终 A0/A1/A2 × 0°/45°/90° 九个原生合并 STL 均为 0 条告警及 0 个退化面。配对复跑和完整日志随包提供。零件 ID 和所有装配实例保留。

九态合并 STL 的每个闭合壳体绕序一致。各姿态有 4 个负有向体积的内腔壳，经逐顶点包含及三角面不相交检查，均完整位于外壳内部。详见 ASSEMBLY_CAVITIES.json。

## 共享接口和工程范围

保留 WP4 电源及充电功能、实际 8-Pin 机电包络、板端壳体与触点 CAD。定位销座避让位于现有 6.0 mm 高连接器包络外。v1.1 协调包的 Pin1/2、Pin8 定义与原 WP4 候选在电源功能上冲突，保持待确认。只保留 1.27 mm 2×4 候选区域，器件料号、工作高度及 8-Pin 最终密封尺寸等待 Gemini 的实物接口数据。盖板密封与 8-Pin 密封为两个独立接口。

本次以完整可编辑 SCAD、STL 和候选 ICD v1.2 交付。保留眼镜本体 50 g、A0 单套实际现金 ¥3,000、苹果级集成度、最小常规无源封装 01005、禁用 008004、双目全彩透明 AR 预留及 G01–G12。600 mAh 可拆后脑环独立计重并按配置计入预算。历史门禁及本轮未关闭项随包交接。NOT FOR FAB。

## 文件与复跑

| 路径 | 内容 |
|---|---|
| cad_scad/ | 真实 CAD 工程。主入口沿用 ZYD_HALO_P05.03_R3_Master_Assembly.scad |
| stl/parts/ | 98 个独立零件 |
| stl/fpc_pose/ | 左右侧 0°–90° 每整数角度的 182 个原生 FPC 实体 |
| stl/master/ | 9 个主装配原生合并 STL |
| ssot/ | 可复跑的 FPC 控制点、零件尺寸、候选共享 ICD 和网格绑定 |
| logs/、baseline_regression/、evidence/ | 实际原始运行日志、WP1 关键回归、候选轴比较及求解记录 |
| WP1_to_WP2_WP3_CAD.patch | 源码差异，已验证正反向应用逐字节对应 |
| BEFORE_AFTER_QUANTITATIVE.json | 整改前后量测、物理接触复核及未关闭状态 |
| BLOCKED.csv、WP1_INHERITED_BLOCKERS.csv | 本轮与历史门禁 |
| SHA256SUMS.txt | 包内逐文件哈希 |

在 Python 3.12 环境安装 requirements.txt 并使用原生 OpenSCAD 2021.01。Windows 使用 openscad.com。将 WP1 包、ICD 协调原包和 OpenSCAD 位置替换为实际路径。

~~~~powershell
python -m pip install -r requirements.txt
python tools/replay_wp1_key_geometry.py --wp1-package WP1.zip --openscad C:\tools\openscad.com --out wp1-replay
python tools/verify_wp23.py --wp1-package WP1.zip --icd-package Coordination.zip --openscad C:\tools\openscad.com --out wp23-replay
python tools/wp3_fit_audit.py --validation wp23-replay --ssot ssot/FPC_PATH_SSOT.json
python tools/package_wp23.py verify ZYD_HALO_P05.04_WP2_WP3_Engineering_Package.zip
~~~~

FPC 候选 SCAD 表由 tools/fpc_model.py 读取同一个 JSON 生成。若重跑求解，在单独空目录放入 solver_inputs 下的两份初值，执行 tools/solve_clearance.py 两次，参数分别为 1 105 1 .33 85 和 -1 105 1 .33 85。输出的左右表经 fpc_model.py 的 --right、--left、--coord 选项重建 JSON 和 SCAD。折叠插值分段时重算端点以绑定实际铰链旋转。

- [WP1 已核验工程](https://github.com/yfei7131-source/-ai-/tree/615d6dabe6046790b96201b55403ee8cd26dba5c/research/P05.04-WP1)
- [前置工程独立审查](https://github.com/yfei7131-source/-ai-/blob/2b63ac327ffb8a708552d1de9383981eaba1a903/research/P05.04-Pre-Engineering/review/GPT_INDEPENDENT_REVIEW.md)
