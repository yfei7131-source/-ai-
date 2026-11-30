# ZYD HALO Rev 3.0 Route A · WP5-R1 定向收口

**NOT FOR FAB · 候选 · 未冻结**

基线为 `c2ca67e2a1add8fd45769de9819a4fc9381cb715`。WP5 工程包及 Gemini WP6＋WP7 原包已校验。工程继续沿用之前的产品约束及 G01～G12。

## 止挡与 FPC

修订止挡相切面和靠近闭合端的局部根部边界。指令运动域仍为 0°～90°，两端各留出名义 0.70° 的刚性止挡余量。越过余量后的实体接触属于止挡功能。`FOLD_CCD.json` 及逐对证书保留原生网格证明和未解析区间。17-4PH H900 保留，量产角度公差和载荷资格继续标记。

继承 FPC 材料坐标和哈希相同的实体。局部净空、曲率、铜层应变、端点约束与自碰撞复查沿用真实材料坐标及网格。上游 18 对历史干涉在各自配置逐项回归。

## 后脑环和触点

两侧滑移锁舌保留粗保持功能，增加可沿 X 调整的捕获螺钉，在硬座上消除轴向间隙。拆装将螺钉后退 0.70 mm 纳入动作序列。锁止保持、扭矩控制、抗松及密封实际预载需进一步验证。名义挡止、调整包络和加工筛算详见 `R1_MECH_TOLERANCE_AND_READBACK.json`。

端口增加 Y/Z 引导面。Pin7 候选凹入量从 0.060 mm 增加到 0.180 mm，靶盘直径为 1.12 mm。名义触点行程和轴向接触顺序以原生探针复核。原厂宽公差下的排序、侧偏和预载仍待证明。接口的 VBAT、GND、I²C、DET 和 5V 功能保持。

Gemini 的建议依据加工能力复算。MJF 的原厂公差和最小壁厚无法覆盖局部导向。CNC 以 ±0.050 mm 作常规筛算，±0.025 mm 作对照。0.80 mm 截面替代建议一并复算，最坏压缩与填充仍需证据。当前 CAD 保留端口密封截面，夹紧和密封资格为 BLOCKED。成本与重量只记录本轮几何增量，正式实测与报价未取得。

## 原生装配

`tools/native_nef.py` 将实际 SCAD 编译为原生 CGAL Nef 子装配，按源码、编译器、实参和实例匹配复用缓存。按组读取并复合完整原生几何。中断后基于哈希和各组独立记录续跑。若原生合并状态存在阻塞，组件位姿网格和独立碰撞证书仍提供该姿态的工程几何。

在有 OpenSCAD 2021.01、带 CGAL 的 2026.11-RC0 及 Python 依赖的环境中，设置基线解包目录 `$base`、ASCII 工作目录 `$scratch`、结果目录 `$result`、`$scad` 和 `$scadCGAL`。运行下列工程入口。

```powershell
python tools/compile_wp5.py --base $base --openscad $scad --scratch $scratch --out $result --stages parts fpc instances ports
python tools/wp5_ccd.py --base $base --validation $result --out $result --pair-seconds 24 --variant-seconds 230
python tools/neck_trajectory.py --validation $result --out $result --pair-seconds 10
python tools/wp5_regression.py --base $base --validation $result --out $result
python tools/r1_evidence.py --base $base --run $result
python tools/native_nef.py --source $result --out $native --openscad $scadCGAL --priority $base --split-aft --jobs 7 --seconds 540
python tools/r1_closeout.py --base $base --run $result --native $native
```

本体 50 g、A0 现金 3000 元、苹果级集成、01005 最小常规无源封装、禁用 008004 和双目全彩透明 AR 预留全部继承。
