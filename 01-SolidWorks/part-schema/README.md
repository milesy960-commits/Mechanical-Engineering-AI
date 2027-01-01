# 阶梯轴参数契约 · 第二阶段 A

仅校验，不连接 SolidWorks，不输出 CAD。测试件只用于流程验证，不用于制造。需要 Python 3.10 以上和 PowerShell 7，校验器仅使用标准库。在仓库根目录按顺序运行。每个进程结束记录退出码，负例单独运行。

## 新会话复现

```powershell
$PSVersionTable.PSVersion.ToString()
python --version
pwsh -NoProfile -File 01-SolidWorks/run-shaft.ps1 -PartDirectory 08-Projects/D002-API闭环/design-gate/example-15-1 -ValidateOnly
pwsh -NoProfile -File 01-SolidWorks/run-shaft.ps1 -PartDirectory 08-Projects/T002-shaft-beta -ValidateOnly
python -X utf8 -B -m unittest discover -s 01-SolidWorks/part-schema/tests -v
python -X utf8 -B 01-SolidWorks/part-schema/tests/check_mutations.py
Push-Location 03-Python
try { $env:PYTHONPATH="$pwd/src;$pwd"; python -X utf8 -B -m unittest discover -s tests/unit } finally { Pop-Location }
```

预期先后显示 PASS D002-15-1 和 PASS shaft-beta，契约测试及原单测均返回 0。独立积分与手工基线 183771.319 mm³ 的差不得超过 0.01 mm³。以下负例须非零退出，错误含“未实现”。

```powershell
pwsh -NoProfile -File 01-SolidWorks/run-shaft.ps1 -PartDirectory 08-Projects/T002-shaft-beta
```

## 数据约束

part.schema.json 为 Draft 2020-12。validate_part.py 解释本契约使用的结构关键字，并检查跨字段约束。长度为 mm，Ra 为 μm，段按 +X 排列，原点在左端中心，键槽朝 +Y。每个数值在 sources 中用从根开始的字段路径登记来源，数组从零起算。附件与计算证据只允许指向零件目录内已有非空文件。原 leader-plan 相对路径按 drawing-02 解析。

- geometry_only 强制 release=false。design 还需 operating_conditions（torque_Nm、speed_rpm）、明确材料及 calculation_evidence。通过仅代表结构、路径及所列几何条件成立，不能代替证据内容审核、强度验算或制造放行。
- 空数组与遗漏字段不同。段与槽 ID 全局唯一。基准引用段轴线，组合基准逐个解析。仅 roughness_um 储存数值，标注引用面键。D002 的 trace、layout 为迁移追溯数据，详见[对照表](../../08-Projects/D002-API闭环/design-gate/example-15-1/part-mapping.md)。
- 反测逐个创建临时副本，在子进程执行真实入口，断言非零退出、准确字段路径及目录内无新增文件。test_migration 从新契约重建旧对象，按 JSON 结构及值比较，忽略排版与对象键顺序。手工 expected.json 不由被测程序生成。体积以圆柱和减去胶囊形槽在圆柱曲面下的积分计算。

## #18 返工后的统一引用

段、槽、孔分别用 D、K、H 加序号命名，引用按实际 ID 查找，序号不能代替存在性检查。D002 第二个槽沿用 K4。两份输入都采用以下语法。旧项目别名仅供 trace 还原，不能当作目标。

|字段|解析与拒绝条件|
|---|---|
|gtol.target|圆柱度、径向跳动用 D1.cylinder 形式，轴向跳动用真实端面如 D6.end，对称度用槽 ID 如 K1。引用对象类型错误也拒绝。|
|axial_chain|每项必须给 start、end 两个段边界引用，例如 D1.start 到 D4.end。按各段累计长度展开，严格递增。offset_mm、reference 为可选排版信息。|
|slot_dimensions|槽 ID 加 length、width、diameter_minus_depth、gap_to_end 或 start_from_segment，例如 K1.width。|
|views|main 固定 front，end 为 left 或 right。sections.slot 引用槽，station 为 straight_midpoint，label 与基准和其他断面不重复。details 引用相邻半径不等的台肩，breakouts 引用实际孔 ID。|
|datums、fits、layout|基准引用段轴线，配合引用段外圆或已声明槽尺寸，布局下置顺序引用段。引线面须归属目标段，Ra 还需匹配唯一面值。|

## 几何判定与边界

- 以左端中心为原点，沿 +X 累加长度。轴向孔由 end 指明钻入端，圆心距为 hypot(y,z)。端面有效半径取首段或末段半径减对应倒角的径向退让量（当前等距 45° 倒角）。销孔按名义直径，M 螺纹孔口按公称大径。圆心距加孔口半径不得超过有效半径，允许相切。
- 从钻入端逐段检查。圆心距加钻孔半径超过某段外半径时，可用长度止于该段近侧边界，否则上限为总长。右端钻入用总长减段末站位。销孔用 depth_mm，螺纹底孔用 drill_total_depth_mm，均须大于零且不超过上限。螺纹深度还须不超过底孔深度，攻丝范围按大径复核。此处不推断钻尖圆柱深度，不处理 #19。
- 当前槽均沿 +Y，共用同一轴向母线。同段起止相同即重复，即使 ID 不同也拒绝。其余同段槽若 min(终点) 大于 max(起点)，即有正长度交集，拒绝包含与局部重叠。端点相接允许。C 槽仅允许左端开口。以上为名义几何检查，不替代最小壁厚、孔槽干涉或强度验算。
- 本版预期 26 项契约测试，另有 11 个撤除条件试验。check_mutations.py 在临时副本逐次令单个判断恒真，真实子进程反测必须产生 unittest 断言失败。编译失败、测试加载失败和意外通过均不计成功。
