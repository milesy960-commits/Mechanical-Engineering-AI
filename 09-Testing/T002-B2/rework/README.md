# #24 返工 · 中间稿，不用于制造

出图执行提交 bd875630f361e3fbdefc5238c0f6e68f8a32fbf9，保持 t002-views-only、草稿 PR #25。原版 45b2001 对照保留。只改基本图面，不加配合、公差或粗糙度。

|零件|第一轮整图|第二轮整图|断面标题下缘距断面 mm|
|---|---|---|---|
|D002|[PNG](../../../08-Projects/D002-API闭环/design-gate/example-15-1/runs/b2r-a/views/views.png)|[PNG](../../../08-Projects/D002-API闭环/design-gate/example-15-1/runs/b2r-b/views/views.png)|E-E 6.84、F-F 6.52|
|shaft-beta|[PNG](../../../08-Projects/T002-shaft-beta/runs/b2r-a/views/views.png)|[PNG](../../../08-Projects/T002-shaft-beta/runs/b2r-b/views/views.png)|E-E 6.67|

每个整图目录的正式文件为 views.SLDDRW、views.pdf、views.png。配套零件在同一运行号的 native/ 下。按 [入口 README](../../../01-SolidWorks/part-schema/README.md) 复现，另取两个新运行号。[启动顺序](cold.log) 保留试跑。第一轮沿用 046854b 已验证的两份模型，第二轮重新建模。以 bd87563 的四次 -ViewsOnly 为正式记录。早期试跑发现端视图自动中心标记延长线覆盖点画间隙，db55629 成功拦截，最终改用文档设置并重开回读。

## 检查方法

- 标题栏按 GB A2 栏格核对原生 INote 文字和 GetExtent 外框，与本件 title、id、material 一致。shaft-beta 材料栏实测文字宽约 40.06 mm，栏宽 50 mm，未改字高。主视和左端视均为消隐模式 2。
- 端视和断面中心线按视图草图的水平和竖直长画、短点及空隙检查，额外检查自动中心标记延长线。工作图持久化后重取原生断面标题，核对文字下缘、横向位置、视图包络和尺寸线。只改尾零显示，保留系统尺寸值，62.50 显示为 62.5。
- [第一轮](b2r-a.log) 和 [第二轮](b2r-b.log) 按原有映射比对 22 和 12 项。用 `python -X utf8 -B 09-Testing/T002-B2/compare.py b2r-a b2r-b` 复核。未更改建模内核或 review-14 完整流水线。
- [契约测试](contract.log) 和 [计算单测](unit.log) 分别 32、628 项。

## 原图反测与撤除验证

在仓库根目录、SolidWorks 无实例时，用 Windows PowerShell 依次运行以下命令。请使用独立工作区以保留原始日志。

```powershell
powershell -NoProfile -STA -ExecutionPolicy Bypass -File 09-Testing/T002-B2/rework/negative.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File 09-Testing/T002-B2/rework/mutations.ps1
```

[反测](negative.log) 先核对两张 b2-b 原图的 Git 对象和 45b2001 一致，再只读打开调用正式导出前的同一 Gate。要求同时出现 TITLE、AXIS、LABEL、HLR，源图 SHA-256 及输出文件清单和修改时间不变。[D002](D002-15-1.log) · [shaft-beta](shaft-beta.log)。[撤除试验](mutations.log) 用两次真实回读的 CHECK 记录重新编译判定函数，分别移除一项条件。每次必须恰少对应的拒绝项。该步复用测量数据，无需再启动 CAD。
