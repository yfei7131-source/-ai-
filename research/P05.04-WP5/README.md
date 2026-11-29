# ZYD HALO Rev 3.0 Route A · P05.04 WP5 工程验证

**NOT FOR FAB · 候选 · 未冻结**

工程基线 `b1de2bfa139dc5323bbb269958bb76528cd9e3ed`。输入核验见 `INPUT_VERIFICATION.json`。本包包含修订后的真实 OpenSCAD 工程、零件和关键位姿 STL、逐对碰撞证据、原生编译日志与 SHA256 清单。左、右折叠仍采用原同向倾斜轴。

原生合并批处理达到 600 秒超时。完成日志和网格复核见 ASSEMBLY_AUDIT.json，超时状态见 NATIVE_MERGE_ORCHESTRATION_TIMEOUT.json。stl/posed_components 的关键姿态 STL 保留各真实零件的边界面，组件可通过 POSED_COMPONENT_STL_INDEX.json 定位。各组件分别核对位姿、网格与表面面积，连续干涉验证使用同一组件数据。

## 历史干涉与 FPC

`HISTORICAL_18_PAIR_REPLAY.json` 逐项记录原 18 个正体积交叠、涉及的配置及修订体积。保留麦克风和扬声器尺寸，调整它们在镜腿中的位置并为麦克风在隔热片上开局部通道。后柱避开盖板密封轨。固定止挡只在光学预留的内侧交叠区开避让，实测止挡接触在 `DESIGNED_CONTACTS_AND_PIN_TIMING.json`。该文件列出定位配合、受控密封压缩和止挡末端接触的独立依据。

FPC 的材料坐标和原生实体保持同一来源。锚点增加径向开口和轴向桥面间隙。材料弧长、曲率、铜层应变和完整带材外边界回放见 `FPC_REGRESSION.json`。Gemini 的 0.30 mm 候选空间门槛用于完整实体的碰撞检查，旧 FPC 报告及材料失效门禁在上游记录中保留。

## 全局折叠证据

`FOLD_CCD.json` 是汇总。A0/A1 的逐对证明包括恒相对位姿、来自真实顶点的扫掠 AABB、同轴圆柱截面的三角面裁剪和实际三角面距离。A2 与 A1 的等价性使用 OpenSCAD 实例回读核对。右侧单有源配置另有左侧机械插片的差量检查，保留的同形件对沿用对应双有源证明。独立折叠、顺序路径和混合内部都属于左右 0°～90°配置域。顺序和同步路线与每个未解析区间的相交关系列在逐对证书。

区间近相切时使用 0.002 mm 数值裕量。刚体位移由真实网格的轴半径和旋转弦长界定。FPC 位移界对材料模型本身及其横截面法向求导，并使用原生 STL 的完整三角边界。碰撞见证证明某个具体姿态，所在区间的未证部分单列。每个适应性任务分别保存已证区域、未证区域及面积守恒，计算用尽、超时和最小区间未闭合均为 BLOCKED。

## 后脑环装拆

原先依赖短锁舌弯曲的方案改为真实 Z 向滑移锁舌、导轨和向上开口的锁座。双腿全开后将锁舌抬高 2.35 mm，镜腿后节向 +X 移 2 mm 后向下停放 18 mm，后脑环沿 +X 拉出 70 mm，再装回独立后节插片。安装使用反向路径。双有源和右侧单有源分别计算。源程序的操纵参数为 `WP5_LOCK_LIFT_MM`、`LEG_SLIDE_MM`、`WP5_LEG_DROP_MM`、`WP5_BAND_DRAW_MM`。限定路径的刚体运动、触点伸缩和密封减压逐阶段回放。28 个原生连接器／密封姿态用于网格读回。定位、拉拔锁闭、自由／工作／最大行程以及 DET 脱开顺序见专门证据。

当前行程和网格间距用于名义 CAD。刚性止口的轴向游隙超过既有 0.010 mm 密封间隙预算。夹紧预载、台架定位公差、插拔动作误差、锁止保持力及 DET 逐针最坏序差为 BLOCKED。电气功能沿用前置 ICD。

## 复现

在已安装依赖的 PowerShell 中设置 `$base` 为已校验解包的 WP2～WP4 工程，`$scad` 为 OpenSCAD 2021.01 的 `openscad.com`，`$scratch` 为现有的 ASCII 路径，`$result` 为新的结果目录。

```powershell
python tools/compile_wp5.py --base $base --openscad $scad --scratch $scratch --out $result --stages parts ports fpc instances master --jobs 7
python tools/wp5_ccd_collision_v2.py
python tools/wp5_ccd.py --base $base --validation $result --out $result --max-evals 18000 --pair-seconds 28 --variant-seconds 260
python tools/neck_trajectory.py --validation $result --out $result --max-evals 3600 --pair-seconds 8
python tools/wp5_regression.py --base $base --validation $result --out $result
python tools/wp5_pose_probe.py --validation $result --openscad $scad --scratch $scratch
python tools/export_placed_scenes.py --validation $result
python tools/wp5_closeout.py --base $base --validation $result
```

继承眼镜本体 50 g、A0 单套现金 3000 元、苹果级集成、01005 最小常规无源封装、禁止 008004、双目全彩透明 AR 预留和 G01～G12。现行门禁见 `BLOCKED.csv`，上游项目清单见 `upstream_evidence`。
