# D002 DWG 局部图面修复

仅重新处理 SolidWorks 原始 DWG 的副本。原始 SolidWorks 零件、工程图、PDF、尺寸预期和既有导出保留。

- 页码两个数字 `1` 在原始和旧版归一化 DWG 中都独立存在（原图句柄 E3、E4）。页码缺字是国标字体下数字与标签重叠，逐个比较证实字体代码清理没有删除数字。新脚本将页码数字对准各自标签的留白。
- 第 2 段直径原显示块的数值锚点 X=162.988 mm，尺寸线 X=167.500 mm。旧后处理重新生成后文字移至 X=168.375 mm。第一次复测仅去掉 `entupd` 和显式 `REGEN`，仍复现翻边。第二次改为给 DIMSTYLE 及显示块的图形设置线宽，保留原 DIMENSION 实体和显示块中的文字，翻边消除。第三次加入自动审核后通过。
- “更改文件号”“主管设计”在原有单元格内按左右格线重新居中，文字内容不变。对照 Core Console 与 SolidWorks 的 PDF 渲染，确认均未压格线。

两版各逐个比对 62 个文字实体、10 个尺寸实体以及 15 个尺寸显示文字锚点。核对从处理前到保存后重新打开的 DWG，比较去掉字体指令后的文字内容、尺寸定义点和实际显示文字的位置及方向，任何差异均判失败。原图五段直径为 25、30、40、30、25 mm，改径图第二段为 32 mm。两个 Core Console 打印件均已渲染并与对应的 SolidWorks PDF 对照，确认五个直径数字均在尺寸线左侧、页码完整。线宽及字体验证延续前一版标准。

- 原图 [PDF](weight-original-03/SteppedShaft-weight-original-03-dwgfix-03-core.pdf) · [处理前快照与运行日志](weight-original-03/SteppedShaft-weight-original-03-dwgfix-03-core.log) · [重开审核](weight-original-03/SteppedShaft-weight-original-03-dwgfix-03-audit.log)
- 改径图 [PDF](weight-changed-02/SteppedShaft-weight-changed-02-dwgfix-03-core.pdf) · [处理前快照与运行日志](weight-changed-02/SteppedShaft-weight-changed-02-dwgfix-03-core.log) · [重开审核](weight-changed-02/SteppedShaft-weight-changed-02-dwgfix-03-audit.log)
- 首次尝试 [运行日志](weight-original-03/SteppedShaft-weight-original-03-dwgfix-01-core.log)与[重开诊断](weight-original-03/dwgfix-01-position-failure.log)。第二次 [运行日志](weight-original-03/SteppedShaft-weight-original-03-dwgfix-02-core.log)保留。

Work 独立复现待完成。PR 保持草稿。
