# #28 · B3b 返工 1/2

通过条件为四件六次从建模起运行，尺寸和标注内容保持，两个主样件各两次回读与整图一致，原图反例拒绝，契约、单测及远程 CI 通过，无 SolidWorks 残留。返工上限两轮，达到上限仍未通过就停下重定方案。当前等待本轮验收，第三轴另行提供。

|对象|整图|局部剖|
|---|---|---|
|D002|[PNG](../../../08-Projects/D002-API闭环/design-gate/example-15-1/runs/r1a/final/annotations.png)|[放大](example-15-1-H1.png)|
|shaft-beta|[PNG](../../../08-Projects/T002-shaft-beta/runs/r1a/final/annotations.png)|无孔|
|左端单孔|[PNG](../left/runs/r1a/final/annotations.png)|[放大](left-H1.png)|
|右端单孔|[PNG](../right/runs/r1a/final/annotations.png)|[放大](right-H1.png)|

## 从仓库根目录复现

PowerShell 5.1、SolidWorks 2023 SP5、Python 3.12 和 pdftoppm。四份零件目录依次是上表各整图路径中 runs 的父目录。归档运行号为 r1a，前两件再做 r1b。复跑请用未占用的运行号。

```powershell
powershell -NoProfile -STA -ExecutionPolicy Bypass -File 01-SolidWorks/run-shaft.ps1 -Full -PartDirectory 09-Testing/T002-B3b/left -RunId fresh01
python -B 09-Testing/T002-B3b/round1/negative.py
python -B 09-Testing/T002-B3b/round1/verify.py
python -B 09-Testing/T002-B3b/negative.py
```

verify.py 检查归档并从实际 PDF 再截取 300 dpi 局部图。对照 4e5b8b1 的 probe01，逐项核对尺寸值和标注文本、视图、关联数。原生保存关闭重开由原流水线检查。六次结果见 verify.log、各次 final/weights.json、gate.json 及三阶段进程日志。五种输出存放在 native 和 final，DWG 质量仍留 T-006。本轮未放行制造。

## 检查方法

- 按项目指定的 GB/T 4457.4 线宽组合设文档打印粗细线 0.50 / 0.25 mm，设置可见边、尺寸、剖面及装饰螺纹等线型。导出 PDF 时启用当前打印线宽，finally 恢复。按[广东工业大学螺纹画法课件第 21–22 页](https://courses.gdut.edu.cn/pluginfile.php/671534/mod_resource/content/0/7%E6%A0%87%E5%87%86%E4%BB%B6%E5%92%8C%E5%B8%B8%E7%94%A8%E4%BB%B6-%E7%AC%AC1%E8%8A%82%E8%9E%BA%E7%BA%B9.pdf#page=21)核对内螺纹小径粗、大径细，外螺纹大径粗、小径细。四件没有外螺纹，未实测外螺纹。
- pdf_weights.py 从暂存 PDF 解压单页矢量内容流，跟踪图形状态、平移和描边宽度，按 25.4/72 转毫米。按主视图、各段站位和尺寸线匹配轮廓长边、直径尺寸、中心线和剖开内螺纹。0.1 mm 用于坐标量化匹配，轮廓取大于 4 mm 的直线排除基准短横，线宽允差 0.002 mm 覆盖千分点取整。未匹配或不合格不发布最终 PDF、PNG、DWG、SLDDRW。额外在 verify.py 抽测剖面线和引线，剖面线按 45°、中点在断面边界内至少 0.1 mm 取样，避免误取圆周短弦。非通用 PDF 阅读器。
- 局部剖按端别、总深和孔径确定圆心和半径，沿轴投影后在剩余间隙内选位，中心距边界至少 1 mm，覆盖半线宽和 0.7 mm 间隙。不足时报对象并停止。原生尺寸及界线以实际线段裁入轴段包络，再计算距剖切圆心的最近距离，含细线半宽。仅从外角向外延伸的界线不进入剖面。字高和宽度系数不变。
- negative.log 记录原四张 PDF 和两份原生场景分别运行检查器的结果，另测无可用位置。regression.log 为旧反例。软件运行留下的中间零件和视图用于回读，检查失败不发布最终图纸。
