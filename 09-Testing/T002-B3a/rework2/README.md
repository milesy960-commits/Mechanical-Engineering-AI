# T-002 B3a 第二次返工 · #26 / PR #27

运行提交 ed1b3b5，比较基准 c266756。SolidWorks 2023 SP5，图面为中间稿，不用于制造。

## 布局与范围

- 两轴的槽侧面都按断面几何解析。箭头落在上侧内壁，从槽内接近，Ra3.2 文字在中心线上方。参考 review-14 的上、下分置关系，未复制其图纸坐标。符号高约 10 mm，上沿在键宽上侧界线下方留 0.5 mm。
- 槽底箭头保持在中心线上方 20% 槽宽处。Ra6.3 向下引出，恢复原生弯折及水平基准线，符号顶边低于下侧界线约 1 mm。未改模型、尺寸、公差、字高、宽度系数和 part.json。
- GB/T 4457.2-2003 的指引线要求按本轮验收指令执行。单位与间隙沿用仓库检测约定。图面内所有粗糙度、形位框引线和基准连接线按原生折点拆成闭线段，包含水平基准线。跨对象检测相交、相切、端点接触、共线重合，按 0.001 mm 数值精度判定。相同标注内的转折连接不属于跨对象冲突。另将每条线与其他文字、符号、基准三角形和按原生方向旋转的箭头外廓检测，安全带 0.2 mm。
- 继续检查端点距离、外侧接近、中心线交点、穿过尺寸线、与尺寸界线近似平行且贴近等条件，参见[首轮阈值](../rework/README.md)。重开后逐行对比原生回读，除两类槽面粗糙度外，其他记录须与 c266756 完全一致。对槽面另核对数值、视图、关联数量、落点、基准线及方向。

## 复核

[主轴整图](../../../08-Projects/D002-API闭环/design-gate/example-15-1/runs/b2r-b/annotations/annotations.png) · [验证轴整图](../../../08-Projects/T002-shaft-beta/runs/b2r-b/annotations/annotations.png) · [D002 E-E](primary-E.png) · [D002 F-F](primary-F.png) · [shaft-beta E-E](beta-E.png)

[原生旧回读](c266756/)保留 c266756 两轴 b2r-b 的 plan.json、saved.json、reopened.json、gate.json。新版检查器在隔离目录中逐槽验证具体交叉对象及缺失基准线，要求退出码 1、零导出。主视图另用修改过的原生回读副本让公差框引线穿过其他基准线、符号，确认全图检查不依赖键槽编号或 Ra 数值。原生 CAD 冷启动步骤见[上级说明](../README.md)。

```powershell
python -B -X utf8 09-Testing/T002-B3a/rework/cases.py --negative-only
python -B -X utf8 09-Testing/T002-B3a/replay.py
python -B -X utf8 09-Testing/T002-B3a/rework2/details.py
```

[反例](negative.log) · [全量重放](replay.log) · [整图哈希](hashes.log) · [32 项契约](contract.log) · [15 项撤除](mutations.log) · [628 项单测](unit.log)
