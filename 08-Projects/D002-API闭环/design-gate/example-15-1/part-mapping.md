# D002 新旧字段对照

保留五份原件，attachments 依表中顺序列出。旧文件后两级路径以本文件所在目录为根。校验见 01-SolidWorks/part-schema/tests/test_contract.py 的 test_migration。

|来源|旧字段 → part.json|恢复规则|
|---|---|---|
|shaft.json|units、axis、segments → 同名字段，其他键 → trace.base|去掉轴向正号及新增段 ID，保留原始轮廓、轴段索引、基体积及未放行状态|
|model-02-input.json|keyways → slots，left_end_holes → holes，shoulder_fillets/end_chamfers → finishes.fillets/chamfers，base 和方向 → trace.features|D 序号还原段索引，去掉新增槽 ID 和方向标签。螺纹孔仍用原总深，未改图|
|drawing-02/axial-dimensions.json|整数组 → axial_chain|逐行保留端点、偏移及参考标志|
|drawing-02/drawing-parameters.json|title → id/title/material/notice；datums → datums 的轴引用；原字段与 schema、units、面别名存 trace.drawing|fit_tolerances → fits，technical_requirements → technical，geometric_tolerances → gtol，feature/symbol/value → target/kind/mm，datum 保留|
|drawing-02/leader-plan.json|全部布局字段 → layout，targets 的 roughness 改用 face 引用|原显式数值按面还原为字符串；两处肩面保留原 feature 引用|

## 粗糙度归并

- 左右轴承座分别为 D3、D7 外圆。第一段配合面为 D1。第二段密封与全长别名均指 D2.cylinder，数值相同，原依据分别保留。D4.cylinder 来自 leader-plan 的 Ra-D4，**依据待核**。
- x=82、272、366 对应 D1.end、D4.end、D6.end。两处定位肩沿用设计选择。K1、K4 分别指第 1、4 段的槽。sides 表示两侧，floor 表示底面。旧公共底面值从两槽一致值恢复。remaining 为其余表面。
- technical 中保留原始注释供对照，不能作为另一套数值输入。旧文件路径和数值来源见 sources。视图及纸张选项为原流程的补充描述。第二阶段 B 前按 #19 另行复核，不覆盖 review-13。
