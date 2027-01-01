# 阶梯轴参数契约 · 第二阶段 A

仅校验，不连接 SolidWorks，不输出 CAD。测试件只用于流程验证，不用于制造。需要 Python 3.10 以上和 PowerShell 7，校验器仅使用标准库。在仓库根目录按顺序运行。每个进程结束记录退出码，负例单独运行。

## 新会话复现

```powershell
$PSVersionTable.PSVersion.ToString()
python --version
pwsh -NoProfile -File 01-SolidWorks/run-shaft.ps1 -PartDirectory 08-Projects/D002-API闭环/design-gate/example-15-1 -ValidateOnly
pwsh -NoProfile -File 01-SolidWorks/run-shaft.ps1 -PartDirectory 08-Projects/T002-shaft-beta -ValidateOnly
python -X utf8 -B -m unittest discover -s 01-SolidWorks/part-schema/tests -v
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
