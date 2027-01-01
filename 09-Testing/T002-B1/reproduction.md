# #22 README 独立复现记录

**结论：全部通过，B1 真机冷启动 4/4 成功。**

- Git 基线：`829b106`，分支 `t002-model-only`
- 环境：PowerShell 7.7.0、Python 3.12.10、SolidWorks 2023 SP5.0（31.5.0）
- 复现依据：`01-SolidWorks/part-schema/README.md`

## 1. 命令与退出码

| 命令 | 实测结果 | 退出码 |
|---|---|---:|
| `run-shaft.ps1 -PartDirectory <D002> -ValidateOnly` | PASS D002-15-1 | 0 |
| `run-shaft.ps1 -PartDirectory <beta> -ValidateOnly` | PASS shaft-beta | 0 |
| `python -X utf8 -B -m unittest discover -s 01-SolidWorks/part-schema/tests -v` | 30/30 | 0 |
| `python -X utf8 -B 01-SolidWorks/part-schema/tests/check_mutations.py` | 14/14 检出 | 0 |
| `python -X utf8 -B -m unittest discover -s tests/unit`（03-Python） | 628/628 | 0 |
| `run-shaft.ps1 -PartDirectory <beta>` | 正确拒绝，含“未实现” | 1 |
| `python -X utf8 -B 09-Testing/T002-B1/negative.py` | 4/4 拒绝，目录不变，子进程均为 1 | 0 |
| `python -X utf8 -B 09-Testing/T002-B1/compare.py @ids` | 两轮对照通过 | 0 |

中断前已有通过证据的两项校验和 30 项契约测试未重复。变异测试与原单测因中断后无法恢复退出码，重新执行。

## 2. B1 真机运行

实际建模命令按 README 串行执行。

```powershell
powershell -NoProfile -STA -ExecutionPolicy Bypass -File 01-SolidWorks/run-shaft.ps1 -PartDirectory $folder -ModelOnly -RunId $id
```

| 轮次 | GUID | D002 PID | beta PID | 退出码 |
|---|---|---:|---:|---|
| A | `9c5cf6d4e1c14a068e97739e29743edf` | 34108 | 44592 | 0、0 |
| B | `dd803e7c086242ff8b9de97f0797a861` | 34852 | 28952 | 0、0 |

四次均从零进程启动，独立实例正常退出，最终 `SLDWORKS=0`。

## 3. 保存重开回读

两轮结果一致，体积单位为 mm³。

| 检查项 | D002-15-1 | shaft-beta |
|---|---:|---:|
| 实体数 | 1 | 1 |
| 总长 / 最大直径 mm | 402 / 82 | 180 / 44 |
| 特征检查数 | 53 | 34 |
| 键槽 / 孔 | 2 / 2 | 1 / 0 |
| 独立积分体积 | 1398350.365499 | 183771.319101 |
| 实测体积 | 1398350.499216 | 183771.345245 |
| 绝对偏差 | 0.133717 | 0.026143 |
| 2 ppm 容差 | 2.796701 | 0.367543 |
| 判定 | PASS | PASS |

- 四次重建全部通过，保存、重开错误及警告均为 0，特征错误为 0。
- `GetMassProperties2 accuracy=2 status=0`。
- D002 历史九字段全部匹配，原始体积差 `-4.656612873077393e-10`。
- beta 手工基线 `183771.319`，独立积分差 `0.000101`，真机回读差 `0.026245`。

## 4. 失败与工作区

无非预期测试失败，无真机重试，无残留实例。仅生成 README 指定的 GUID 运行目录，未修改代码、提交 Git 或操作 GitHub。
