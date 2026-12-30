# T-001 · review-11 文字与轮廓复核

## 方法

- [排版](../../../../../../../01-SolidWorks/drawing-stages/PrintLayoutFix.cs)保留图纸默认字高及宽度系数，取消键宽居中，16 N9 和 20 N9 移到剖面中心下方 39 mm，沿原尺寸线外置。调整直径文字时兼顾键槽边与配合代号前的空白。基准和对称度关联规则不变。
- [导出前检查](../../../../../../../01-SolidWorks/drawing-stages/AnnotationGeometry.cs)从当前图纸读取尺寸格式，逐个核对尺寸及其公差共用的字高、宽度系数，并逐段检查显示字高，含偏差、正负号、配合代号。按显示文字框检查尺寸线、界线和可见轮廓。竖排配合代号前后空格使用该尺寸的原生空格宽度扣除。
- 本轮采用纸面 0.45 mm 的保守避让量，补偿文字和轮廓线的印刷宽度。多点曲线根据相邻三点估算弦高，叠加到轮廓检查范围。该值是本次排版选择，未作打印机标定。按文字框判定，可能比逐像素检查更严格。
- 只记录粗糙度双来源。第二根轴通用性测试须统一数据源。当前 [正式参数](../../drawing-parameters.json) 的 surface_roughness 只做校验，[出图](../../../../../../../01-SolidWorks/drawing-stages/FinishProbe.cs)读取 [leader-plan.json](../../leader-plan.json) 的粗糙度。

## 复现与反例

在仓库根目录使用 Windows PowerShell 5.1 STA 和 SolidWorks 2023 SP5.0。先确认没有运行中的 SolidWorks。用 [反向脚本](../../../../../../../01-SolidWorks/test-leader-landings.ps1) 的 -Source 指定 review-10 下对应的 D002-15-1.SLDDRW，-ParameterJson 指定对应参数，-OutputDirectory 使用全新目录。脚本实际调用 ExportFinalProbe，核对拒绝原因、进程返回码、源图哈希和导出文件数。

- run-A 加 -CheckFormat，两处键宽 2.5 mm、0.88 与图纸 3.5 mm、1.0 不符。[结果](final-run-A/result.json) · [日志](final-run-A/rejected/run.log)
- variant 加 -CheckArc，49 上偏差 0 对应 KeyDepthA part=0，文字框顶边 77.1201 mm，靠近 A-A 圆弧离散点 77.5074 mm，落入印刷避让区。[结果](final-variant/result.json) · [日志](final-variant/rejected/run.log)

## 调试记录

1. 初版 [run-A](run-A/result.json) 检出缩字。[variant](variant/result.json) 虽被缩字拦截，但只比中心线漏检圆弧，且 D1 配合代号空格误报。[日志](variant/rejected/run.log)
2. [排版试验一](probe1/run.log) 外置 27 mm 时 B-B 与 Ra6.3 重叠。改为 39 mm。
3. [排版试验二](probe2/run.log) D4 配合代号尾部空格进入避让区，修正空格计量。两次均为单阶段试排，未导出。以上调试不计入从零件完整出图次数。

[流水线](pipeline.log) 16 个共享阶段及镜像检查通过。[Python 单测](unit.log) 628 项通过。

## 完整出图

在全新输出目录运行 [run.ps1](run.ps1)，按临时、正式 A、正式 B 顺序从基线零件开始。保留各自 stages/00-base 供重开。使用 [汇总脚本](summarize.py)核对参数与重建、重开记录。

[批次日志](batch.log)记录临时 1/1、正式连续 2/2，总计 3/3，无失败、超时。[最终进程数为 0](process-final.log)。[尺寸检查](dimensions.tsv)共 138 条，[公差框回读](frames.tsv)共 42 条。两张正式整图 PNG 的 [SHA-256](files.tsv) 相同。CI、AutoCAD、CAXA 未验证。仅供流程验证，不用于制造。

- [临时参数](../closeout/params/drawing-parameters.json) · [整图](../../review-11/variant/D002-15-1.png) · [剖面](variant-sections.png) · [重开](../../review-11/variant/run.log)。0.020，0.030 × 2。
- [正式 A](../../review-11/run-A/D002-15-1.pdf) · [剖面](run-A-sections.png) · [重开](../../review-11/run-A/run.log)。0.012，0.025 × 2。
- [正式 B](../../review-11/run-B/D002-15-1.pdf) · [重开](../../review-11/run-B/run.log)。0.012，0.025 × 2。
