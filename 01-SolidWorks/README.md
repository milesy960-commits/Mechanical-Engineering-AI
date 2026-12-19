# SolidWorks 2023 参数化建模接口（阶段 0）

本目录已定义计算引擎到 CAD 自动化之间的第一版稳定数据契约；03-Python中已有实验性SolidWorks 2023 VBA宏生成器，但尚未在用户Windows/SolidWorks 2023中执行验收。当前不能声称已启动软件或生成真实零件。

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

## 4. 验收边界

第一阶段只验收：
1. 计算几何到 CAD 参数的单位转换正确；
2. 各段连续、总长和直径一致；
3. 半剖面闭合且每个台阶位置正确；
4. 输出可被 JSON 序列化；
5. 缺失材料、公差、粗糙度、圆角/倒角、键槽等信息明确暴露，不允许 CAD 宏擅自补值。

后续 SolidWorks 适配器必须另行验证：
- 创建单实体旋转凸台；
- 保存 SLDPRT 并重新打开；
- 测量包络尺寸和体积，与独立几何计算对照；
- 输出关键视图截图；
- 自动生成工程图后检查视图、尺寸、标题栏；
- 记录 SolidWorks 版本、模板、宏版本和运行日志。

## 5. 实验性SolidWorks 2023宏生成器

实现位置：03-Python/src/mechcalc/cad/solidworks_2023_shaft_macro.py

当前生成器能力：
- 对输入payload执行单位、分段连续性、总长、最大直径、独立体积和闭合轮廓校验；
- 进一步逐点重建预期旋转轮廓，拒绝与分段几何不一致的草图轮廓；
- 生成SolidWorks VBA旋转凸台宏，重建模型并保存为指定SLDPRT；
- 运行前要求活动文档为零件且不含已有实体；运行后要求恰好一个实体；
- 对空实体集合、非数组返回和多实体结果进行错误处理。

运行边界：
- 当前宏要求用户先在SolidWorks中打开一个空白零件文档；尚未实现自动定位模板、自动启动SW或自动连接MCP。
- 代码生成测试不等于SolidWorks VBA编译/运行测试。
- 尚未完成真实模型保存、关闭重开、包络/体积测量和截图验收。
- 在Windows端完成真实运行之前，状态只能标记为实验性，不得作为生产建模接口。

## 6. 当前不支持

尚未自动生成：倒角、圆角、退刀槽、键槽、螺纹、中心孔、配合、公差、粗糙度和材料属性。不得将未指定特征自动补成“看起来合理”的尺寸。

## 7. 示例测试工况（非设计建议）

五段阶梯轴：Ø25×30、Ø30×35、Ø40×50、Ø30×35、Ø25×30 mm，总长180 mm。无倒角/圆角的理论圆柱阶梯体积为141764.368493 mm³，最大直径40 mm。该值仅作为基础几何模型的独立校核基准；若后续增加1 mm倒角，体积应相应下降，不能拿未倒角模型直接对比含倒角的历史目标值。该组参数仅用于验证计算参数到 CAD 契约的映射，不代表实际工程设计结果。
