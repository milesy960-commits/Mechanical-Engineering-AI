# D002 · review-14 · #19

以 af604b2bbe91ae9c352c856219393459e395ce30 为执行版本。SolidWorks 2023，Windows PowerShell STA，API 运行。仅供图面复核，未放行制造。旧基准保留在 [review-13/final-B](../../review-13/final-B)。新对照基准候选为 [final-B](../../review-14/final-B)，另存 [final-A](../../review-14/final-A)。每组包含原生工程图、DWG、PDF、PNG、分阶段文件与进程记录。

## 对照与差异

- [重开对照](compare.log) 按尺寸名、框的目标和类型、基准字母及所附轴段比对，重复值分别保留。23 个尺寸、7 个框、4 个基准及 12 个关联 Ra 值不变。另加图纸级 Ra12.5。比较对象为工程数据，不要求二进制文件相同。
- [技术要求](final-B/technical.png) 删除原 4、5，原 6、7 前移。[Φ62](final-B/finish.png) 沿用 Ra-D2。[标题栏上方](final-B/general.png) 用两个原生表面结构符号和括号表达其余表面要求。
- [孔注](final-B/hole.png) M8-6H，有效深 18，底孔 Φ6.8 孔深 21。模型圆柱段 20.9570738953 mm，差 0.0429261047 mm，满足 0.05 mm 核对允差。含钻尖总深 23 mm，见[换算](../../../part-mapping.md)。零件几何未改。
- [E-E](final-B/E.png)、[F-F](final-B/F.png) 的槽底 Ra6.3 箭头分别偏离中心线交点 2.8764、3.5964 mm。日志沿用 A-A-floor、B-B-floor 内部标识。
- [Φ55](final-B/left.png) 尺寸线纸面 X 从 64.240 移至 78.340 mm，局部剖最右 76.340 mm。附带变化仅为基准 C 随动、左侧 0.025 A-B 框左移且引线落点 X 从 94.406 移至 73.455 mm，以避开 C。其余关联落点不变。
- 五个视图回读 mode=2、faceted=False，保留高品质。第一键槽右端在 01-main-revision 日志为 R8 圆边，[PDF 矢量路径](arcs.log) 在同一位置由 10 段弦组成。折线已存在于 PDF 矢量输出，排除 PNG 像素化和视图草稿品质。尚未隔离 SolidWorks 内部离散化设置。局部剖波浪线与 GetPolylines7 超时排查仍留后续。

首次 run-A 成功后，run-B 在基础阶段发生 [slduiu.dll 访问冲突](aborted.log)，两轮不计入连续验收。核对 PID 和创建时间后清理本轮崩溃实例，从零进程重新执行 final-A、final-B。

## 从仓库根目录复现

先确认 SolidWorks 已退出，模板、源零件路径见 run.ps1。使用未占用的新名称，保留原始归档。每次从同一 SLDPRT 独立启动，上一轮进程退出后再运行下一次。回读结果见每组 run.log 的 GEOMETRY END REOPEN 和 BORE，提交及启动时间见 cold.log。

```powershell
$x='08-Projects/D002-API闭环/design-gate/example-15-1/drawing-02/evidence/review-14'
foreach($n in 'verify-A','verify-B'){
  powershell -NoProfile -STA -ExecutionPolicy Bypass -File "$x/run.ps1" -Names $n
  if($LASTEXITCODE){ throw $n }
}
python -X utf8 -B "$x/check.py" review-14/verify-A review-14/verify-B
python -B "$x/arc_audit.py" review-13/final-B review-14/verify-A review-14/verify-B
python -B "$x/regions.py" verify-A verify-B
powershell -NoProfile -STA -ExecutionPolicy Bypass -File "$x/regress.ps1" -OutputDirectory "$x/recheck"
```

局部图使用 pdftoppm，8 px/mm。反测使用各版原图副本，检查导出退出码、零交付文件和原件 SHA-256。review-13 要求同时命中 TECH_CONTENT、HOLE_NOTE、GENERAL_FINISH、BREAKOUT_DIM 和两个 FLOOR_CENTER。旧用例保留原参数，隔离新增检查。详见 [反测](regression-final)、[流水线](pipeline.log)、[契约测试](contract.log)、[计算单测](unit.log)。

反测 7/7 通过，全部零导出且原件哈希不变。16 阶段检查、26 项契约测试、628 项单测通过。final-A、final-B 和反测实例均已退出。
