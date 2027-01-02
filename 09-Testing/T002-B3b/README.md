# T-002 B3b · #28

通过条件见 [Issue #28](https://github.com/milesy960-commits/Mechanical-Engineering-AI/issues/28)。返工上限两轮，达到上限仍未通过时暂停重定方案。第三轴须由 Claude 在提交后另给参数，原代码不变跑通才可验收。中间稿不用于制造。

## 复现

在仓库根目录使用 Windows PowerShell 5.1、SolidWorks 2023 SP5、Python 3.12、pdftoppm。先关闭自有 SolidWorks 会话。使用未占用的运行号。

```powershell
$part='08-Projects/D002-API闭环/design-gate/example-15-1'
powershell -NoProfile -STA -ExecutionPolicy Bypass -File 01-SolidWorks/run-shaft.ps1 -PartDirectory $part -Full -RunId fresh01
```

替换为 08-Projects/T002-shaft-beta 或本目录 left、right。后两份仅验证单个中心螺纹孔，沿用 beta 外形和 D002 螺纹参数，端别为测试设定。无孔用 beta。-Full 预检后顺序调用建模、原生视图、完整标注，视图步骤不导出 PDF/PNG。模型和视图作为中间文件保留。最终导出前检查保存、重开的两份场景，失败无最终交付文件。DWG 只验证 AC10 文件头，交换质量留 T-006。

本次证据分步执行 -ModelOnly、-ViewsOnly、-CompleteOnly，共用运行号 probe01。两轴分别保留第一轮 final 为 final-a，再从同一份 views/views.SLDDRW 冷启动 -CompleteOnly。每个 final 目录含进程日志、原生回读、检查记录和四种图纸，零件在同级 native。模型和基础视图各生成一次。复核归档用以下命令。

```powershell
python -B -X utf8 09-Testing/T002-B3b/compare.py
python -B -X utf8 09-Testing/T002-B3b/negative.py
```

## 检查边界

[GB/T 17450-1998 第 5.1 条](https://ds.gzccc.edu.cn/suite/portal/blob?filename=104804776.pdf&key=104804776#page=7) 的一般平行线间隙下限为 0.7 mm。程序比较原生标注线段和引线有共同投影部分的垂距，合并重合线。按几何线位测量，未扣除打印笔宽，未对 DWG 再测。B3a 保存场景作反例。其余故障在回读副本注入，不修改原图。

hole_notes 按 hole 引用孔，fit 指定公差带，offset_from 指同端孔。螺纹底孔按模型圆柱深度核对。detail_specs 按段末端面和直径求取样点，给出标签、比例和取样半径。偏心孔缺参照、斜向偏距、非中心局部剖和图幅放不下的第二端投影均拒绝。局部剖保留圆形边界。D4 粗糙度依据待核。

## 实机结果

SolidWorks 2023 SP5 两次完整标注的 gate.json 分别相同。D002 对 review-14 的 23 个尺寸含销孔偏距、两项孔注和放大图 R1.6 均匹配，Ⅰ 为 2:1，局部剖 1 处。布局随视图重新计算。beta 对 expected.json 的 12 项一致。详见 compare.log。两轮 PNG SHA-256 各自一致。

- [D002 整图](../../08-Projects/D002-API闭环/design-gate/example-15-1/runs/probe01/final/annotations.png) DD49E1E3344B3E98C6E6A7AEDDCCC5796ECECFBAF69C7F50B1DD3AE5A9A25007
- [beta 整图](../../08-Projects/T002-shaft-beta/runs/probe01/final/annotations.png) 32775352D96BB86DB83C8F0FF43CF09DD3568828F139F0CF7B0126E761742DB0
- [左端单孔](left/runs/probe01/final/annotations.png) · [右端单孔](right/runs/probe01/final/annotations.png)

32 契约、15 项撤除、628 单测通过。negative.log 记录反例及零导出。运行结束 SolidWorks 进程数为零。
