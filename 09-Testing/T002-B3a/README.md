# T-002 B3a 工程标注验收记录

最新为 [二次返工](rework2/README.md)，另见[第一次返工](rework/README.md)。下文记录首轮，当前 annotations 目录已换为返工后两轮输出。

[Issue #26](https://github.com/milesy960-commits/Mechanical-Engineering-AI/issues/26) · Codex · SolidWorks 2023 SP5 · 代码 a89e92d · 中间稿，不用于制造

## 复现

从仓库根目录运行，使用 Windows PowerShell 5.1、SolidWorks 2023、GB A2 模板、Python 和 pdftoppm。关闭自己的文档后在没有 SolidWorks 进程时运行。每个阶段沿用同一 RunId，已有阶段目录拒绝覆盖。

```powershell
$a='08-Projects/D002-API闭环/design-gate/example-15-1'
$b='08-Projects/T002-shaft-beta'
foreach ($part in $a,$b) {
    $id=[guid]::NewGuid().ToString('N')
    foreach ($mode in '-ModelOnly','-ViewsOnly','-AnnotateOnly') {
        powershell -NoProfile -ExecutionPolicy Bypass -File 01-SolidWorks/run-shaft.ps1 -PartDirectory $part -RunId $id $mode
        if ($LASTEXITCODE) { throw "$part $mode" }
    }
    python -X utf8 -B 01-SolidWorks/shaft-views/negative_annotations.py "$part/runs/$id/annotations"
}
```

本次用已验收的 b2r-a 和 b2r-b 各自的 views/views.SLDDRW 和 native 零件，分别独立冷启动标注。旧快照允许仅修改标注和来源，几何及基本尺寸变化须从建模重新开始。两轮原始回读分别在各自 annotations/saved.json、reopened.json，gate.json 包含按面解析的回读、引用数量、落点、包络及重开差异。以下命令只复核已归档结果。

```powershell
python -X utf8 -B 09-Testing/T002-B2/compare.py b2r-a b2r-b
python -X utf8 -B 09-Testing/T002-B3a/replay.py
python -X utf8 -B -m unittest discover -s 01-SolidWorks/part-schema/tests
python -X utf8 -B 01-SolidWorks/part-schema/tests/check_mutations.py
Set-Location 03-Python
python -X utf8 -B -m unittest discover -s tests/unit
```

## 比对

| 项目 | D002 对 review-14 | shaft-beta |
|---|---|---|
| 基本尺寸 | 22 项，另 1 项销孔偏距不在范围 | 12 项与 expected.json 一致 |
| 配合 | D1 k6、D3 m6、D4 n6、D7 m6、K1/K4 宽 N9 | 无 |
| 其他偏差 | 两槽 d−t 均 0/−0.2 mm，沿用乙 p.136 表14-23，写入 dimension_tolerances | 无 |
| 基准 | A/D3、B/D7、C/D1、D/D4 | A/D3 |
| 形位 | D3/D7 圆柱度 0.005，K1/K4 对称度 0.012 C、0.015 D，D1/D4 径跳 0.025 A-B，D6 右端面跳动 0.015 A-B | D4 径跳 0.03 A |
| Ra | 5 段外圆、3 肩面、两槽侧面与底面共 12 处，D4 Ra1.6 依据待核 | D3 Ra1.6，槽侧 Ra3.2、槽底 Ra6.3 |
| 其余与技术要求 | 标题栏上方 Ra12.5，5 条 | 标题栏上方 Ra12.5，2 条 |

[逐项尺寸](dimensions.log) · [标注对照](compare.log) · [反测](negative.log) · [契约](contract.log) · [撤除](mutations.log) · [单测](unit.log)

保留 B2 的 E-E、F-F 断面标识及中间稿声明。图纸布局与旧基准不同，尺寸及工程要求按引用对照。范围外包括 M8 和其他孔注、销孔偏距、局部放大、局部剖、任意端孔组合及 DWG 交付。

## 边界与检查

配合及偏差使用原生尺寸公差，基准取直径下侧轮廓。按 review-14 的方式用视图草图点承载粗糙度和形位公差引线，点由轴段站位、键槽和尺寸线生成。保存重开核对原生关联数量、悬空状态、数值、落点、符号包络。这不证明后续手工移动尺寸或更改模型后草图点会自动重定位，修改参数后应重新生成。

检查读取原生标注的文字、线段、箭头和断面信息。轮廓采用分段外接矩形及断面、端视图外接方形保守避让。间距检查留 0.2 mm，无法容纳时拒绝导出。按末段与面外法线的点积判断接近方向。负例在两轴真实重开数据的隔离副本上分别注入文字碰符号、压轮廓、压尺寸线、反向接近、轴线交点、丢失关联，实际调用导出前校验进程，检查具体错误及非零退出。没有手工修改原生图来造错。

试跑曾遇到技术要求压线、剖切线碰框、下侧轮廓选择失败和配合显示精度不足，修正后再固定提交冷启动。失败时临时工作图留在系统临时目录，正式目录不发布图纸。

四次冷启动均在同一台机器上完成，22/12 个尺寸值逐项不变。各轴两轮 gate.json 解析结果一致、整图 PNG 哈希各自一致。24 个注入负例均报出预期对象，零导出。另用首次失败样本验证引线避让，见 [shaft-beta 历史试图](rejected/annotations.pdf) 和 [D002 实际导出前中止记录](rejected-native/run.log)。前者是改进检测前生成的失败图，不能作为成果使用。replay.py 在临时目录中重放四份原生测量和两份拒绝样本，远程 CI 不启动 CAD。

- [D002 整图](../../08-Projects/D002-API闭环/design-gate/example-15-1/runs/b2r-b/annotations/annotations.png)
- [shaft-beta 整图](../../08-Projects/T002-shaft-beta/runs/b2r-b/annotations/annotations.png)

## review-14 独立冷启动回归

用原 evidence/review-14/run.ps1 -Names b3a-regression 完整重跑，check.py 通过。对照 final-B/run.log 中 Dimension、GEOMETRY PASS 下的 FRAME_VALUE、DATUM、GB_RA、GB_FIT 和 GENERAL_FINISH 共 53 条，差异为零。PNG 文件哈希相同。[回读](regression-native.log) · [比对](regression-direct.log) · [哈希](regression-hashes.log) · [进程](regression-process.log)。原基准保留。
