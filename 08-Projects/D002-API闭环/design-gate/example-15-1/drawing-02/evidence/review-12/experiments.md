# T-005 单阶段试验

前四次标注和局部剖试验使用 review-11/run-B 的阶段副本，未计入从零件完整冷启动次数。失败时只保留摘要及相关日志，正式图纸以完整流程输出为准。

## 标注重建

1. [第一次](probe1/run.log)　原生 `swTolFITWITHTOL`、`SetFitValues`、`ShowTolParenthesis` 设置 6 个配合，偏差未变。D1 排版越出净空。`IGtol.SetFrameValues2` 传入公共基准后仍读到带括号的两个子基准。`AutoInsertCenterMarks2` 返回后端视图中心标记计数为 0。本次重建共 14 项失败。
2. [第二次](probe2/run.log)　D1 净空不足时整体外置。公差框的 `IGtolFrame.SetSymbolXml` 写入单个基准格，三个框均显示 A-B。`IDrSection.SetLabel2` 设置断面，`IDetailCircle.SetLabel` 设置Ⅰ。按引线端点差调整后 5 处方向通过，右圆柱度引线穿过轴肩跳动框，1 项失败。
3. [第三次](probe3/run.log)　按外侧圆柱度箭头调整端面跳动框位置。移动断面标题，重建 0 项失败。
4. [第四次](probe4/run.log)　端视及两断面分别按可见最大圆边选择实体，`InsertCenterMark3` 均返回对象，`GetCenterMarkCount` 仍为 0。重建 0 项失败。是否出现在纸面须看最终 PDF。

## 局部剖接口

- [首次完整出图停止位置](attempt-1/run.log)　`CreateSpline2` 使用自然端点，`Closed spline selection failed`。见[本次进程记录](attempt-1/run-A-solidworks-process.log)。
- [试验一](break1/run.log)　关闭自然端点后 `ISketchManager.CreateSpline2` 和 `CreateSpline` 均未取得有效对象。
- [试验二](break2/run.log)　创建并选中 13 段闭合圆弧，`IDrawingDoc.CreateBreakOutSection` 返回 false。
- [试验三](break3/run.log)　`CreateSpline3` 和 `IModelDoc2.CreateSpline` 均未取得有效样条。单选圆弧链成员，`CreateBreakOutSection` 仍返回 false。
- [试验四](break4/run.log)　按[官方示例](https://help.solidworks.com/2024/english/api/sldworksapi/create_breakout_section_example_vb.htm?format=P&value=)先选择视图，分别尝试视图和图纸坐标，仍返回空。此结果限本机本次工程图及尝试的调用方式，原因未知。

## 完整流程失败与复测

1. 第一次在局部剖处失败，见上文。保留原生圆形边界，孔轴线连续显示。未用草图线替代原生边界。
2. 第二次导出后人工复核失败。[断面截图](attempt-2/section-left.png) 可见符号缺文字。旧字段 swSFSymbolMaximumRoughness 有数据，但切换 2002 版符号后纸面未显示。改用 ISFSymbol.SetText 的 swSFSymbolRoughnessValue1，增加逐项比对显示文本的检查。[运行记录](attempt-2/run.log) · [退出记录](attempt-2/solidworks-process.log)
3. 第三次 10 条显示值正确，符号范围变大，出现 6 条冲突，涉及 F 剖切标识、A6/A7 界线、基准 B 及其引线、第二键宽尺寸线。[被拦截的记录](attempt-3/run.log) · [退出记录](attempt-3/run-A-30e460ed6d9349059531e9d87b40c38a-solidworks-process.log)
4. [第五次单阶段复测](probe5/run.log) 使用第三次完整流程的第 11 阶段副本。调整剖切标识侧间距、外侧轴承和轴肩符号位置，槽底符号向外让开尺寸线，重建 0 项失败。与前四次标注试验一样不计入冷启动次数。

5. 第四次完整出图重开通过，但 PDF 复核不通过。[记录](attempt-4/run.log) 中 D1 外置偏差与剖切箭头相碰。端视图生成阶段主视图左移，图纸坐标下的轴线未随动。改用主视图草图坐标，按剖切位置为外置偏差留出空间。剖切箭头按当前向右剖切方向和字高估算保护范围，第二根轴若改变方向须另核。[退出记录](attempt-4/solidworks-process.log)
6. 第五次在出图期间修改排版检查，轴线生成阶段已结束，此次只用于排查。[第 12 阶段](attempt-5/run.log) 最后停在主视图 GetPolylines7，监控在 [300 秒无活动后超时](attempt-5/timeout.log)，根因未知。监控退出后按 PID 40276 及启动时间戳 639343066362968468 核实归属，停止该进程并确认退出。

7. [第六次](attempt-6/run.log) 已避开剖切箭头，但 Ra1.6 干涉 A3、A8 尺寸界线，被拒绝导出。调整剖切线右侧预留的符号间距。单阶段复测与反向测试均不计入完整试跑。

8. 第七次在[重建](attempt-7/run.log)主视图读取约 27 秒，检查通过。[重开](attempt-7/reopen.log)时同一接口 [GetPolylines7 超时](attempt-7/timeout.log)，原因未知。核对 PID 16124 和启动时间 18:54:51.0401936 后停止该进程。后续在读取主视图前先回收临时 COM 包装对象。这是缓解尝试，不能证明是超时根因，仍分别读取重建和重开后的图线。

9. [第八次](attempt-8/run.log) 孔内轴线已连续，Φ55 的偏差仍被 Ra1.6 的转折引线穿过。把外置文字移至剖切线另一侧，并检查引线各段对直径文字的干涉。
10. [第九次](attempt-9/run.log) 在出图期间调整最终排版，Φ55 局部复核正常。放大后发现 Φ70 偏差的括号碰到轮廓，文字框的 0.5855 mm 余量不足。原生文字回读不含括号弧线，改为两端各额外预留 1.5 mm 的排版间距，空间不足时向基准相反一侧外置。此间距为项目布局策略，并非引用标准限值。首次反向测试 5 例均被拦截，因检查逻辑随后更新，以最终整组重跑为准。

11. [第十次](attempt-10/run.log) 在第 12 阶段主视图 GetPolylines7 再次[超时](timeout-10.log)，根因未知，清理已核对启动时间的 PID 4668。[第六次单阶段复测](probe6/run.log) 使用本次第 11 阶段副本，重建通过。Φ55、Φ70 文字外置净距分别为 4、3.5 mm。
