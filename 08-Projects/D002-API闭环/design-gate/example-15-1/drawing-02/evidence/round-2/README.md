# T-001 第二轮返工记录

分支 `drawing-02` 从远程 `77e5c7d` 开始。原件提交 `3b5b7d0`。本轮状态 **PARTIAL — ENTRYPOINT PARITY PENDING**。工程图仅作流程验证。

## 原件与偏移定位

[one_click_demo](../one_click_demo/) 中的 SLDDRW、PDF、DWG 和 run.log 均来自同名原始目录。复制前后逐个核对 SHA-256，原生图为 `8C097A7A66B8E5551855F91B1F6DEFD37EDD32BD26AEBD7C9A82E15B1E192A69`。本机同目录的 15 张阶段图由 SolidWorks 2023 按只读方式逐一打开，全部打开错误和警告均为 0。见 [逐张回读日志](original-views.log) 和 [相邻阶段差值表](original-views.tsv)。

下列为图纸左下角坐标系，单位 mm。

| 阶段 | 主视图 X | 主视图 Y | 端视图 X | 端视图 Y |
|---|---:|---:|---:|---:|
| 01-main-revision | 273.240 | 235.200 | 尚未创建 | 尚未创建 |
| 01-LeftViewProbe | 249.240 | 235.200 | 510.640 | 235.200 |
| 07-GdtProbe | 249.240 | 235.200 | 510.640 | 235.200 |
| 08-FinishProbe | 779.526737 | 80.233812 | 510.640 | 80.233812 |
| 13-ExportFinalProbe | 779.526737 | 80.233812 | 510.640 | 80.233812 |

第 01 阶段为端视图留位，显式左移主视图 24 mm。首次异常发生在第 08 阶段，主视图移动 (+530.286737, −154.966188) mm，端视图同向下移。原记录没有每次插入符号前后的坐标，段内触发调用及根因未知。第 08 阶段新增临时位置锁，恢复原锁状态后在保存前、后比对坐标。第 10、12 阶段的布置按所属视图外框计算。第 10 阶段用符号类型、Ra 值和左右顺序定位，避免依赖重建后会变的编号。各阶段的 run.log 记录 `VIEW BEFORE`、`VIEW AFTER` 和实际发生的 `VIEW MOVED`。

## 导出前检查

本轮真机范围为 GB A2 横图、单页、594 × 420 mm。按该模板内框 [25, 10, 584, 410] 和标题栏 [404, 10, 584, 66] 检查。视图取 GetOutline，标注汇总显示线段、引线、箭头、三角、文字框等，Note 另取 GetExtent。弧按整圆包络保守处理。模板自身的 94 个图框和标题栏对象按 OwnerType 排除，图纸上的自由文字照常检查。无法取得外框则阻断。其他格式和自定义标题栏未验证。

[原件反向测试](negative-02/run.log) 在 SLDDRW 逐字节副本上调用与正式导出相同的 ExportFinalProbe。5 个视图、23 个尺寸、7 个公差框、4 个基准、10 个粗糙度和 8 个文字对象，共 57 项。仅越界 27 项、仅侵入标题栏 3 项、两者都有 7 项。共 37 项失败，导出进程退出 1，未写出 PDF 或 DWG。见 [结果](negative-02/result.txt) 和 [全部名称与坐标](negative-boxes.tsv)。

```text
LAYOUT OUTSIDE_FRAME+TITLE_BLOCK VIEW 工程图视图1 box_mm=570.1267,30.8338,988.9267,129.6338
LAYOUT TITLE_BLOCK VIEW 工程图视图2 box_mm=461.2400,30.8338,560.0400,129.6338
LAYOUT views=5 annotations=52 format_entities=94 failures=37
```

## 测试和进程记录

- [默认策略流水线测试](pipeline-test.log) 已去掉测试子进程的执行策略参数。单基准轴向跳动仍须被实际验证器拒绝，且输出须匹配 `Axial runout`。Windows PowerShell 5.1 测试成功，14 个共享阶段源文件与项目副本一致。
- [编译与语法](syntax.log)、[边界测试](box-test.log)、[守护脚本测试](watchdog-test.log)、[Python 完整单测](python-tests.log)。边界 11 项，Python 628 项。
- 最初检查发现已有 PID 20120（本机 2026-12-30 01:16:16 启动），未接管或结束。复查无实例后执行。诊断 PID 10924 在 30 秒观察期结束时仍在运行，后续确认退出。另一次[实测启动拦截](reject-existing.log)在 PID 10924 存在时拒绝启动。
- [初次原件反测](negative-01/solidworks-attach.log) PID 6268 已退出。首次全流程尝试的子进程未能通过 ROT 取得 PID 23980，见 [连接错误](attempt-01-rot/stages/01-LeftViewProbe/run.log) 和 [退出记录](attempt-01-rot/solidworks-process.log)。确认本轮身份、无可见窗口、已关闭本轮文档后向其空白隐藏主窗口请求正常关闭，已退出。
- [注册试验](negative-launch-error.log) 返回参数错误，PID 31512、17912 均已退出。改用 Windows COM 接口封送，保留各独立 PowerShell 子进程，按 PID 和启动时间核对。PID 24076 再次用原件反测后已退出。见 [反测进程日志](negative-process.log)。

