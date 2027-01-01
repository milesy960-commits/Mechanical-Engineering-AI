# D002 新旧字段对照

保留五份原件，attachments 依表中顺序列出。旧文件后两级路径以本文件所在目录为根。校验见 01-SolidWorks/part-schema/tests/test_contract.py 的 test_migration。

|来源|旧字段 → part.json|恢复规则|
|---|---|---|
|shaft.json|units、axis、segments → 同名字段，其他键 → trace.base|去掉轴向正号及新增段 ID，保留原始轮廓、轴段索引、基体积及未放行状态|
|model-02-input.json|keyways → slots，left_end_holes → holes，shoulder_fillets/end_chamfers → finishes.fillets/chamfers，base 和方向 → trace.features|D 序号还原段索引，去掉新增槽 ID、方向标签及孔 ID 和端别。螺纹孔几何保留原总深，图面深度见下文|
|drawing-02/axial-dimensions.json|端点 → axial_chain.start/end|由段边界还原 start_mm、end_mm，偏移及参考标志原值保留|
|drawing-02/drawing-parameters.json|title → id/title/material/notice；datums → datums 的轴引用；原字段与 schema、units、面别名存 trace.drawing|fit_tolerances → fits，technical_requirements → technical，geometric_tolerances → gtol，feature/symbol/value → target/kind/mm，datum 保留|
|drawing-02/leader-plan.json|全部布局字段 → layout，targets 的 roughness 改用 face 引用|原显式数值按面还原为字符串；两处肩面保留原 feature 引用|

## 粗糙度归并

- 左右轴承座分别为 D3、D7 外圆。第一段配合面为 D1。第二段密封与全长别名均指 D2.cylinder，数值相同，原依据分别保留。D4.cylinder 来自 leader-plan 的 Ra-D4，**依据待核**。
- x=82、272、366 对应 D1.end、D4.end、D6.end。两处定位肩沿用设计选择。K1、K4 分别指第 1、4 段的槽。sides 表示两侧，floor 表示底面。旧公共底面值从两槽一致值恢复。remaining 为其余表面。
- technical 中保留原始注释供对照，不能作为另一套数值输入。旧文件路径和数值来源见 sources。视图及纸张选项为原流程的补充描述。第二阶段 B 前按 #19 另行复核，不覆盖 review-13。

## #18 返工对照

- trace.legacy.gtol 以规范目标反查旧名。D3、D7 外圆对应两个轴承座轴线，K1、K4 对应两槽，D1、D4 外圆对应两段径向跳动，D6.end 对应 x=366 端面。trace.legacy.fits 按外圆及槽宽反查旧尺寸名。
- views.details 的 D2.end 对应 x=132，breakouts 的 H1 对应左端螺纹孔，H2 为销孔。断面 E、F 分别对应 K1、K4。旧标识、旧引线名称和特征名仅在 trace.legacy 中保存。layout 的段引用按 D 序号还原，L 序号按原排列关联旧引线元数据。
- 轴向尺寸链用段起点和终点描述，恢复时直接读取各段原始站位。K1 为开口槽，K4 另有至右肩间距。原五份 JSON 按对象和数组逐项比较，不覆盖源文件。
- 第二轴参数采用同一套引用。手工 expected.json 保持不变，测试按 D1、D2、D3、D4、K1 依次映射到 left、hub、seat、tail、drive，仅用于读取原独立基线。

## #19 · review-14 孔深与图面字段

H1 的 drill_total_depth_mm=23 是从端面到 118° 钻尖顶点的距离。圆柱段深度为 23 − (6.8 / 2) / tan(118° / 2) = 20.9570738953 mm。实际由 ShaftTappedHole 同轴圆柱面两圆边 X 坐标差回读。用户确认按整毫米注为孔深 21，差 0.0429261047 mm，图面核对允差 0.05 mm。该允差仅用于回读比对，不是孔深制造公差。有效螺纹深 18 mm，用户确定内螺纹公差带 6H。未改钻孔、螺纹或钻尖几何。

drawing-parameters.json 的 hole_annotation 对应 part.json 的 trace.drawing.hole_annotation。feature 选择模型特征，fit 为图面螺纹公差带，cylinder_depth_mm 为图面标称值，tolerance_mm 为比对上限。通用脚本使用原生螺纹规格、有效深度、圆柱直径与实测深度判定。图面技术要求与 technical 同步。表面粗糙度数值不变，remaining 由标题栏附近的图纸级表面结构符号表达。引线 fraction 仅改变图面落点。
