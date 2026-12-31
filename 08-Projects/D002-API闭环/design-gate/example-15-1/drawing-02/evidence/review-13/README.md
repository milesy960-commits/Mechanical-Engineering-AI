# T-005 返工 · review-13

[复现](reproduce.md) · [检查清单](../../../../../../../01-SolidWorks/GB-DRAWING-CHECKLIST.md) · [参数来源](../../../parameter-sources.md) · [Issue #14](https://github.com/milesy960-commits/Mechanical-Engineering-AI/issues/14) · [草稿 PR #15](https://github.com/milesy960-commits/Mechanical-Engineering-AI/pull/15)

## 图面与原生回读

- 右端 Ra 2 引线由 Φ77 端面外侧进入。原生箭头前一个顶点的 X 坐标比落点大 2.65 mm。F 下端竖线与跳动框分离，跳动框右边缘与站位水平相距 4.256 mm。
- 端面跳动框旋转 90°，引线采用原生垂直折弯。末段在图纸上从 (427.1576, 198.7000) 到 (414.2400, 198.7000) mm。右圆柱度引线位于 x=437.7840 mm，箭头在 y=202.7000 mm。相对 review-12/run-B，两落点和末段方向不变。
- 用户确认两处定位肩端面 Ra 3.2 μm，按设计选择登记。教材 p.397 图15-26 没有给出这两处值。x=82、272 mm 是模型坐标，视图投影后箭头落点为 (130.2400, 205.1500)、(320.2400, 274.2000) mm。两个符号均关联视图草图点，另对照可见轮廓验证。修改模型后需重新核对挂点。
- 通用外侧检查还识别出 E-E、F-F 键槽侧壁引线从材料一侧进入。现改从槽口接近，保持原值和落点。自动检查读实际显示文本框与各折段，包含引线对自身粗糙度文字的检查。

![主视图](main-A.png)

![左肩局部](shoulder-A.png)

## 正式参数连续两轮

|运行|冷启动及退出|原生重开与文件头|图纸|
|---|---|---|---|
|A|[PID 34740](../../review-13/final-A/solidworks-process.log)|[逐项比对](final-A-compare.log) · [重开日志](../../review-13/final-A/run.log)|[全部文件](../../review-13/final-A/)|
|B|[PID 8788](../../review-13/final-B/solidworks-process.log)|[逐项比对](final-B-compare.log) · [重开日志](../../review-13/final-B/run.log)|[全部文件](../../review-13/final-B/)|

两轮重建和重开均零失败。23 个尺寸、7 个公差框、4 个基准与 review-12/run-B 一致。12 个 Ra 符号逐个匹配并通过外侧及关联检查。[整图 PNG、主视图及左肩局部哈希](checksums.txt)分别一致。[16 阶段检查](pipeline.log)与[628 项单测](unit.log)通过。

## 反向检查

6/6 按预期拒绝，均未导出，六张源图 SHA-256 未变。[反测进程已退出](regression-final/solidworks-process.log)。

[review-08-run-A](regression-final/review-08-run-A/result.json) · [review-09-run-A](regression-final/review-09-run-A/result.json) · [review-10-run-A](regression-final/review-10-run-A/result.json) · [review-10-variant](regression-final/review-10-variant/result.json) · [review-11-run-B](regression-final/review-11-run-B/result.json) · [review-12-run-B](regression-final/review-12-run-B/result.json)

[review-12/run-B 拦截日志](regression-final/review-12-run-B/rejected/run.log)和[结果](regression-final/review-12-run-B/result.json)记录五项失败，源图哈希一致，零导出。对象号仅用于定位该图，运行时按对象类型和实际几何判断。

|检查|对象与证据|
|---|---|
|RA_OUTSIDE|主视图 275，Ra 2 末段有向距离 −15.65 mm|
|CUT_CONTACT|F 竖线与 284 跳动框 0.025 A-B，竖线上端 188.15 mm，框底 187.80 mm|
|LEADER_CROSS|286 圆柱度 0.005 与 276 端面跳动 0.015 A-B，交点 (437.784, 198.700) mm|
|RA_OUTSIDE|E-E 277、F-F 279，键槽侧壁分别为 −29、−27 mm|

新检查加入前用旧版导出入口测量剖切显示数据，副本生成过 PDF、DWG。该次测量和开发阶段的参数路径错误、编译错误均不计为反测通过。

## 试跑与已知限制

[试跑记录](trials.log)保留四次未计入正式验收的运行。trial1 因尺寸线、基准和引线干涉被拦，trial2 因轴肩圆角干涉被拦。run-A 自动检查通过后，人工放大 PDF 发现左肩引线穿过本身文字。增加 FINISH_SELF_TEXT 后 run-B 拦截了这个问题。调整引线斜率后才开始最终两次运行。

第 6 项原生局部剖仍是圆形边界，波浪线属已知限制，本轮未处理。GetPolylines7 历史超时留作后续排查。DWG 只核验导出和文件头，AutoCAD 及 CAXA 重开打印另属 T-006。未放行制造。
