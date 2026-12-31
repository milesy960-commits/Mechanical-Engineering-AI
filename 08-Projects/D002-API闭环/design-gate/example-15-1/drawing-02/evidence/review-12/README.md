# T-005 阶梯轴工程图复核 · review-12

[复现命令](reproduce.md) · [失败与接口试验](experiments.md) · [13 检查清单](../../../../../../../01-SolidWorks/GB-DRAWING-CHECKLIST.md) · [14 参数来源](../../../parameter-sources.md) · [来源表变更](https://github.com/milesy960-commits/Mechanical-Engineering-AI/commit/c6a207fbb73c3d5e2354e8d7967829947c63b375)

**部分完成，等待验收。** 第 6 项局部剖仍为圆形，未取得可供原生局部剖使用的波浪线。第 9 项没有查到能直接用于两处肩面的教材页码和表号，未填数值。未改轴几何、键长、偏差或原有 Ra。未改 DWG 导出配置。

## 验证记录

正式参数完整冷启动共 12 次，最终版连续成功 2 次。第 1–10 次包括未通过人工核对、运行期间调整排版及超时的试跑，均未计成功。第 5、7、10 次主视图 GetPolylines7 超时，原因未知。单阶段试验及反向测试另计。

|次序|SolidWorks 2023 进程|与基线重开值逐项比对|归档|
|---|---|---|---|
|11|[43296](../../review-12/run-A/solidworks-process.log)|[23 尺寸、7 公差框、4 基准一致](run-A-compare.log)|[run-A](../../review-12/run-A/) · [日志](../../review-12/run-A/run.log)|
|12|[24220](../../review-12/run-B/solidworks-process.log)|[23 尺寸、7 公差框、4 基准一致](run-B-compare.log)|[run-B](../../review-12/run-B/) · [日志](../../review-12/run-B/run.log)|

两次重建与重开均为 0 项失败。10 个 PDF 局部逐一比对，PNG 字节一致。[流水线 16 阶段](pipeline.log)与[628 项单测](unit.log)通过。

[review-11/run-B 的逐对象拦截日志](regression-final/review-11-run-B/rejected/run.log) 共 19 项。直径文字 D1、D4，配合 D1、D3、D4、D7、KeyWidthA、KeyWidthB，三个跳动框的公共基准，两断面和一处局部放大标识，三个跳动和两个圆柱度箭头。旧图以动态计算的外置净空判定，负值是距离外置要求的差额，不是实际压线深度。

最终 5 例全部按预期拒绝，零导出，原始文件哈希不变。[review-08-run-A](regression-final/review-08-run-A/result.json) · [review-09-run-A](regression-final/review-09-run-A/result.json) · [review-10-run-A](regression-final/review-10-run-A/result.json) · [review-10-variant](regression-final/review-10-variant/result.json) · [review-11-run-B](regression-final/review-11-run-B/result.json)

## 图面核对

[基线 PDF](../../review-11/run-B/D002-15-1.pdf) 与 [本轮 PDF](../../review-12/run-B/D002-15-1.pdf) 均直接按 8 px/mm 渲染局部。点击查看原尺寸。标准条款与可查原文见检查清单。未核到条款的细节按 #14 要求核对，不能据此作整张图国标合规声明。

|项目|review-11/run-B|review-12/run-B|
|---|---|---|
|1、2、3、8 主视图|![修改前](before/fits.png)|![本轮](after-run-B/fits.png)|
|4 局部放大|![修改前](before/detail.png)|![本轮](after-run-B/detail.png)|
|5、10 端视图|![修改前](before/end.png)|![本轮](after-run-B/end.png)|
|5、7、11 左断面|![修改前](before/section-left.png)|![本轮](after-run-B/section-left.png)|
|5、7、11 右断面|![修改前](before/section-right.png)|![本轮](after-run-B/section-right.png)|
|6 局部剖|![修改前](before/break.png)|![本轮](after-run-B/break.png)|
|7 粗糙度|![修改前](before/roughness.png)|![本轮](after-run-B/roughness.png)|
|9 左定位肩 82|![修改前](before/shoulder-82.png)|![本轮](after-run-B/shoulder-82.png)|
|9 右定位肩 272|![修改前](before/shoulder-272.png)|![本轮](after-run-B/shoulder-272.png)|
|12 技术要求|![修改前](before/technical.png)|![本轮](after-run-B/technical.png)|

- Φ55、Φ70 分别向上、下外置，文字距外轮廓 4、3.5 mm。配合代号在前，偏差上下叠写并加括号。公共基准 A-B，断面 E-E、F-F，局部放大 Ⅰ。
- 端视和两断面有十字中心线。端视导入模型螺纹，M8 可见约 3/4 细圆。相切边隐藏，真实台阶轮廓仍保留。两断面标题在各自上方。原生中心标记计数接口仍返回 0，以局部图核对显示。
- 孔内轴线已随主视图移动。局部剖边界仍为原生圆形。CreateSpline 系列未取得可用对象，圆弧链调用 CreateBreakOutSection 返回 false，详见接口试验。
- 粗糙度切换原生 2002 版样式，核对横线下方的 Ra 参数及 10 个显示值。未逐笔验证所有图符比例。两肩不借用相邻圆柱面的 Ra。

## 12 技术要求逐条去向

|序号|处理及信息所在位置|
|---|---|
|1–4|材料及调质硬度、未注公差、去毛刺、其余表面 Ra12.5 均原位保留。|
|5|只删“（设计选择）”。该来源说明转至 parameter-sources.md 的 T-005 节。主视图单个 Ra1.6 未独立说明整段范围，“第2段整段 Ra1.6”仍在第 5 条。|
|6|两端 C2 和从左至右的圆角序列保留，局部放大没有逐处表达整串半径。|
|7|两个断面各只标出一侧 Ra3.2，故保留“键槽两侧 Ra3.2”。销孔对键槽 180° 无其他完整表达，同条保留。|

## 14 来源表核对

按用户核过的濮良贵《机械设计》第十一版 p.395–397、图15-26，记录 p.396 直接给出的两键 16×10×80、20×12×70。左键 C 型与开口方向仍属图示判读。补记 30313（65×140×36）、左侧套筒和右侧 Φ77 轴肩定位。Φ62/Φ65 处教材 R1.6 大于台阶高 1.5 mm，保留待决定。M8 攻丝余量偏紧待确认。上述记录没有触发零件修改。
