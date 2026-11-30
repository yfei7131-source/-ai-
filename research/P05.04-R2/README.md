# ZYD HALO Rev 3.0 Route A · P05.04-R2

**NOT FOR FAB / NOT FROZEN**  
工程锚点为 `3d68536f13e426a42287b13b1b207ff4f926f78d` 的 132 件原生 CAD。独立候选分支 `candidate/p05.04-r2-engineering-closure`。

## 工程入口

- `cad_scad/ZYD_HALO_P05.03_R3_Master_Assembly.scad` 为现有参数化原生主装配入口。保留 A0/A1/A2、双接口/仅右接口和后脑环开关。
- `ssot/R2_INTERFACE_INPUTS.json` 为 R2 几何输入。`tools/render_r2_inputs.py` 生成供 OpenSCAD 读取的参数，验证脚本从同一 JSON 取值。
- `ssot/P05.04_SHARED_ICD_v1.6_R2_CANDIDATE.json` 链接各零件、姿态矩阵、几何及工艺证据。`R2_BEFORE_AFTER.json` 和 `BLOCKED.csv` 记录实际差异与放行边界。
- `gemini_original/` 保留 Gemini R1 原始 ZIP。其 130 件和基于包围盒的 CoG、旧净重、旧汇总成本与现行基线不匹配。R2 只吸收可追溯的工艺能力、规格与价格参考，逐实例质量/成本从原生 STL、姿态和原 BOM 重新生成。

使用 Python 3.12、`requirements.txt`、OpenSCAD 2021.01 及具备 `.nef3` 支持的 OpenSCAD 2026.11-RC0。以下命令在本候选目录执行。将 `$base` 指向验过 SHA256SUMS 的 R1 解包目录，`$run` 与 `$native` 指向新输出目录，`$scratch` 指向可用的 ASCII 路径。

```powershell
python tools/render_r2_inputs.py --check
python tools/compile_wp5.py --base $base --out $run --openscad $scad --scratch $scratch --stages instances parts fpc ports
python tools/wp5_ccd.py --base $base --validation $run --out $run --pair-seconds 24 --variant-seconds 330
python tools/neck_trajectory.py --validation $run --out $run --pair-seconds 14
python tools/wp5_regression.py --base $base --validation $run --out $run
python tools/r2_native_fixture.py --run $run --openscad $scad --scratch $scratch
python tools/r2_tolerances.py --base $base --run $run
python tools/native_nef.py --source $run --out $native --openscad $scadCGAL --split-aft --jobs 7 --seconds 620
python tools/r2_closeout.py --base $base --run $run --native $native
python tools/r2_mass_cost.py --geometry $run --poses ssot/R2_POSE_MATRICES.json --parts-ssot ssot/R2_PART_GEOMETRY.json --wp7-bom $wp7BOM --fpc-manifest ssot/mass_cost_evidence/R1_FPC_SHA256SUMS.txt --out $mass
python tools/r2_catalog.py --base $base --run $run
```

名义连续碰撞使用真实三角网格、FCL 距离、保守运动界以及实体验证。名义通过与实际工艺资格采用各自的证据。靶钮深度需逐针量规或实际量测设定，且需要供应商确认来料散差、互换性、受载挠曲和耐磨性。WC 与 RSS 的假设及证据等级随包交付。

延续本体≤50 g、A0 QTY=1 实付现金≤3000 元、苹果级集成、01005 底线、禁用 008004、双目全彩透明 AR 完整预留和 G01～G12。历史 GATE-01～08 和其下技术门禁继续生效。
