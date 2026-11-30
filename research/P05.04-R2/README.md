# ZYD HALO Rev 3.0 Route A · P05.04-R2.1

**P05 最终机械研究收口 · NOT FOR FAB / NOT FROZEN**

基线 `2be1098d5180746a4fd106977599b63aa90d71e0` · 候选分支 `candidate/p05.04-r2.1-final-research-closure`

| 入口 | 内容 |
|---|---|
| `cad_scad/ZYD_HALO_P05.03_R3_Master_Assembly.scad` | 132 件原生参数化零件及主装配。含 A0/A1/A2、双接口/仅右接口和后脑环开关 |
| `ssot/P05.04_SHARED_ICD_v1.7_R2.1_CANDIDATE.json` | 当前接口、姿态、保护包络和约束。P05.04-R2.1 几何输入为 `ssot/R2_INTERFACE_INPUTS.json` |
| `R2_1_CLOSURE_EVIDENCE.json` | R2/R2.1 数据对照、连续碰撞、装配/治具原生读回、光学预留和 G01–G12 保留证据 |
| `docs/P05_MANUFACTURING_AND_INSPECTION.md` | 材料、候选尺寸/公差、基准、装配及检验 |
| `supplier_evidence/`、`gemini_original/` | Gemini R2 附件、独立来源核查与原 Gemini R1 字节存档 |
| `mass/`、`BLOCKED.csv` | 逐实例质量/重心、QTY=1 成本账册、增量及未关闭门禁清单 |

R2.1 将槽填充控制在规定范围并加厚内槽壁，普通工艺的压缩边界仍需筛选。DET 深度、靶面行程和导向得到修订，库存公差尾部仍须拒收。FPC 锚座的名义动态间隙及按原叠差推得的局部最坏净空有独立连续证据。折叠端止挡提前，原生刚性终端覆盖受控功能角区间。普通 CNC 的独立止挡公差、装配力、疲劳、过行程 FPC 实物表现和环境资格保持 BLOCKED。机身≤50 g、A0 QTY=1 ≤¥3000、苹果级集成、01005 最小及禁用 008004、本体双目全彩透明 AR 空间/接口/走线预留、G01–G12 均继承。所有 P05 关闭结论限研究阶段。

## 复现入口

先逐项校验包内 `SHA256SUMS.txt`。完整增量复现使用 [已审核的 R2 工程包](https://github.com/yfei7131-source/-ai-/blob/2be1098d5180746a4fd106977599b63aa90d71e0/research/P05.04-R2/ZYD_HALO_P05.04_R2_Engineering_Closure_Package.zip)。其 SHA256 为 `2b8a9eafdd2d9be60769acf455af2fbd86ff0032224a892deb46e3d99ef90a44`。将该 ZIP 放在工程入口目录并解包到 `$base`。使用 Python 3.12 及 `requirements.txt`，`$scad` 为 OpenSCAD 2021.01，`$scadCGAL` 为支持 CGAL .nef3 的 OpenSCAD 2026.11-RC0。路径 `$run`、`$native`、`$scratch` 和 `$out` 使用独立的空白输出位置。OpenSCAD 路径有 Unicode 时使用 ASCII 临时目录。

```powershell
python tools/render_r2_inputs.py --check
python tools/compile_wp5.py --base $base --out $run --openscad $scad --scratch $scratch --stages instances parts fpc ports
python tools/wp5_ccd.py --base $base --validation $run --out $run --pair-seconds 24 --variant-seconds 330
python tools/neck_trajectory.py --validation $run --out $run --pair-seconds 14
python tools/wp5_regression.py --base $base --validation $run --out $run
python tools/r2_native_fixture.py --run $run --openscad $scad --scratch $scratch
python tools/r21_stop_guard.py --run $run
python tools/r2_tolerances.py --base upstream_evidence --run $run
python tools/native_nef.py --source $run --out $native --openscad $scadCGAL --split-aft --jobs 6 --seconds 620
python tools/r2_closeout.py --base $base --run $run --native $native
python tools/r2_mass_cost.py --geometry $run --poses ssot/R2_POSE_MATRICES.json --parts-ssot ssot/R2_PART_GEOMETRY.json --wp7-bom ssot/mass_cost_evidence/P05.04_WP7_A0_Cash_BOM.xlsx --fpc-manifest ssot/mass_cost_evidence/R1_FPC_SHA256SUMS.txt --out (Join-Path $run mass) --label R2.1 --delta-base $base
python tools/r21_package.py --base $base --run $run --out $out
```

`r2_native_fixture.py` 会留下两个超出可调 X 范围的库存低高差拒收记录。原生拒收是行程限制的负试验。输出中的 `R2_` 数据文件名保留脚本接口，`R2_1_CLOSURE_EVIDENCE.json` 索引现行结果。R2 的原生装配、历史门禁和有效继承证据保存在各输入归档。若具备旧 NEF 缓存，可通过 `--reuse` 在校验内容和依赖后复用。