## 基准挂接原报错

上轮 `8bedbc4` 预选直径尺寸注解后，插入 A 未获得关联实体。[原始日志](previous-07-GdtProbe.log) 如下。

```text
Annotation moved=True, attachments=0, dangling=False
System.InvalidOperationException: Datum is not attached: A
```

`77e5c7d` 改选该尺寸所关联的模型边或轮廓边，在轮廓边设置中点选择坐标，保留了基准位置偏移量。挂接数与基准三角是否对齐分开核对。本轮 GdtProbe 只接入进程与视图日志，未修改挂接或布局。

## review-07 连续运行与整图复核

两次均由 Windows PowerShell 5.1 独立运行 watchdog 和 generate-engineering-drawing，保留 13 次独立子脚本调用。使用原件 00-base 的同一零件副本（SHA-256 `0EA58AD33B94E0FF7C9A91F638F3B13BEAB357CAB4A129FBB2C49A324589FC0C`）、项目 shaft.json、model-02-input.json、drawing-parameters.json、axial-dimensions.json 及 GB A2 模板。两轮均为 1:1、第一角，SolidWorks 2023 SP5.0（31.5.0）。DWG 沿用原生导出设置，未做配置或转换。PNG 用 pdftoppm 从各自 PDF 整页渲染，220 dpi。

| 运行 | 进程日志 | 原生图重开与导出日志 | 全图 | 结果 |
|---|---|---|---|---|
| A | [12536](../../review-07/run-A/solidworks-process.log) | [run.log](../../review-07/run-A/run.log) | [PNG](../../review-07/run-A/D002-15-1.png) | 运行前 0，15 阶段，57 项图框检查全部通过，已退出 |
| B | [20548](../../review-07/run-B/solidworks-process.log) | [run.log](../../review-07/run-B/run.log) | [PNG](../../review-07/run-B/D002-15-1.png) | 运行前 0，15 阶段，57 项图框检查全部通过，已退出 |

[文件大小和 SHA-256](files.tsv) · [视图前后坐标](views.tsv) · [PNG 像素实测](datum-png.tsv)。两轮各 34 份日志。第 08 阶段的保存前、后分别比对一次。两轮只有布置端视图时主视图左移 24 mm。第 08 阶段日志节选如下。

```text
VIEW BEFORE 工程图视图1 xy_mm=249.2400,235.2000 outline_mm=39.8400,185.8000,458.6400,284.6000
VIEW AFTER 工程图视图1 xy_mm=249.2400,235.2000 outline_mm=39.8400,185.8000,458.6400,284.6000
```

两张 PNG 的 SHA-256 一致，每张整图 5145 × 3638 像素，横向约 8.66 像素/mm。以参数文件建立基准和尺寸对应关系，用回读坐标定位小范围，在 PNG 上量取三角黑色横截面中心和直径竖线的像素列差。像素列从左向右递增，1 像素约 0.12 mm。

| 基准 | 直径尺寸 | 向右偏移约 mm | 结论 |
|---|---|---:|---|
| A | D3，Ø65 | 16 | 未对齐 |
| B | D7，Ø65 | 30 | 未对齐 |
| C | D1，Ø55 | 16 | 未对齐 |
| D | D4，Ø70 | 30 | 未对齐 |

图内仍有标注相交，含左侧粗糙度引线穿过 C 基准框、右端 0.015 公差框与轴段轮廓相交。图框门禁只判图框和标题栏，不能证明图内无遮挡。引线检查器未完成，不作验收依据。未做工程放行。

共享实现见 `01-SolidWorks/` 与项目 `scripts/`。Codex 实机结果如上。ChatGPT Work 独立复现、其他 SolidWorks 版本和 DWG 在外部 CAD 重开未验证。代码提交 `a7e3804` 的 push 工作流为 0 次，未触发 Python 路径过滤条件，CI 未验证。
