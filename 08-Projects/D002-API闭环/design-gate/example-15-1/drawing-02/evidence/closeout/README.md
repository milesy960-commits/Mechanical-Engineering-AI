# T-001 收尾 · 尺寸文字与公差回读

第四轮 a4d2019 已验收。本次使用 SolidWorks 2023 SP5.0 和 Windows PowerShell 5.1 STA，从 [零件](../../review-07/run-A/stages/00-base/SteppedShaft-00-base.SLDPRT) 重新生成图纸。仅供流程验证，未作制造放行。

## 验收方法

- [目标表](../../leader-plan.json)不含公差框数值。按视图、符号类型和框体位置匹配，不按数值或箭头位置倒推目标。相同符号按框体从左到右对应轴段，主视图较低的粗糙度符号对应轴肩，剖面按上下区分槽侧和槽底。改变视图顺序、轴肩布局或框体顺序时需重新核对映射。第二根轴尚未验证。
- [导出前检查](../../../../../../../01-SolidWorks/drawing-stages/AnnotationGeometry.cs)读取显示文字的宽高、角度、基点，分开检查数值、正负号、公差、配合代号。所有尺寸文字框与所有尺寸线及界线线段相交即拦截，允许边缘相切，计算容差 0.001 mm。保留既有基准、对称度、轮廓、引线、图框和标题栏检查。
- [排版](../../../../../../../01-SolidWorks/drawing-stages/PrintLayoutFix.cs)将槽深尺寸文字居中，键宽采用 2.5 mm 字高、0.88 宽度系数，不改尺寸和公差。临时图目检发现 49 上偏差接近圆弧，正式图的两条槽深尺寸线再下移 3 mm。见 [A-A](run-A-A.png) 和 [B-B](run-A-B.png)。
- [临时 JSON](params/drawing-parameters.json)与[正式 JSON](../../drawing-parameters.json)分开。[临时整图](../../review-10/variant/D002-15-1.png)和[重开日志](../../review-10/variant/run.log)显示第 1 段键槽对称度 0.020，第 1、4 段径向跳动 0.030。其他四框按原值回读。正式图对应值为 0.012、0.025、0.025。
- [编译](build.log)、[镜像与流水线](pipeline.log)、[Python 单测](unit.log)。[链接报告](links.tsv)逐个读取仓库文件，匹配页内标题，外部链接跟随重定向并记录 HTTP 状态。

## 复现

在仓库根目录打开 Windows PowerShell 5.1 STA。确认没有运行中的 SolidWorks，已安装 GB A2 模板和 pdftoppm。在保留基线零件的全新工作副本中为输出指定新目录，避免覆盖归档。运行 [run.ps1](run.ps1) 时 variant 使用独立参数，其余名称使用正式参数。原生图应保留对应 stages/00-base 零件。用 [summarize.py](summarize.py) 汇总三份图的重建和重开结果。两次反例分别将 review-09/run-A 和 review-08/run-A 的原生图传给 [反向测试](../../../../../../../01-SolidWorks/test-leader-landings.ps1)，前者加 -CheckDimensions，并传入正式 -ParameterJson 与全新 -OutputDirectory。

## 实测记录

[连续批次](batch.log)按临时、正式 A、正式 B 的顺序从零件运行。临时 1 次尝试 1 次成功，正式 2 次尝试连续成功 2 次。共 3 次完整运行，无失败或超时。单阶段排版试验、预期拒绝的反例不计入出图次数。

| 使用参数 | 整图 | 重建 | 重开 | 进程 |
|---|---|---|---|---|
| variant | [PNG](../../review-10/variant/D002-15-1.png) | [日志](../../review-10/variant/stages/12-PrintLayoutFix/run.log) | [日志](../../review-10/variant/run.log) | [退出记录](../../review-10/variant/solidworks-process.log) |
| run-A | [PNG](../../review-10/run-A/D002-15-1.png) | [日志](../../review-10/run-A/stages/12-PrintLayoutFix/run.log) | [日志](../../review-10/run-A/run.log) | [退出记录](../../review-10/run-A/solidworks-process.log) |
| run-B | [PNG](../../review-10/run-B/D002-15-1.png) | [日志](../../review-10/run-B/stages/12-PrintLayoutFix/run.log) | [日志](../../review-10/run-B/run.log) | [退出记录](../../review-10/run-B/solidworks-process.log) |

三图两阶段共 [42 条框值](frames.tsv) 和 [138 条尺寸检查](dimensions.tsv)，未发现尺寸文字与尺寸线、界线相交。两套正式图 [PNG 哈希一致](files.tsv)，[整图对齐](png.tsv)最大偏差 0.0577 mm，[PDF 矢量复测](pdf.tsv)30 项通过，最大误差 0.0455 mm。原始 DWG 尚未进行 AutoCAD、CAXA 验收。CI 未验证。

## 最终反向测试

review-09/run-A [检出 6 处尺寸压线](dimensions/rejected/run.log)，[拦截成功](dimensions/result.json)。review-08/run-A [引线检查日志](leaders/rejected/run.log)与[拦截结果](leaders/result.json)确认全部预期错误。两次导出均返回 1，输出文件数均为 0，源图哈希未变。[最终进程数为 0](process-final.log)。
