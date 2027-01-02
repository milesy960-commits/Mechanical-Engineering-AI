# AI Mechanical Engineer — Project Roadmap

## 当前状态摘要（2027-01-02）

- **T-002 B3b [返工 1/2 待验收](09-Testing/T002-B3b/round1/README.md)**　B3a 已合并（148212f）。[B3b 通过条件、实机证据及限制](09-Testing/T002-B3b/README.md) · [#28](https://github.com/milesy960-commits/Mechanical-Engineering-AI/issues/28)。返工上限两轮。第三轴由 Claude 在返工通过后给出，不改代码运行，成功后再验收。

- **方向**　目标是让 Codex 依托本仓库成为 AI 机械工程师。只要求 Codex 实现和验收。能力必须进入共享目录，记录环境、输入、命令、预期结果和证据，使 Codex 新会话可按文档复现。仅留在本地或专属目录不算完成。
- **主线**：SolidWorks API／宏自动化。优先完成共享命令行建模、原生文件保存重开、实际几何回读和Codex复现。记录校验加固与新增计算模块暂停，既有工程质量门继续生效。
- **D002**：Codex 已在 SolidWorks 2023 SP5.0 通过圆柱及五段阶梯轴零件回读，反向测试按实际几何正确拒绝。见 [操作记录](08-Projects/D002-API闭环/shaft-test/operation-log.md)。
- **T-002 第二阶段 A 已验收**　[#18](https://github.com/milesy960-commits/Mechanical-Engineering-AI/issues/18) [零件契约与 D002 迁移](01-SolidWorks/part-schema/README.md)，仅校验。第二阶段 B 前置项已完成 [#19](https://github.com/milesy960-commits/Mechanical-Engineering-AI/issues/19)。[review-14 对照基准](08-Projects/D002-API闭环/design-gate/example-15-1/drawing-02/evidence/review-14/README.md) 已连续冷启动两次，验收通过，保留 review-13。
- **T-002 第二阶段 B3a 已验收**　[#26](https://github.com/milesy960-commits/Mechanical-Engineering-AI/issues/26) [两轴原生标注及验收记录](09-Testing/T002-B3a/README.md) · [二次返工与局部图](09-Testing/T002-B3a/rework2/README.md)。B2 已以 8c94483 合并，#24 已关。工程标注中间稿不用于制造。

- **T-002 第二阶段 B2 已验收**　[#24](https://github.com/milesy960-commits/Mechanical-Engineering-AI/issues/24) [视图与尺寸返工](09-Testing/T002-B2/rework/README.md)。两轴各两次冷启动，review-14 全流程回归通过。任意端孔组合仍待实现。
- **T-002 第二阶段 B1 已验收**　[#22](https://github.com/milesy960-commits/Mechanical-Engineering-AI/issues/22) [由 part.json 建模](09-Testing/T002-B1/README.md)。-ModelOnly 已在两根轴各两次冷启动核验。校验拒绝同端同心孔和非参考尺寸闭环，未改出图脚本。
- **T-002 第一阶段已验收**　[#16](https://github.com/milesy960-commits/Mechanical-Engineering-AI/issues/16) 已提交[通用化方案与第二轴参数草案](10-Documentation/T-002/README.md)，尚未实施。
- **T-005 已验收合并**　[阶梯轴工程图国标画法整改 #14](https://github.com/milesy960-commits/Mechanical-Engineering-AI/issues/14) · [review-13 证据与复现](08-Projects/D002-API闭环/design-gate/example-15-1/drawing-02/evidence/review-13/README.md) · [PR #15](https://github.com/milesy960-commits/Mechanical-Engineering-AI/pull/15)。正式参数连续两次从零件冷启动通过，23 个尺寸、7 个公差框、4 个基准与 review-12 一致。两处定位肩 Ra3.2 按用户确认的设计选择回读。第 6 项波浪线属已知限制，GetPolylines7 超时另行跟进。PR #15 已合并至 main（7f21b7f），保留 t005-gb。
- **T-006 后续**　依据 [T-004 报告](09-Testing/T-004/README.md) 整改 DWG 字体、尺寸和符号压线、标题栏、图层线型和线宽、对象保留问题，复核 CAXA 接口与退出异常，在两款 CAD 重开并打印 A2 验收。
- **T-004 已验收**　[DWG 实机摸底](09-Testing/T-004/README.md) · [复现](02-CAD-CAXA/dwg-audit/README.md)。AutoCAD、CAXA 均保留 23 个线性尺寸并打印单页 A2 1∶1。偏差压线、标题栏、线宽、CAXA 缺字体及退出异常待处理。未改出图代码或导出配置。
- **T-001 已验收**　[review-11 验收证据](08-Projects/D002-API闭环/design-gate/example-15-1/drawing-02/evidence/review-11/README.md)。临时参数独立出图 1/1，正式连续冷启动 2/2，重开回读 7 个公差框、23 个尺寸和 15 个引线落点。流程验证通过，未作制造放行。后续单列 DWG 导出配置与 AutoCAD、CAXA 验收以及第二根轴通用性验证。
- **T-003 已验收**　Codex 单入口实施与验收，共享目录保留实现和新会话复现方法。
- **D002 工程图返工历史**　[T-001 第四轮记录](08-Projects/D002-API闭环/design-gate/example-15-1/drawing-02/evidence/round-4/README.md)。从 6ca2c89 继续，旧图 15 个落点不合格，已在导出前拒绝。完整冷启动 7 次跑通 3 次，最终 A、B 连续通过。基准和对称度原生横向偏差为 0。第四轮及后续返工均已验收。D4 和 GetPolylines7 超时根因未知。后续单列 DWG 导出配置与 AutoCAD、CAXA 验收、第二根轴通用性测试。
- **D002 工程图**：Codex 实机出图并重开回读 10 个关联尺寸，原图及改径图 PDF／DWG 已核对。已复核版面修订后的全轴点画线、尺寸文字及标题栏。线宽、DWG 字体和标题栏输入复核完成。详见 [线宽与字体复核](08-Projects/D002-API闭环/drawing-test/weight-revision.md)。
- **D002 载荷到出图**：计算与尺寸来源关口已实现并回归，强度失败拒绝流转。例15-1七段整轴已核对教材、建模、重开并完成 A2 1:1 出图及回读。详见 [整轴记录](08-Projects/D002-API闭环/design-gate/example-15-1/operation-log.md)。
- [x] P0 第一批：功率/转速/转矩、传动比、标准齿轮中心距、普通平键强度，已验收；[bd421a8](https://github.com/milesy960-commits/Mechanical-Engineering-AI/commit/bd421a839132a527f95e5fdf22761cbdd00fa8f6)。
- [x] P0 第二批：轴扭转初估、弯扭合成校核、滚动轴承寿命，已验收；[16bc4d9](https://github.com/milesy960-commits/Mechanical-Engineering-AI/commit/16bc4d9745b3746bb91ad9a97d9baaf6c054d338)、[f31dee8](https://github.com/milesy960-commits/Mechanical-Engineering-AI/commit/f31dee8b632bb2977bb5b329e0101e7dfe645049)。详见[验算规范](10-Documentation/DESIGN-CALCULATION-VERIFICATION.md)。
- [x] P1 核对清单、记录校验及补丁，已验收；[ee34adf](https://github.com/milesy960-commits/Mechanical-Engineering-AI/commit/ee34adf86fcce65cfddf8fcfed28e42588217ace)、[1824bd8](https://github.com/milesy960-commits/Mechanical-Engineering-AI/commit/1824bd812458ea79db7f6f5f5208f78848a81d04)。详见[核对规范](10-Documentation/DRAWING-VERIFICATION-STANDARD.md)。
- [ ] P1.1 通用结构缺口修订：用户基本验收软件修订，Windows 613/613 通过（新增12项），[CI 成功](https://github.com/milesy960-commits/Mechanical-Engineering-AI/actions/runs/50779511887)；D001 独立补证已复核，13条阻塞降至1条真实工程覆盖不足，非工程放行。
- [ ] P1.1 容差防绕过小补丁（2026-12-22）：统一配置上限、非法容差及空依据阻塞；Windows 618/618 通过（新增5项），[CI 成功](https://github.com/milesy960-commits/Mechanical-Engineering-AI/actions/runs/50976034353)；小补丁不改 P0 verification.py；D001 名称已按独立截图据实填写；见[核对规范](10-Documentation/DRAWING-VERIFICATION-STANDARD.md)。
- [x] P2 通用归档模板与初始化命令，已验收；[eda4d33](https://github.com/milesy960-commits/Mechanical-Engineering-AI/commit/eda4d335e362746335fdcb58c284c4a94b49a260)。详见[归档规范](08-Projects/PROJECT-ARCHIVE-STANDARD.md)。
- [x] P3 路线图与 AGENTS 必读入口更新（纯文档，待用户审阅）。
- 软件回归：P0 第二批 561 项、P1 补丁 591 项、P2 及 P3 Windows Python 3.12 全量 601/601 通过；P2 [CI 成功](https://github.com/milesy960-commits/Mechanical-Engineering-AI/actions/runs/50737528218)。
- **未验证**：完整真实项目交付；D001 已有 SolidWorks 真机零件建模/读回/重建证据，未通过完整核对；其他CAD真机仍未验证。共享实现存在不等于实际能力已验收。
- **当前演练**：D001 单根轴已执行真实建模、读回与副本重建，原 P1 返回未完成（退出1，11条阻塞）；最新 P1.1 补证回归仍未完成（1条真实工程覆盖阻塞）；未放行。详见 [D001 操作记录](08-Projects/D001-阶梯轴流程演练/07-Inspection/operation-log.md) 与 [经验记录](08-Projects/D001-阶梯轴流程演练/09-Lessons-Learned/lessons-learned.md)。P1.1 经用户批准实施；保留原 P1 报告，新增 [P1.1 回归及补证清单](08-Projects/D001-阶梯轴流程演练/07-Inspection/p11-regression.md)；[用户补证复核](08-Projects/D001-阶梯轴流程演练/07-Inspection/p11-user-evidence-review.md)；[下一阶段计划](#下一阶段计划) · [已知缺口](#已知缺口) · [暂缓](#暂缓)。
- [Codex 工作规范](AGENTS.md)

## 项目原则与硬规则

任何新工作必须服务通用能力。具体案例(如减速器)只能用来检验流程,不得为某个案例写死参数或专用逻辑。每项新增工作开始前,先说明它对哪些通用场景有用;只对单一案例有用的,不做。

- 三道关口必须依次执行：**验算 → 画图后核对 → 归档**。先建立项目容器及记录原始输入；最终归档不能替代前两道关口。无证据不得宣称完成；P1 的“记录完整”仅表示检查记录齐全，不代表设计正确。
- 今后每新增一个通用计算模块,必须同时在 P1 的设计类型必验项矩阵里登记,否则该类型项目无法通过核对。具体要求：同步更新 [P1 共用配置](03-Python/src/mechcalc/drawing_verification_config.py) 及相应必验项映射，新增缺项阻断与合法输入回归测试；未登记或尚未覆盖的设计类型不得放行，不得改填其他类型绕过。
- 本阶段按用户确认的顺序、一次一项、独立提交、全量测试；估读、未核验与非放行数据保留原状态。所有 CAD 真机及Codex状态需有独立证据，未验证一律标“未验证”。

## 暂缓

**备选后置**　ChatGPT Work 自动化最后再做，当前不接入、不验收、不阻塞任何任务。

| 事项 | 原因 | 重启条件 |
|---|---|---|
| 第10章齿轮图表曲线继续追踪 | 数字化及计算接口收尾已完成；估读值仍缺独立工程批准，不挤占流程主线 | 齿轮强度通用模块确需相关数据、具备可靠源图/工程复核条件且用户批准；保留 estimate-only/not-design-release 门禁 |
| 外部 MCP 试点 | 不再作为绘图前提，版本兼容及Codex真机未验证 | 主线当天任务完成且用户批准限时副线；外部 SolidWorks 试点累计最多2小时，卡住即停，记录步骤、完整报错及续接点，见[试点登记](10-Documentation/EXTERNAL-CAD-PILOT-REGISTER.md) |
| 记录校验加固及新增计算模块 | 将执行资源集中在 SolidWorks API／宏自动化主线 | 用户批准后恢复，保留既有校验和设计放行门槛 |
| 装配体全自动 | 尚未验证零件级闭环，自动装配不是当前主线 | 零件级闭环有证据、装配约束/BOM/干涉验收规则可执行且用户批准 |
| 仿真 | 基本计算、材料与验收闭环优先，仿真环境和边界验证未完成 | 有通用仿真需求、可靠材料/边界条件、软件许可及独立分析/试验基准，用户批准后启动 |

原 CAD 试点与 [远程准备清单](10-Documentation/2026-12-20-CAD-PILOT-REMOTE-PREP.md) 保留，不重复云端评估。旧版阶梯轴 VBA 生成器已废弃。使用新的 [共享命令行脚本](01-SolidWorks/STEPPED-SHAFT-RUN.md)。

## 已知缺口

- D002 的 DWG 中直径符号与数字间距偏大。调整时须保留原尺寸显示块的几何关联和文字锚点。
- D002 的 DWG 标题栏对齐修正依赖当前 GB A3 模板文字。更换模板时须重新验证标签定位和对齐。

- 齿轮接触与弯曲强度尚未接入 P0 独立验算（既有计算引擎公式不等于验算入口覆盖）；P1 已设未实现必验项，不能放行。
- 历史验算报告未输出模数、齿数、键宽、键高等几何值，仍不得放行；P1.1 新报告保留实际几何输入与提交字段，仍需独立读回。
- BOM 与证据只能检查格式、完整性及记录一致性，不能识别内容真伪。不识别图片内容，空白图片、同义词命名等仍可能绕过 P1，须人工逐项核对真实来源。
- 二进制文件体积无自动拦截，目前依赖归档规范与提交前检查。
- D001 在 SolidWorks 2023 SP5.0 已实际建立单零件、读回并完成副本重建；P1.1 已支持正式单零件对象清单且区分55/70验算直径与65设计取值；独立对象截图和轴向长度读回已核实；材料/毛坯、教材七段及真实载荷几何仍未核验，P1 未通过。完整交付、其他CAD真机均未验证。
- 2026-12-18 真机运行有测量记录的宏源码按历史参考归档，参见 [来源与范围](01-SolidWorks/macros/README.md)。
- 当前 P1 设计类型覆盖有限；归档允许 `other`，但该类型目前不能通过 P1。

## 下一阶段计划

用户确认的执行顺序为 **B3b → 装配打通 → 需求到选型 → 零件做实 → T-006 → 成套出图**。装配对象为带轮支承单元。T-006 后排但必须完成，B3b 只验证 DWG 生成，交换质量由 T-006 验收。

### 既有计划记录

1. [x] **D002 零件级 API 闭环**：共享 CLI 根据 JSON 建模，保存、关闭、重开回读；Codex 已执行金样和反向测试；旧 VBA 生成器废弃，历史宏源码移交为参考。
2. [ ] 在第二根轴上按[复现说明](01-SolidWorks/STEPPED-SHAFT-RUN.md)验证通用性并保留正反测试证据。
3. [ ] **推进 SolidWorks API／宏自动化**：以已验证的零件闭环为起点，按用户确认顺序推进共享建模、参数传递和原生工程图。
4. [ ] **暂停**：D001 后续记录校验加固、通用计算模块扩充和依赖这些模块的第二次完整流程演练。此前证据与缺口继续保留。

## 历史记录（折叠保留）

此前阶段、测试快照、图表追踪记录与历史任务不删除；折叠内容仅供追溯，其中旧“下一项”、历史勾选与测试数不代表当前优先级或当前验证状态，以本页顶部及上述计划为准。原始版本见 [P2 提交时的路线图](https://github.com/milesy960-commits/Mechanical-Engineering-AI/blob/eda4d335e362746335fdcb58c284c4a94b49a260/PROJECT-ROADMAP.md)。

<details>
<summary>展开历次路线图原始记录（Phase 0–7A）</summary>

# AI Mechanical Engineer — Project Roadmap

版本：1.0
定位：面向长期机械工程工作，不以某一门课程设计或单一机械产品为终点。

## 2026-12-21 — Priority adjustment（用户已确认，优先于下方历史阶段顺序）

> 下方完成记录保留当时事实，其中双入口要求已于 2026-12-30 废止。

- 当前主线：Codex 单入口负责独立设计和直接操作 CAD，仓库保障独立验算、图纸正确性及可追溯性；不以 MCP/COM 接通作为绘图前提。
- [x] P0 第一批独立验算 CLI：功率/转速/转矩、传动比、标准齿轮中心距、普通平键强度；教材例题回归、可覆盖的配置容差、失败闭锁报告（用户已确认）。
- [x] P0 第二批：轴强度（扭转初估/弯扭名义强度）、滚动轴承基本额定寿命；独立提交、Windows 全量561项测试通过（用户已确认）。双入口独立验收及CAD真机未验证；详见 `10-Documentation/DESIGN-CALCULATION-VERIFICATION.md`。
- [x] P1 绘图后核对规范、JSON模板及记录校验CLI：初版及安全补丁均获用户验收，Windows全量591项测试通过；CAD真机/双入口独立验收未验证。详见 `10-Documentation/DRAWING-VERIFICATION-STANDARD.md`。
- [ ] P2 通用项目归档规范、模板及初始化CLI：Windows全量601项测试与P1联通通过，待用户确认；CAD真机/双入口独立验收未验证。详见 `08-Projects/PROJECT-ARCHIVE-STANDARD.md`。
- [ ] P3 全量路线图状态重整。逐项由用户确认后执行。
- 限时副线：外部 SolidWorks MCP 试点总计最多2小时；仅修复已知旋转宏参数顺序/轴选择错误并测试生成文本，真机运行前仍未验证，不扩展宏/COM 功能。
- 暂缓：第10章齿轮图表曲线继续追踪及宏/COM 新功能扩展；不删除既有文件，不改变估读/未放行状态。Codex 的 CAD 真机验收仍需独立证据，当前不视为完成。

## Phase 0 — Development foundation
- [x] Install/configure Git and connect GitHub.
- [x] Create private repository and local project workspace.
- [x] Establish initial module directories.
- [x] Publish system architecture, domain map and engineering quality gates.
- [ ] Verify local Python interpreter, package manager and virtual-environment workflow.
- [ ] Add repository contribution, branching, issue and release conventions.

## Phase 1 — Traceable engineering knowledge
- [x] Register the three specified textbook PDF sources and page counts.
- [x] Create initial chapter cards, formula register and variable dictionary.
- [x] Extract and image-check a first set of gear formulas and selected tables.
- [ ] Complete searchable chapter-level indexing for all three books.
- [x] Image-check and structure shaft Table 15-1 allowable/fatigue material data and Table 15-4 section modulus formulas; implement solid/hollow circular, single-keyway, opposed-double-keyway, transverse-hole and spline-shaft forms.
- [ ] Add source/revision metadata for relevant national/international standards and manufacturer catalogs.
- [ ] Build retrieval that returns the source page/table/figure and confidence/verification status.
- [ ] Add a review workflow for OCR corrections and knowledge updates.

## Phase 2 — Reusable calculation engine
- [x] Establish initial reusable Python package layout and unit-explicit calculation interfaces.
- [x] Implement work-machine power/speed/torque, shaft power-speed-torque conversion, single-stage and multi-stage transmission, two-stage ratio split prototypes.
- [x] Calculate per-stage and total power losses; return all intermediate shaft states.
- [x] Add seven unit tests; all seven passed in an isolated Python runtime.
- [x] Establish initial shared explicit-unit quantity, formula/source provenance and calculation-result envelope types (migration of all calculators remains pending).
- [x] Implement A6 work-machine baseline calculations in the reusable package using the task-book F/v/D/eta_w inputs, with exact drum-speed arithmetic.
- [x] Implement ordinary V-belt geometry, corrected power capacity, belt-count, initial-tension and shaft-load calculations from Chapter 8; add textbook Example 8-3 regression.
- [x] Structure Table 8-2 standard belt lengths/KL and Tables 8-3 through 8-9 V-belt data; Table 8-4 P0 and Table 8-5 ΔP0 support textbook-example-validated speed interpolation.
- [x] Implement component-efficiency product calculation with work-machine efficiency kept separate from transmission efficiency.
- [x] Implement motor/V-belt/two-stage-gear ratio candidate evaluation and working-shaft speed-deviation check against the A6 ±5% requirement.
- [ ] Complete the A6 design workflow after verifying the designated course-design textbook's efficiency, motor catalogue and ratio recommendations.
- [x] Structure Table 8-5 ΔP0 correction data for Z/A/B/C/D belts; use textbook-example-supported linear interpolation between adjacent speed columns, while preserving ratio bands and blank cells.
- [ ] Automate Figure 8-11 belt-section selection and complete A6 V-belt design after motor selection.
- [ ] Validate current prototypes against textbook examples and independent hand calculations.
- [x] Add a preliminary standard spur-gear mesh force calculator (Ft, Fr, Fn; Fa=0 under spur-gear assumptions).
- [x] Map spur-gear radial/tangential force magnitudes into shaft y-z coordinates using explicit designer-supplied orientation and direction signs.
- [x] Add an integration test proving mapped gear loads can feed the shaft statics solver.
- [x] Implement Chapter 10 straight spur-gear bending/contact stress and inverse sizing equations (10-4)/(10-7)/(10-10)/(10-11), plus Table 10-5 YFa/YSa interpolation.
- [ ] Structure gear material allowable-stress tables and complete all load factors KA/KV/KFα/KFβ/KHα/KHβ with source/applicability checks.
- [x] Independently visually verify the Figure 10-18 KFN and Figure 10-19 KHN curve-group leader labels against the original printed captions; keep all numeric traces estimate-only and engineering approval pending. (KA, Table 10-3 Kα, and Table 10-4 KHβ now have source-backed implementations. Figure 10-8 KV now has 49 visual estimates across C=6–12, source-overlay review and no-extrapolation PCHIP interpolation (estimate-only); independent engineering approval remains pending. Fig.10-13 v2 quarantined; v3 full-resolution corrected estimate still needs independent engineering bounds/review.)
- [x] Add signed, piecewise-constant shaft torque distribution with equilibrium checks.
- [x] Add nominal elastic stress calculation for solid circular shaft sections under axial force, bending and torsion (not a design acceptance check).
- [x] Implement textbook 《机械设计》第十一版 Eq. (15-4)/(15-5) shaft bending/torsion equivalent stress with explicit torque-cycle classification.
- [x] Add exact Table 15-1 allowable bending stress lookup using material, heat treatment and blank diameter; add Eq. (15-5) allowable-stress comparison without interpolation.
- [x] Structure Table 15-1 bending/shear fatigue limits and expose provenance-backed material lookup for fatigue calculations.
- [x] Implement textbook shaft fatigue safety-factor equations (15-6)–(15-8) with explicit stress cycles and concentration/sensitivity inputs.
- [x] Structure Table 15-3 allowable torsional shear-stress ranges and implement preliminary solid/hollow shaft sizing per Eqs. (15-1)–(15-3), including explicit keyway diameter allowances.
- [x] Add source-backed exact-grid theoretical stress-concentration lookups for shaft shoulder fillets and transverse holes (Appendix Tables 3-2/3-3).
- [x] Add source-backed effective stress-concentration lookups for shaft keyways and external splines (Appendix Tables 3-4/3-5).
- [x] Structure and query surface-strengthening factor ranges for high-frequency quenching, nitriding, carburizing, cyaniding, roller burnishing and shot peening (Appendix Tables 3-9/3-11).
- [x] Add a preliminary, explicitly approximate digitization of steel notch-sensitivity qσ/qτ curves from Appendix Figure 3-1; manual review is mandatory and the data are not design-release quality.
- [x] Add preliminary, explicitly approximate digitizations of shaft size/shape factors εσ/ετ (Appendix Figures 3-2/3-3) and surface-quality factor βσ (Appendix Figure 3-4), with no extrapolation and mandatory manual review.
- [x] Implement combined shaft fatigue influence factors Kσ/Kτ from textbook Eqs. (3-12)/(3-16), preserving the distinction between local k and combined K.
- [x] Implement material mean-stress constants phi_sigma/phi_tau from Eqs. (3-6)/(3-15), with an explicit opt-in for the textbook phi_tau≈0.5*phi_sigma approximation.
- [x] Build an end-to-end shaft fatigue pipeline connecting Table 15-1 material limits, K_sigma/K_tau, phi_sigma/phi_tau and Chapter 15 S_sigma/S_tau/S_ca; separate numerical pass from human-reviewed release eligibility.
- [x] Add an independent Table 15-1-backed regression test for the textbook Figure 15-26 section-IV fatigue safety factors.
- [x] Implement Chapter 13 rolling-bearing dynamic equivalent load, rating life, temperature factor, deep-groove ball bearing X/Y/e selection and static capacity checks.
- [x] Extend Table 13-5 X/Y/e selection to angular-contact ball bearings; add explicit catalogue-input paths for tapered-roller and self-aligning bearing families.
- [x] Implement Chapter 6 standard parallel-key size/length selection and working-face pressure checks from Tables 6-1/6-2; optional shear check requires separate allowable input.
- [x] Implement Chapter 14 coupling service factor lookup, design torque and catalogue-based torque/speed/bore/shaft-extension checks.
- [x] Create an A6-specific project input profile and calculate the belt-conveyor working point from task-book data; keep transmission efficiencies and motor power unresolved until the designated course-design book is verified.
- [x] Add an A6 kinematic motor-speed/V-belt/two-stage gear ratio candidate evaluation and verify predicted working-speed deviation against the taskbook ±5% requirement; no motor model or A9 efficiency values are imported.
- [x] Implement Chapter 8 ordinary V-belt service-factor lookup, pulley diameter series, geometry, corrected per-belt power, belt count, initial tension and shaft load.
- [x] Digitize Table 8-2 standard belt lengths/KL and Table 8-4 basic per-belt power P0; exact-grid lookups reject missing cells and out-of-grid inputs.
- [x] Digitize Table 8-5 per-belt power increment ΔP0 and connect P0/ΔP0/Kalpha/KL into a single corrected per-belt power and belt-count calculation.
- [x] Add a chapter 15 Figure 15-26 worked-example regression benchmark for combined bending/torsion stress and fatigue safety factors.
- [x] Add stepped-shaft geometry segments, local diameter lookup and left/right shoulder boundary handling; connect to section analysis.
- [x] Map spur-gear radial/tangential force magnitudes into shaft y-z coordinates using explicit designer-supplied orientation and direction signs.
- [x] Add an integration test proving mapped gear loads can feed the shaft statics solver.
- [x] Add signed, piecewise-constant shaft torque distribution with equilibrium checks.
- [x] Add nominal elastic stress calculation for solid circular shaft sections under axial force, bending and torsion (not a design acceptance check).
- [x] Add Markdown report generation for multi-stage transmission shaft states and stage losses.
- [x] Run complete committed Python unit suite in GitHub Actions (24 passed on Python 3.11/Linux).
- [ ] Run the current complete suite in the user's Windows environment (GitHub Actions: 521 tests passed on Python 3.11/Linux in run 50606440655; Windows 521/521 was recorded on the prior v1.103 baseline, but must be rerun after the latest v3 endpoint switch).
- [ ] Build and verify core machine-element calculators: shafts, gears, bearings, keys, fasteners, springs, couplings and seals.
- [ ] Expand beyond basic powertrain into gear geometry, mechanisms and system-level calculations.
- [ ] Add material selection, fatigue, stiffness, buckling and reliability checks.
- [ ] Validate every implemented formula against textbook examples and independent benchmarks.
- [ ] Maintain unit, boundary, regression and property-based tests.

## Phase 3 — CAD and drawing automation
- [x] Define a model-neutral, unit-explicit stepped-shaft calculation-to-CAD payload with revolve profile, independent theoretical volume and envelope check values.
- [x] Add an experimental SolidWorks 2023 VBA macro generator with payload validation and code-generation tests; this is not yet a verified runtime adapter.
- [ ] Execute the generated macro in the user's SolidWorks 2023 environment; save/reopen the SLDPRT and independently compare body count, envelope and volume.
- [ ] Verify SolidWorks 2023 API/MCP connection and supported operations.
- [ ] Build parametric part creation and model inspection workflows.
- [ ] Build assembly, mate, interference and mass-property checks.
- [ ] Build drawing generation and drawing/model consistency checks.
- [ ] Integrate CAXA for 2D drafting and drawing output.
- [ ] Add neutral-format export/reopen validation.

## Phase 4 — CAE and engineering verification
- [ ] Inventory available simulation software and licensing.
- [ ] Establish simulation input conventions and material/boundary-condition provenance.
- [ ] Build appropriate static, modal, thermal, fatigue, motion and fluid-analysis workflows.
- [ ] Compare simulation results with analytical estimates and physical tests where required.
- [ ] Record mesh/time-step sensitivity and limitations.

## Phase 5 — Skills and engineering agents
- [ ] Build reusable skills for requirements intake, source retrieval, calculation, CAD, drawings and review.
- [ ] Build task planner and engineering workflow state model.
- [ ] Add tool permissions, human approval checkpoints and recovery behavior.
- [ ] Build a critic/reviewer agent that checks assumptions, equations, units, geometry and evidence.
- [ ] Ensure agents cannot silently promote unverified results to released engineering data.

## Phase 6 — Project portfolio and lifecycle
- [x] Retain the A6 coursework project as a historical calculation regression sample only; it is not the long-term system target.
- [ ] Complete a first non-reducer engineering project through requirements, calculations, CAD, drawings, assembly and report.
- [ ] Build independent projects for shafts, mechanisms, fixtures, automation equipment and other real engineering tasks; reuse common capabilities across domains.
- [ ] Reuse common knowledge/calculation/CAD workflows across projects.
- [ ] Capture field feedback, defects, revisions and lessons learned.

## Release maturity
Each capability is tracked from M0 to M5 as defined in ENGINEERING-DOMAIN-MAP.md:
- M0 Not covered
- M1 Source-indexed
- M2 Structured knowledge
- M3 Calculable and tested
- M4 Tool-integrated
- M5 Project-validated

A phase is not complete merely because files or prompts exist. Completion requires evidence at the appropriate maturity level.

## Immediate next execution sequence

1. [x] Complete second-pass visual review of Fig.10-8 KV (printed p.207/PDF p.210), add bounded estimate-only interpolation and tests. C remains an explicit caller-selected gear-transmission precision coefficient; straight spur gears use the medium-level precision curve and pitch-line speed at the face-width midpoint. The helper is permanently marked non-release because source samples remain approximate.
2. [x] Complete Fig.10-13 source-trace and uncertainty-control closeout. 2026-12-20: v3 67-point trace preserved; 300/600-dpi source position reproducibility checked; grid skew quantified and conservative 10 px KFβ / 7 px KHβ full-span bounds propagated into v4. No unsupported 2D warp is applied. Curve estimates remain estimate-only and are blocked from design release until independent engineering approval.
   Reusable chart calibration and shape-preserving MonotoneCurveTrace interpolation utilities remain trace-support only; no extrapolation by default.
   2026-12-20 v1.99: re-rendered Fig.10-13 at 300/600 dpi; 67/67 source-curve ink locations reproduce within 0.5 px at both resolutions. Grid-line skew quantified (300-dpi full-span drift: horizontal ~3.1 px, vertical ~4.5 px); conservative full-span bounds (10 px KFβ x, 7 px KHβ y at 600 dpi) are now linearly propagated into v4 per-point halfwidths, while v3 raw data remain unchanged. Code CI run 50600811307 passed 518/518. Curve/material review and engineering approval remain open.
3. [x] Audit Table 10-3 KHα/KFα applicability for the implemented external straight-spur rows; preserve the lower-bound status and reject unsupported helical-gear inputs. Table 10-4: the original scan is readable from the uploaded first-four-parts textbook PDF and confirms the three transcribed values 1.690, 1.639 and 1.469 are printed as shown. No publisher erratum or reliable alternate edition is available; retain all three default blocks. Do not treat GitHub's LFS pointer response as the source PDF itself.
4. [x] Complete the source-backed fatigue-selection pipeline and fail-closed release gate. 2026-12-20: all ten Fig.10-20/21 panels have source/page/condition/status registrations; KFN/KHN and σFlim/σHlim pairings are enforced by Eq.(10-14); material, hardness scale/value, quality grade, condition, page pair, uncertainty, approval reference and extrapolation checks are enforced. Example 10-1 has an independent arithmetic benchmark; its ME/MQ/ML branch remains unspecified and its post-Nc factors are not generalized. All image-derived chart values remain estimate-only/not-design-release; the API rejects them until a real engineering approval reference is supplied. This closes the knowledge/compute implementation, not the external engineering approval.
  - [x] Reconcile Example 10-1 material states, KFN/KHN group-1 applicability and textbook-stated fatigue factors with original printed pages; retain the unspecified ME/MQ/ML branch as unresolved.
5. [x] Add independent Example 10-1 arithmetic regression (printed pp.222–226/PDF pp.225–229). Source correction: printed p.218/PDF p.221 specifies general bending SF=1.25–1.5 and SF≥1.5 specifically for straight bevel gears. Example 10-1 SF=1.4 is not a textbook contradiction. Retain the existing conservative project SF≥1.5 spur-gear policy without claiming it is a textbook requirement. Baseline CI run 50524726199: 410 tests passed. Current reconstructed Linux workspace and GitHub Actions run 50578564422 both passed 417 tests (head b1bd890a). Windows full-suite testing still pending.
- [x] Complete source-legend material crosswalk and source-overlay review for Fig.10-20(a/b): panel a five traces/30 points, all 30 within 5 px; panel b four traces/28 points, all 28 within 2 px; preserve estimate-only gate (2026-12-20; existing regressions included in 518-test CI run 50601397638).
- [x] Independently visually verify Fig.10-20(d/e) material-family line styles against the 600-dpi original legend; refine condition-gate status to distinguish source mapping from engineering approval; correct the Fig.10-20(e) audit PDF hash typo (2026-12-20; CI run 50601397638, 518/518).
- [x] Propagate conservative full-span scan/grid-skew bounds into a new Fig.10-13 v4 uncertainty dataset and inverse-calculation payload; preserve v3 raw coordinates/values, use linear worst-case halfwidth addition, retain estimate-only gate (2026-12-20; CI run 50600811307, 518/518).
- [x] Correct Example 10-1 fatigue-cycle regression to include two shifts/day and the final 77/24 tooth ratio; add a regression confirming both gear cycle counts lie beyond every registered Nc endpoint for Fig.10-18/19 (2026-12-20; CI run 50600457783, 517/517).
- [x] Correct Chapter 10 source interpretation and quarantine known incorrect trace data; verify corrected source references, candidate status and Eq.(10-14) rejection with regressions (2026-12-20, v1.71).
- [x] Add a non-release inverse Figure 10-13 interface: estimate KFβ from supplied KHβ and b/h using the 67 v3 source-image estimates, piecewise-linear inverse interpolation, propagated reading uncertainty and strict no-extrapolation; preserve estimate-only status (2026-12-20, v1.93; five regression tests; GitHub Actions run 50597390062 passed all 506 tests on Python 3.11/Linux).
- [x] Connect exact-grid Table 10-4 KHβ selection to Figure 10-13 inverse KFβ estimation; retain source-anomaly blocking, no extrapolation, full provenance and non-release state (2026-12-20, v1.94; four regression tests; GitHub Actions run 50597622365 passed all 510 tests on Python 3.11/Linux after correcting one test's expected validation message).
- [x] Assemble straight-spur-gear load factors from Table 10-2 KA, Figure 10-8 KV, Table 10-3 KFα/KHα, Table 10-4 KHβ and Figure 10-13 KFβ; preserve explicit curve-C choice, KA lower-bound ambiguity, source-anomaly blocks, no extrapolation and estimate-only result gate (2026-12-20, v1.95; five regression tests; GitHub Actions run 50597819678 passed all 515 tests on Python 3.11/Linux).
- [x] Reconcile the ten Fig.10-20/10-21 material-panel applicability rows with current trace inventory and source-review status; preserve historical endpoint datasets separately and retain unresolved branches/no-design-release gates (2026-12-20, v1.96; regression update; latest code CI 516/516 passed in run 50599703723).
- [x] Produce a reproducible, estimate-only source-image centerline trace for Fig.10-19 KHN (156 points, four groups; printed p.219/PDF p.222); retain axis anchors, crop/page hashes, per-point uncertainty and no-release status (2026-12-20, v1.72; five regression tests; CI success).
- [x] Produce a reproducible, estimate-only source-image centerline trace for Fig.10-18 KFN (269 points, four groups; printed p.218/PDF p.221); correct the legacy axis-anchor coordinate mismatch, retain hashes and per-point uncertainty (2026-12-20, v1.73; five regression tests; CI success).
- [x] Extend Fig.10-20(c) from five right-hand labelled curves/30 points to five additional left-side local branches/27 points; retain quality labels, observed line style, source hashes, axis provenance and unresolved material-family crosswalk (2026-12-20, v1.74; five regression tests; CI success).
- [x] Cross-check all ten Fig.10-20(c) branches against the original 600-dpi legend: map five right-hand solid branches by thick/thin stroke weight and two left dashed branches by dash-dot/dashed pattern; keep three ambiguous left solid fragments as dual candidates, no geometry auto-joining, no design release (2026-12-20, v1.87; five regression tests; GitHub Actions run 50593076635 passed all 486 tests on Python 3.11/Linux).
- [x] Cross-check Fig.10-21(c) right five branches and left five fragments against the 600-dpi source legend: map all five right branches and three left dashed/dash-dot fragments; keep two left solid fragments as dual candidates; preserve 61 estimate-only points and no-design-release gate (2026-12-20, v1.88; regression updates; GitHub Actions run 50593876401 passed all 486 tests on Python 3.11/Linux).
- [x] Structure Fig.10-20(d/e) into six material/treatment applicability branches, separate core-hardness/J=12 mm gates and HRC/HV axis rules; preserve not-digitized/not-release status (2026-12-20, v1.75; CI success, 438 tests).
- [x] Digitize Fig.10-20(d/e) on the 600-dpi source raster: d has six branches/51 points; e has eight branches/69 points; calibrate HRC/HV axes independently, preserve no-extrapolation and treatment/condition gates; all 120 points remain estimate-only/not-design-release (2026-12-20, v1.92; cross-file regression; GitHub Actions run 50597148431 passed all 501 tests on Python 3.11/Linux).
- [x] Upgrade Fig.10-21(a) from 28 local candidate points to six source-image centerline traces/228 points; map three cast-iron families and ME/ML=MQ branches from the original legend, cross-check all 28 legacy points within 3.61 px (2026-12-20, v1.76; seven regression tests; CI success, 445 tests).
- [x] Extend Fig.10-21(c) with five left-side local branches/27 estimate-only points; preserve original quality labels, provisional line-style observations, 600-dpi source-page/crop hashes, axis calibration and uncertainty; leave four-family material crosswalk unresolved (2026-12-20, v1.77; five targeted regression tests pass locally; GitHub Actions run 50586262022 passed all 450 tests on Python 3.11/Linux).
- [x] Trace Fig.10-21(d) thin-solid surface-hardened steel/cast-steel ME/MQ/ML branches (18 estimate-only points); independently calibrate HRC and HV axes, preserve effective-layer-depth gate, and leave thick-solid carburized-steel branches pending (2026-12-20, v1.78; five targeted regression tests pass locally; GitHub Actions run 50586933920 passed all 455 tests on Python 3.11/Linux).
- [x] Add sparse source-image candidates for the thick-solid carburized-steel ME/MQ/ML branches in Fig.10-21(d) (3 points per branch; 9 additional points, 27 total across six branches); explicitly retain grid-overlap ambiguity and no-release status (2026-12-20, v1.79; five targeted regression tests pass locally; GitHub Actions run 50588086264 passed all 455 tests on Python 3.11/Linux).
- [x] Digitize the six visible Fig.10-21(e) branches as 75 source-image centerline estimates with separate HRC/HV calibrations, source crop hashes, no HRC extrapolation and no-design-release gates (2026-12-20, v1.90; GitHub Actions run 50595768787 passed all 491 tests on Python 3.11/Linux).
- [x] Digitize Fig.10-20(d) six visible carburized/surface-hardened steel branches as 51 source-image centerline estimates; preserve core-hardness/J=12 mm/effective-layer-depth gates, separate HRC/HV axes, terminal MQ step and no-release status (2026-12-20, v1.91; GitHub Actions run 50596375032 passed all 496 tests on Python 3.11/Linux).
6. [x] Chapter 10 knowledge/compute closeout gate passed and reported; all estimate-only fatigue chart data remain fail-closed. Next phase: synchronize the local repository, implement/run the SolidWorks 2023 stepped-shaft adapter, create/save/reopen one SLDPRT, compare measured dimensions and volume, then generate and inspect a drawing.
7. Continue CAXA and AutoCAD 2D drawing automation after the SolidWorks model/drawing consistency gate is proven.


## Chapter 10 closeout boundary (2026-12-20)

The knowledge-base and calculation-engine implementation for Chapter 10 is closed. This does **not** promote scanned chart estimates to design-release data. All chart-derived KV, KFβ, KFN, KHN, σFlim and σHlim values remain estimate-only unless independently reviewed and approved with a real approval reference. The Eq.(10-14) API rejects unapproved values and mismatched figure/material/hardness/quality/page pairs. Unresolved short solid branches in Fig.10-20(c)/10-21(c), Example 10-1's unspecified ME/MQ/ML branch, post-Nc empirical selections, and Fig.10-21(d)'s sparse carburized-steel candidates remain explicitly blocked rather than guessed. Future real designs must supply independently approved source data or remain blocked at the fatigue allowable-stress gate.


## Phase 7 — Codex 可复现验收

- [x] 共享实现、操作说明和证据归档规则见 [AGENTS.md](AGENTS.md)。
- [ ] 在 Codex 新会话完成五段轴原生模型及工程图金样验收。
- [ ] 核实外部试点依赖、注册与工具发现，保留实际版本和日志。
- [ ] 分别验证 AutoCAD 与 CAXA 原生文件保存、重开和回读。

## Phase 7A — External CAD repository pilots (2026-12-20)

- [x] Establish a staged external CAD pilot register with source URLs, pinned versions, licenses, compatibility claims, install state, and Codex reproducibility requirements: [EXTERNAL-CAD-PILOT-REGISTER.md](10-Documentation/EXTERNAL-CAD-PILOT-REGISTER.md).
- [ ] Stage 1 primary: finish isolated dependency installation for `wzyn20051216/solidworks-automation-skill` and register its MCP server for the shared local host without replacing the existing MCP configuration.
- [ ] Stage 1: verify the same MCP server and identical tool schemas are discoverable independently from a fresh Codex session.
- [ ] Stage 1: complete SolidWorks 2023 five-step shaft native SLDPRT + SLDDRW save/close/reopen/readback acceptance in both entrypoints; stop the same compatibility blocker at two hours and record a fallback decision.
- [ ] Stage 2: after Stage 1 reaches a recorded pass/stop decision, user-confirmed CAXA CAD 2023 meets the stated minimum; verify the installed executable/product information, then trial `phosugar/caxa-mcp` v0.3.0 and verify native EXB save/reopen and Codex reproducibility.
- [ ] Stage 3 AutoCAD fallback: only if the primary AutoCAD subskill mini-test fails, trial `puran-water/autocad-mcp` v3.2.0 against the user-confirmed full AutoCAD 2023 installation; verify native File IPC/DWG save-reopen before claiming compatibility.
- [ ] Stage 3 SolidWorks reference fallback: only after Stage 1 fails; evaluate `Haruhi764/OmniSolidWorks-Skill` as reference first, without replacing the primary pilot.

</details>
