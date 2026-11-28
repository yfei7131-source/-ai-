# ZYD HALO Rev 3.0 Route A｜WP1 启动就绪检查清单（WP1_READY_CHECKLIST）

- **当前状态**：**NOT READY / BLOCKED**（WP0 尚未 PASS，严禁启动 WP1 工程整改）
- **适用范围**：WP1（OpenSCAD 参数作用域重构、严格零告警编译与 SSOT 逐件 STL 导出管线）

---

## 1. WP1 必需输入文件清单（当前缺失，全部需由 WP0 补齐）

| 序号 | 必需输入资产 | 预期内容 / 校验基准 | 当前状态 |
|---|---|---|---|
| 1 | `P05.03-R3_Final_Closure_Package.zip`（原件） | 131,513 B，110 条目，SHA256 `e13f9c561d41a15b1e98c227dfa79cb3954a9f87edf6ff767878d47ecdf4695a` | **MISSING / BLOCKED** |
| 2 | 98 个独立零件 `.scad` 源文件 | 覆盖 A0（78 件）与 A1/A2（85 件）全部子件及铰链/FPC/密封/8-Pin 模块 | **MISSING / BLOCKED** |
| 3 | 主装配与参数文件 | `master.scad`（历史 SHA256 `03bcf553...11ef0d`）、`params.scad`、旧验证入口 `verify_openscad_p0503_r3_gpt.py` | **MISSING / BLOCKED** |
| 4 | R3 配套脚本与数据基线 | 4 个 Python（R3/R1/P02/verify）、JSON（`6dcad247...54f3d`）、XLSX（`3b92cd42...660a8`） | **MISSING / BLOCKED** |
| 5 | GitHub 基线实仓核对记录 | 确认 `main` 最新 HEAD 与 `911563653f781c3cee92a09e6072f7451174897a` 关系 | **MISSING / BLOCKED** |

---

## 2. WP1（及下游 WP5）执行环境实测与缺口

本轮已在当前计算环境中执行实测探针，结果如下：

| 环境组件 | 所需版本 / 用途 | 当前环境实测结果 | 状态 |
|---|---|---|---|
| **OpenSCAD CLI** | `>= 2021.01`（支持 `--hardwarnings`、原生 CSG/STL 编译导出） | **`openscad: command not found`（未安装）** | **BLOCKED** (`BLK-ENV-01`) |
| **Python 运行时** | `Python 3.10+` | `Python 3.11.2` | **VERIFIED** |
| **基础科学计算库** | `numpy`, `scipy`, `pandas`, `openpyxl`, `shapely` | `numpy 2.1.3`, `scipy 1.15.2`, `pandas 2.2.3`, `openpyxl 3.1.5`, `shapely 2.1.2` | **VERIFIED** |
| **网格质量检查库（WP1/WP5）** | `trimesh`（检查 `is_watertight`、体积、法向、退化面） | **`No module named 'trimesh'`（未安装）** | **BLOCKED** (`BLK-ENV-01`) |
| **BVH 精确碰撞库（WP5）** | `python-fcl`（精确三角网格相交与最小距离求解） | **`No module named 'fcl'`（未安装）** | **BLOCKED** (`BLK-ENV-01`) |
| **离线安装/联网权限** | 允许安装 `openscad`/`trimesh`/`python-fcl` 或预装容器镜像 | 当前沙箱无外网、禁止 `apt`/`pip` 安装 | **BLOCKED** (`BLK-ENV-01`) |

> **环境就绪要求**：启动 WP1 前，必须在**具备原生 OpenSCAD（`>=2021.01`）与 `trimesh` 的执行环境**（本地工程机、预装 Docker 镜像或已开启网络/预装工具的环境）中运行；否则任何编译与 STL 校验均无法真实执行。

---

## 3. WP1 启动前置条件（全部满足方可放行）

1. **WP0 全部 8 项退出门禁（G0-01 ～ G0-08）均为 `VERIFIED`**（无任一 `BLOCKED` 或 `CONFLICT`）。
2. `P05.03-R3_Final_Closure_Package.zip` 已本地字节级解压且 SHA256 与 CRC 100% 通过。
3. 隔离工作目录已建立：所有 WP1 修改仅写入独立的新分支/新目录，**严禁覆写原始 R3 文件、`STATE.md` 及旧正式仓库 `AI-AR-codex-Claude-`**。
4. 原生 OpenSCAD CLI 在目标执行环境中可正常运行 `openscad --version` 并支持 `--hardwarnings`。

---

## 4. WP1 验证方法与量化验收标准

### 4.1 强制验证方法
1. **作用域重构检查**：净化 `params.scad` 为纯常量/函数文件（零几何副作用）；将 `HNG-PIN/FIX/MOV`、`FPC-DYN-FLEX` 及所有依赖全局变量的零件模块改为**显式参数传递**（或经审计的受控单件导出入口）。
2. **原生严格编译**：执行 `openscad --hardwarnings -o <part>.stl <part_wrapper>.scad`，逐一编译全部 98 个单件及 `A0`、`A1/A2`（0°、45°、90°）主装配。
3. **日志自动化审计**：新版验证脚本 `verify_openscad_p0504.py` 强制捕获并正则扫描全部 `stderr`，禁止仅凭 `returncode == 0` 判通过。
4. **几何与网格初检**：对每个导出的单件 STL 检查文件大小 `> 0`、三角形数量 `> 0`、体积 `> 0`、封闭性（`is_watertight == True`）及包围盒非零，并输出完整 `SHA256SUMS`。

### 4.2 量化验收标准（全项硬门禁）
- **单件零告警**：98/98 独立零件在 `--hardwarnings` 下 `returncode == 0`，`stderr` 中 `WARNING` / `ERROR` / `unknown variable` / `undef` 总数 = **0**。
- **关键几何完整**：`HNG-PIN`、`HNG-FIX`、`HNG-MOV`、`FPC-DYN-FLEX` 导出 STL 均非空且主尺寸与参数定义偏差 `≤ 0.01 mm`。
- **单件网格有效**：100% 单件 STL 为封闭流形（`is_watertight == True`、体积 `> 0`、退化面 = `0`）；单件质量与多实体装配警告严格分列记录。
- **可复现性**：单命令可完整重跑 WP1 全部 98 件编译与验收并生成确定性 JSON/CSV 审计日志与 SHA256 清单。