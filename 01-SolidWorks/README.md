# SolidWorks 2023 参数化建模接口

目标是让 Codex 依托本仓库成为 AI 机械工程师。只要求 Codex 实现和验收。能力必须进入共享目录，记录环境、输入、命令、预期结果和证据，使 Codex 新会话可按文档复现。仅留在本地或专属目录不算完成。

共享阶梯轴命令行入口为 [build-stepped-shaft.ps1](build-stepped-shaft.ps1)。运行参数、金样及反向测试见 [一页复现说明](STEPPED-SHAFT-RUN.md)。Codex 已在 SolidWorks 2023 SP5.0 完成零件保存、关闭、重开及实际几何读回。

## 1. 当前已实现的连接层

Python 包 `mechcalc.machine_elements.shaft_cad_parameters` 提供：
- `build_shaft_cad_parameter_payload(geometry)`：接收已验证的 `SteppedShaftGeometry`；
- `shaft_cad_payload_to_dict(payload)`：输出可 JSON 序列化的数据；
- 单位统一转换为 mm；
- 全局 X 轴为轴线，原点为左端面中心；
- 输出每段起止位置、长度、直径，以及用于 360°旋转的封闭半剖面坐标。
- 同时输出理论圆柱阶梯体积和最大直径，作为CAD模型重开后的质量属性/包络校核基准。

## 2. JSON 契约

- `schema_version`：接口版本；
- `part_type`：当前固定为 `stepped_shaft`；
- `units`：固定为 `mm`，CAD 适配器不得猜测单位；
- `axis`：固定为 `X`；
- `origin`：`left_end_face_center`；
- `segments`：轴向分段，按 X 从小到大且连续；
- `revolve_profile_points_mm`：`[x, r]` 半剖面闭合轮廓，绕 X 轴旋转 360°；
- `unresolved_manufacturing_details`：未指定的工艺/制造信息；
- `release_status`：固定为 `geometry_only_not_for_manufacturing_release`。

## 3. 机器可校验的契约与样例
- JSON Schema：`schemas/shaft-cad-parameters-1.0.0.schema.json`。
- 五段阶梯轴样例：`examples/stepped-shaft-5-step.json`。
- 样例理论体积为141764.368493 mm³，适用于不含倒角/圆角的基础阶梯圆柱几何。

## 4. 验收范围

检查实体数、轴向原点和方向、总长、最大直径、各段直径与端面位置、体积。记录示例见 [D002 实机运行](../08-Projects/D002-API闭环/shaft-test/operation-log.md)。

## 5. 历史宏

`03-Python/src/mechcalc/cad/solidworks_2023_shaft_macro.py` 中的 VBA 生成器已废弃。保留原函数签名供既有调用者迁移，旧旋转参数和轴选择曾有错误；建模使用 [共享命令行入口](STEPPED-SHAFT-RUN.md)。另可查阅 [2026-12-18 实机运行宏源码](macros/README.md)。

## 6. 当前不支持

尚未自动生成：倒角、圆角、退刀槽、键槽、螺纹、中心孔、配合、公差、粗糙度和材料属性。不得将未指定特征自动补成“看起来合理”的尺寸。

## 7. 示例测试工况（非设计建议）

五段阶梯轴：Ø25×30、Ø30×35、Ø40×50、Ø30×35、Ø25×30 mm，总长180 mm。无倒角/圆角的理论圆柱阶梯体积为141764.368493 mm³，最大直径40 mm。该值仅作为基础几何模型的独立校核基准；若后续增加1 mm倒角，体积应相应下降，不能拿未倒角模型直接对比含倒角的历史目标值。该组参数仅用于验证计算参数到 CAD 契约的映射，不代表实际工程设计结果。
