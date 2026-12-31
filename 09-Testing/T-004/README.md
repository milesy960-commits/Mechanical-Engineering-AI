# T-004　同一份 DWG 在 AutoCAD 与 CAXA 中的表现

2026-12-31 · [Issue #12](https://github.com/milesy960-commits/Mechanical-Engineering-AI/issues/12) · `t004-dwg` · 基线 `fc3778cd544e506c4ea135b74e1f068388e6065c` · **摸底待验收**

**两款软件均能打开副本，保留 23 个线性尺寸对象，并打印单页 A2 1∶1。暂不建议直接交付这份 DWG。** 尺寸和公差数值与重开记录一致，但纸面已有偏差压线、圆柱度框被穿过、标题栏串格和粗细线失真。CAXA 缺字库且退出异常，尚未验证可无人值守打印。本次未改 SolidWorks 出图代码、导出配置、原始图纸或全局字体。

| 来源 | 全页 PDF | 整页 PNG | 矢量取样 | 对象证据 |
|---|---|---|---|---|
| SolidWorks 基线 | [review-11/run-B 原图](../../08-Projects/D002-API闭环/design-gate/example-15-1/drawing-02/review-11/run-B/D002-15-1.pdf) | [基线](solidworks/A2.png) | [记录](solidworks/print.json) | [SLDDRW 重开日志](../../08-Projects/D002-API闭环/design-gate/example-15-1/drawing-02/review-11/run-B/run.log) |
| AutoCAD | [A2](autocad/A2.pdf) | [整图](autocad/A2.png) | [记录](autocad/print.json) | [控制台](autocad/console.log) · [DXF](autocad/model.dxf) |
| CAXA | [A2](caxa/A2.pdf) | [整图](caxa/A2.png) | [记录](caxa/print.json) | [界面转录](caxa/native.json) · [另存 DXF](caxa/input.dxf) |

[复现方法与命令](../../02-CAD-CAXA/dwg-audit/README.md) · [版本与 SHA-256](environment.txt) · [两款 CAD 的对象、线型和字体清单](inventory.json) · [全部同位置局部图](details.md)

## 三处容易误读的局部

下表每行取相同的纸面位置，原始 PDF 直接渲染，未重排图元。原图两个圆柱度框均与邻线分开。打印后两处框向右伸长，左侧的 5 被竖线穿过，右侧的 5 与斜线相交或紧贴。两份 CAD 打印件上 D1 的偏差末位也碰到轮廓。

| 检查点 | SolidWorks | AutoCAD | CAXA |
|---|---|---|---|
| D1 上下偏差与 k6 | ![原图 D1](solidworks/D1.png) | ![AutoCAD D1](autocad/D1.png) | ![CAXA D1](caxa/D1.png) |
| 左圆柱度 | ![原图左框](solidworks/cylinder1.png) | ![AutoCAD 左框](autocad/cylinder1.png) | ![CAXA 左框](caxa/cylinder1.png) |
| 第一段跳动 | ![原图跳动](solidworks/runout.png) | ![AutoCAD 跳动](autocad/runout.png) | ![CAXA 跳动](caxa/runout.png) |

## 打开、读数和打印能力

使用 [D002-15-1.dwg](../../08-Projects/D002-API闭环/design-gate/example-15-1/drawing-02/review-11/run-B/D002-15-1.dwg) 的两个独立工作副本，文件头 AC1015，85,594 字节。正式测试结束后，两份副本与归档原件的 SHA-256 均为 `9d55bc5361f3e4b0ef8f980a69a3749081d4a42fb1c67b1b2f48522290bccd85`。对照使用同批次 [SLDDRW](../../08-Projects/D002-API闭环/design-gate/example-15-1/drawing-02/review-11/run-B/D002-15-1.SLDDRW) 的既有重开记录，未重跑 SolidWorks。

| 项目 | AutoCAD 2023 简中 R24.2.53.0.0 | CAXA CAD 电子图板 2023 机械版 x64 23.0.0.15581 |
|---|---|---|
| 自动打开 | Core Console T.53.0.0 用 `/i` 打开成功。未用桌面 GUI | 命令行传副本路径成功。出现[缺少 txt.shx 的提示](caxa.log)，经授权选“全部取消”使用默认字体，未改全局设置。未见其他打开错误 |
| 报错与提示 | 未见打开报错或缺字提示。txt.shx、bigfont.shx、gdt.shx 均找到。提示 3 个受监视系统变量偏离首选值，名称和原因未知，未重置 | `GetActiveObject("CaxaDraft.Document")` 返回 `0x800401E3`，打开时及打印后均未取得文档。未验证其他接口及本机 CRX SDK |
| 读取实体 | AutoLISP 直接遍历 385 个模型空间对象，句柄、类型、图层与 DXFOUT 逐项一致。尺寸值通过 DXF 解析 | 全选后读取特性窗口并人工转录。程序直接读取原生实体未验证。逐值来自打印之后另存的 AutoCAD 2018 DXF |
| 打印 | [SCR](autocad/audit.scr) 执行 -PLOT，DWG To PDF.pc3，A2 无边距，1=1，启用线宽、不使用样式表、不保存页面设置 | 授权界面 Ctrl+P，Microsoft Print to PDF，黑白、极限图形、A2 横向居中、偏移 0、1∶1。脚本/API 打印未验证 |
| 退出 | [PID 16416，退出码 0](autocad/status.json) | 退出任务窗口时 [PID 24968 发生异常](caxa/exit-events.log)。打印和另存已完成，异常原因未知 |

[试跑摘要和关键日志](attempts.txt)记录了 AutoCAD 五次控制台调用。前三次分别涉及纸名、查询纸名、样式表应答，均未产出 PDF。第四次产出 PDF，退出时误选不放弃修改，试跑副本从 AC1015 写回成 AC1021，该次结果弃用。第五次从归档原件重新复制，退出时放弃修改，正式取证成功。原件未被写回。

CAXA 仅启动一个主实例，2026-12-31 03:16:12（UTC+9）退出时报 Windows 事件 1000，ntdll.dll，`0xc0000374`，随后事件 1001 为 APPCRASH。日志中的 `0x6188` 对应 PID 24968。[进程复核](processes.log)显示两个正式主进程已消失，CAXA 子进程 11660 仍被枚举，HasExited=True，线程和句柄均为 0。未强杀该记录，也未关闭其他 CAD 进程。

## 原生对象与另存后的差别

仅计模型空间顶层对象，不展开嵌套图块。AutoCAD 以控制台为准，CAXA 以打印前的特性窗口为准。CAXA 的原生统计没有 API 导出或原始界面截图，证据为[逐项转录](caxa/native.json)。两列 DXF 在不同阶段产生，不可替代原生对象统计。

| 类型 | AutoCAD 打开及 DXFOUT | CAXA 打开 | CAXA 另存 DXF |
|---|---:|---:|---:|
| DIMENSION 线性尺寸 | 23 | 23 | 23 |
| TOLERANCE 形位公差 | 4 | 4 | 0 |
| INSERT 块引用 | 21 | 21 | 41 |
| LEADER 引出说明 | 16 | 16 | 0 |
| MTEXT 文本 | 89 | 89 | 89 |
| LINE 直线 | 165 | 165 | 165 |
| ARC 圆弧 | 20 | 20 | 20 |
| SPLINE 样条 | 11 | 11 | 11 |
| CIRCLE 圆 | 10 | 10 | 10 |
| POINT 点 | 17 | 17 | 17 |
| LWPOLYLINE 多段线 | 1 | 1 | 1 |
| HATCH 剖面线或填充 | 3 | 3 | 8 |
| SOLID 填充 | 5 | 5 | 0 |
| **合计** | **385** | **385** | **385** |

CAXA 的 23 个线性尺寸共有属性为 10 层，线型和线宽 ByLayer，尺寸线和界线线宽 ByBlock，字高 3.500、比例 1.000、文字样式 SLDTEXTSTYLE3。两份诊断 DXF 中的 DIMENSION 低四位类型码均为 0。未进行拉伸、改值或保存后关联性试验。

### 与 SLDDRW 逐项核对

- [23 项尺寸表](dimensions.tsv)含每项位置、两份 DXF 句柄、测量值、偏差和显示格式。按文字位置唯一匹配，23/23 一致。Ø55 k6（+0.021/+0.002），两处 Ø65 m6（+0.030/+0.011），Ø70 n6（+0.039/+0.020），16 N9（0/−0.043），20 N9（0/−0.052），49、62.5（均 0/−0.2）。其余 15 项未见单独偏差，包括参考尺寸 (50)。没有将未注公差自动展开为上下偏差。
- [7 项公差框表](frames.tsv)按插入点对应框边中点。轴肩跳动 0.015、两处径向跳动 0.025 均为 (A-B)，三者在两份 DXF 中均为 SW_GTOL 块。左右圆柱度各 0.005，对称度 0.012 C、0.015 D。数值和基准 7/7 一致。后四项在 AutoCAD 为 TOLERANCE，CAXA 另存后为匿名块。跳动图符以 PDF 目视核对，块内文字不能证明原生公差语义。
- [18 项其他标注表](annotations.tsv)包括 10 个 Ra、4 个基准、M8 与底孔、Φ4 H7（+0.012/0）深 10、E 放大比例和 R1.6。18/18 文字一致。H7 是孔注释块内文字，未列为第 24 个尺寸对象。

## 纸面量测与图层

下表单位均为 mm。按同一组[纸面坐标](regions.json)检查两条尺寸线及两条轮廓直线。两份打印件均为单页横向，无整页栅格化。长度误差均在本次复核限内，线宽差异明显。

| PDF | 纸幅 | A7 名义 402 | D1 名义 55 | D1、D4 外轮廓线宽 | A7、D1 尺寸线宽 | 粗细比 |
|---|---|---:|---:|---:|---:|---:|
| SolidWorks | 594.0002 × 419.9996 | 401.99025 | 54.99806 | 0.49989 | 0.25012 | 2.00 |
| AutoCAD | 594.0778 × 420.1583 | 401.99732 | 54.99100 | 0.25400 | 0.25400 | 1.00 |
| CAXA | 593.9790 × 419.9890 | 401.99731 | 54.99103 | 0.21167 | 0.16933 | 1.25 |

两份 DXF 的顶层对象只占 4 层。10 层 172 个、0 层 120 个、5 层 90 个、SLD-0 层 3 个。轮廓实线层虽设置 0.50，细线层、中心线层、虚线层、双点划线层虽设置 0.25，但这些命名层上没有顶层对象。AutoCAD 四个在用层为默认线宽，控制台读得 LWDEFAULT=25。CAXA 图层窗口显示细线，另存 DXF 四层为 0.18。0 层有 60 条实线显式 0.25，不能仅按层名判定实打印线宽。

两份文件都有 5 条 CENTERX2、4 条 HIDDEN，显式 0.18，全局线型比例 1。CENTERX2 的长划、间隔、短划、间隔分别为 12.70、2.54、2.54、2.54，HIDDEN 为 1.27、0.635。实打印时两款软件中心线划段的间距和起始位置不同。`inventory.json` 的 layers 列表依次为对象数、线型、线宽，lines 列表依次为层、线型、线宽、条数。原始线宽码以 0.01 mm 为单位，−1 表示随层，−3 表示默认值。

SolidWorks PDF 含 HYSWLongFangSong 和 ArialUnicodeMS。AutoCAD 的 SLDTEXTSTYLE0、1、2、6 用 TXT 和 bigfont，尺寸样式 SLDTEXTSTYLE3 用 TXT。PDF 还列出 SimSun 和 MS-PGothic，技术要求中可见粗细混排。CAXA 另存 DXF 中 SLDTEXTSTYLE0 至 7 均记录为宋体，PDF 无字体资源，不能仅凭 PDF 判定每个字形的来源。

## 问题清单与下一轮验收

以下为建议排查位置，尚未试改。优先核对 SolidWorks 导出映射，必须在 CAD 端处理的项目在单独副本验证。避让须移动、外置或引出，不缩字高或宽度系数。

| 问题和软件 | 建议处理位置 | 验收方法 |
|---|---|---|
| CAXA 缺 txt.shx，回退后字形改变。AutoCAD 中文粗细混排 | SolidWorks 导出字体映射优先，CAD 端核查合法可用字库 | 在两款软件的干净环境重新打开，无缺字提示，核对 Φ、±、中文、括号和字体记录 |
| 两款 D1 偏差压轮廓，D4、16 N9、20 N9 贴字，AutoCAD 更明显 | SolidWorks 导出尺寸文字映射，仍冲突时在 CAD 端移动标注 | 按 D1、D3、D4、D7、A-A、B-B 的局部逐一核验，偏差和配合之间留白，保留 23 个对象。两份现图的 49、62.5 负号可辨 |
| 两款左右圆柱度框伸入邻线，AutoCAD 三处跳动框数字碰分隔线且 (A-B) 越框，CAXA 靠近分隔线 | SolidWorks 核查公差框和符号映射，CAD 后处理框位及间距 | 重开核对 7 项文字与基准，查看框内外相交，保留 C、D 对称度框当前可读性 |
| AutoCAD 的 (50) 括号叠在数字上，H7 注释引线碰“深”。CAXA 的 (50) 两括号可见但贴尺寸线 | SolidWorks 核对字体与文字锚点，余项在 CAD 端外置 | 放大 A8 和 H7，能分别读出两个括号和上、下偏差，引线不穿字 |
| 两款的 Ra1.6、Ra3.2、Ra6.3 与符号斜边相碰，AutoCAD 的 Ra2 也有相交 | SolidWorks 核查粗糙度符号导出，CAD 端调整文字位置 | 对 10 个粗糙度块逐个核查，数字、小数点和符号边界分离 |
| 两款标题栏“更改文件号”“标准化”“主管设计”越格，页次 1 叠印，左侧登记栏贴线，CAXA 技术要求行距过紧 | SolidWorks 核查字体与对齐导出，CAD 后处理分离的字段锚点和行距 | 对照原 PDF，每个字段落在本格，“共 1 张 第 1 张”可逐字辨读，技术要求 7 条不串行 |
| 两款粗细线层次丢失或减弱，中心线划段不同 | SolidWorks 优先核查实际对象的图层、显式线宽及线型比例，CAD 端复核打印机线宽和线型 | 重复表中四条线的纸面取样，对照 0.50/0.25 和约 2∶1 基线，复核点划、虚线及横纵比例 |
| 两款的三个跳动框为块。CAXA 另存后 4 个 TOLERANCE 和 16 个 LEADER 不再以原类型存在 | SolidWorks 检查跳动输出类型，CAXA 端单独检查另存转换 | 分开统计打开时及再次保存重开后的对象，另用副本做编辑与关联验证 |
| CAXA 未取得 COM 文档，正常退出操作触发异常 | CAD 端查接口、插件和退出日志，根因未知 | 分别复测仅打开、打印、另存后退出，检查对应 PID、事件和返回码，再独立验证 API 读数及打印 |

[独立环境复算](replay.log)与归档中的 4 个表格和清单文件、84 个渲染及量测文件逐字节一致。

[核对脚本测试 5/5](compare-tests.log) · [项目单测 628/628](unit.log)。本次变更不匹配[现有 CI 路径过滤](../../.github/workflows/python-tests.yml)。本轮不作制造放行，也未将实机摸底计作 DWG 导出配置验收。
