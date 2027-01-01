# #18 独立会话复现记录

2027-01-01 · Codex 新会话 01a2cfd5-2f4c-7891-93aa-666e3e347926 · gpt-6.3-astra。第一次在开发工作区验证，以下只记第二次干净提交复现。按 [README](README.md) 执行，无 CAD、无写入。分支 t002-part-contract，前后 HEAD 均为 2c8e13531520ea3e36c8fb5f593042ae6d36ec6a，工作区干净。

|命令（从仓库根目录运行）|实际输出摘要|退出码|
|---|---|---|
|`$PSVersionTable.PSVersion.ToString()` 和 `python --version`|PowerShell 7.7.0，Python 3.12.10|0|
|`pwsh -NoProfile -File 01-SolidWorks/run-shaft.ps1 -PartDirectory 08-Projects/D002-API闭环/design-gate/example-15-1 -ValidateOnly`|PASS D002-15-1|0|
|`pwsh -NoProfile -File 01-SolidWorks/run-shaft.ps1 -PartDirectory 08-Projects/T002-shaft-beta -ValidateOnly`|PASS shaft-beta|0|
|`python -X utf8 -B -m unittest discover -s 01-SolidWorks/part-schema/tests -v`|Ran 14 tests in 5.171s，OK，beta volume 183771.319100 mm³|0|
|`Push-Location 03-Python; try { $env:PYTHONPATH="$pwd/src;$pwd"; python -X utf8 -B -m unittest discover -s tests/unit } finally { Pop-Location }`|Ran 628 tests in 15.640s，OK|0|
|`pwsh -NoProfile -File 01-SolidWorks/run-shaft.ps1 -PartDirectory 08-Projects/T002-shaft-beta`|未实现：当前仅支持 -ValidateOnly|1|

体积绝对偏差 0.000100 mm³。独立会话按 README 运行，未另构造非法面引用。远程 [push](https://github.com/milesy960-commits/Mechanical-Engineering-AI/actions/runs/53097898480) 和 [PR](https://github.com/milesy960-commits/Mechanical-Engineering-AI/actions/runs/53097927886) 均成功。

## 执行端补充反测

在临时目录复制校验器、测试及 beta 参数。每次从原版单独把一处条件置真，按 test_contract.Contract.test_ 加下表后缀运行对应测试。八次均返回 1，输出 FAILED (failures=1)，不是脚本启动异常。未修改仓库中的校验器。

|测试后缀|撤除的条件|
|---|---|
|missing|required 字段存在|
|unknown|拒绝额外字段|
|duplicate|槽与轴段 ID 不重复|
|source|数值路径存在于 sources|
|length|长度大于下限|
|crossing|槽终点在所属段内|
|datum|组合基准逐个存在|
|escape|目标解析后位于零件目录内|
