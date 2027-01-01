最新返工见[两轴整图和反测](rework/README.md)。以下为 45b2001 的历史记录。

# T-002 B2 · #24 视图和基本尺寸

执行版 96ca43167d7d421add76df84a813291725c6e011。两根轴从各自的 part.json 生成，均标“中间稿，不用于制造”。[命令和边界](../../01-SolidWorks/part-schema/README.md) · [运行顺序](cold.log)。每轮每轴先 -ModelOnly，再由 -ViewsOnly 打开同号零件。两个进程独立冷启动，均有 process.log。原生图引用同级运行目录下的 native/FeaturedShaft-native.SLDPRT，迁移时一起保留。

|零件|第一轮|第二轮|视图与断面站位 mm|
|---|---|---|---|
|D002|[整图](../../08-Projects/D002-API闭环/design-gate/example-15-1/runs/b2-a/views/views.png)|[整图](../../08-Projects/D002-API闭环/design-gate/example-15-1/runs/b2-b/views/views.png)|主视、左端、E-E 36、F-F 234|
|shaft-beta|[整图](../../08-Projects/T002-shaft-beta/runs/b2-a/views/views.png)|[整图](../../08-Projects/T002-shaft-beta/runs/b2-b/views/views.png)|主视、左端、E-E 68|

## 逐项差异

[第一轮数据](b2-a.log) · [第二轮数据](b2-b.log)。从仓库根目录运行 `python -X utf8 -B 09-Testing/T002-B2/compare.py b2-a b2-b`。对照映射只放在测试目录。

- shaft-beta 的 4 个直径、3 段长度、总长、槽长、距段起点、槽宽和直径减槽深按 expected.json 逐个核对。12 项差值均为 0。图签与声明用本件 ID，无 D002 文字。
- D002 与 review-14/final-B 对应的 7 个直径、8 个轴向尺寸（含括号参考尺寸）、7 个键槽尺寸共 22 项差值均为 0。review-14 第 23 项 PinOffset 16 mm 是端面销孔定位，不属于本阶段的直径、轴向或键槽清单，未标出。模型保留孔。
- 位置按图框、实体包络和尺寸区间重排，槽宽和槽底尺寸按断面包络外置。未加配合偏差、形位框、基准、粗糙度、技术要求、孔注、放大及局部剖。标题栏为中间稿，不能替代 review-14。
- 各 views/run.log 的两组 CUT、AXES、TEXT、CLEARANCE 分别来自保存前和关闭重开后。核对 1:1 视图、切线 X、中心线、无悬空和无手工覆盖。文字按显示数据检查，字高 3.5 mm，未改宽度系数。图框与视图范围限当前 A2 横版配置。
- [契约](contract.log) · [撤除验证](mutations.log) · [单测](unit.log)。端孔按类型和端别任意组合尚待实施，现已在参数校验时拒绝不支持的组合。

## 完整图回归

使用 review-14 的 run.ps1 -Names b2-regression 从原始零件冷启动。与 review-14/final-B [直接比较原生日志和整图](review-14.log)，23 个尺寸、7 框、4 基准、12 处关联粗糙度及 PNG 哈希一致。原版 check.py 的 [回归输出](regression.log) 沿用 review-13 作为旧基线，所列落点变化是 review-14 已验收的变化。另见[本轮两次输出哈希](hashes.log)。
