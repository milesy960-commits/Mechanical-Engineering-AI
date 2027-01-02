# #26 槽底引线返工

对照提交 afd9442，运行提交 1bd507f。使用原分支 t002-annotate-only，SolidWorks 2023 SP5。中间稿，不用于制造。

## 判定与取值

以下为本项目排版验收阈值，未作为 GB 强制条文引用。计算使用图纸米制坐标、1:1 视图和原有 3.5 mm 字高。

- **端点**。槽底有效直线的两端为槽侧交角。各留槽宽的 25%，让落点位于中间一半。取中心线上方 20% 槽宽，最近端距为 30%，与 review-14 两处约 18% 的中心偏移方向一致。中心线仍单独拦截。按槽宽 16、20、12 mm，三处最近端距分别为 4.8、6.0、3.6 mm，原来均为 1 mm。
- **尺寸线**。在当前轴类正交视图中，直径、键宽的测量方向为纵向，其余轴向和 d−t 为横向。逐段读取原生尺寸线和界线，按与测量方向平行或垂直分类。对引线线段和尺寸线做参数裁剪，沿用原文字避让 0.2 mm 安全带。对称度箭头从下方接到自身键宽尺寸端点的合法关联单独识别。
- **近似平行且贴近**。将引线各段投影到有限长的尺寸界线上。夹角不大于 8°、垂距不大于 0.7 mm 且连续重叠至少 3.5 mm 时拒绝。以一个字高为观察长度，8° 对应横移约 0.49 mm，小于 0.2 倍字高的贴近带，可区分长期贴线和普通斜穿界线。
- **方向及留空**。引线朝槽下方。以键宽尺寸线为横向边界，给 GB 符号留出约 19 mm 的宽度，符号顶边距下侧界线约 1 mm。其余标注未移动。与 review-14 的差别是原图侧面符号落在上侧，本次按要求保留原有的下侧 Ra3.2，槽底引线与它的引线斜交。引线相交与穿过尺寸线分开判断。槽底使用直引线，并按原生箭头方向、长度和宽度检查其他粗糙度箭头净距，防止交点落入箭头。另留存 [03b1643 的箭头碰线反例](arrow/gate.json)。

## 复核

[两轴原始反例](afd9442/)保留 afd9442 的第二轮 plan.json、saved.json、reopened.json 和 gate.json。cases.py 对每个槽、每种错误分别启动真实校验器，检查对应对象和原因、退出码 1、没有 SLDDRW/PDF/PNG。原生回读未修改。另将两轮新旧标注逐行比较，仅放开槽底的引线几何和符号位置，保留原关联、Ra 数值和槽底所在平面。原回读中的尺寸线、其他引线及文字位置参与比较。

```powershell
python -B -X utf8 09-Testing/T002-B3a/rework/cases.py --negative-only
python -B -X utf8 09-Testing/T002-B3a/replay.py
python -B -X utf8 09-Testing/T002-B3a/rework/details.py
```

[反例日志](negative.log) · [重开对照](replay.log) · [契约](contract.log) · [单测](unit.log) · [撤除](mutations.log)

[整图 D002](../../../08-Projects/D002-API闭环/design-gate/example-15-1/runs/b2r-b/annotations/annotations.png) · [整图 shaft-beta](../../../08-Projects/T002-shaft-beta/runs/b2r-b/annotations/annotations.png)

[主轴 E-E](primary-E.png) · [主轴 F-F](primary-F.png) · [验证轴 E-E](beta-E.png)
