# D002 依赖清单

基线为合并提交 7f21b7f250e6997033d4ba82095d6657a33afb63。行号按该提交，从 1 起算。下表省略 01-SolidWorks/，阶段类另省略 drawing-stages/。P 表示 08-Projects/D002-API闭环/design-gate/example-15-1，D 表示 P/drawing-02。D/scripts 是阶段文件镜像，同名文件行号相同。目标字段见[入口方案](README.md)。

## 建模与主视图

|文件及行号|现有绑定或能力边界|替代依据|
|---|---|---|
|D/evidence/review-13/run.ps1 1–11|项目目录、review-07 已存零件、变型分支、2023 模板路径、输出轮次|目录清单、环境模板索引、全新运行号，本次建模产物直接传递|
|generate-engineering-drawing.ps1 1–38|只收已有 Part，多份 JSON 和模板由调用端配对，leader-plan 旁加载|从 part.json 解析单一对象图，按哈希核对临时派生文件|
|build-featured-shaft.ps1 12–35、FeaturedShaft.cs 28–91|轴向 X、槽朝 +Y、A/C 槽，C 槽仅左开口|axis、slots 的方向与端型，先约束已支持的组合，超出即拒绝|
|SteppedShaft.cs 65–175、FeaturedShaft.cs 99–193、311–385|回转轮廓及修边依赖轴段顺序与站位|保留动态循环，按累计长度及相邻半径差校核圆角、倒角和直边余量|
|build-featured-shaft.ps1 36–82、FeaturedShaft.cs 194–284、396 起|修边开关和左端螺纹孔、销孔组合，左端选面及回读|finishes 与 holes 分类型遍历，按端面法向和孔中心选面，空集校验零孔|
|verify-featured-shaft-volume.py 27–93|按段积分，槽归段，左孔按螺纹或另一孔型扣除|由特征清单独立积分，禁止未知类型落入销孔分支，空孔扣减为零|
|build-stepped-shaft-drawing.ps1 38–96、119–137|D 序号、A 链序号、lower_first、模型副本与回读文件名|稳定段 ID、链端点、候选侧与输出清单|
|SteppedShaftDrawing.cs 280–439、766–845、865–884|基础与带特征尺寸路径、模型视向、尺寸前缀及环境开关|由视图投影、可见边、尺寸类型和精度配置决定，旧名只作回归别名|
|revise-featured-shaft-main.ps1 11、20–28|D002-main-review 文件名、第二槽所在段末肩、强制一个螺纹孔|项目号派生路径，按槽所属段求定位基准，孔特征按需启用|
|SteppedShaftDrawing.cs 505–565|slots[0/1]、K1/K2/K3、D4 移位、底部 17/8 mm 排距|遍历槽的长度与定位方式，端开槽去重复，尺寸框动态排层|
|SteppedShaftDrawing.cs 570–620、669–711|钻深驱动局部剖、波浪线尝试与圆形回退、孔轴线、标题栏匹配|仅对指定孔剖切，边界失败登记限制，模板锚点和 title 字段映射|

## 阶段、符号和验收

|文件及行号|现有绑定或能力边界|替代依据|
|---|---|---|
|generate-engineering-drawing.ps1 49–83、run-stage.ps1 5–12、17–33|固定 13 次调用，A/B 站位 40/234 mm、列 0.22/0.43、D002-15-1、首个 PDF 和 220 dpi|按依赖生成阶段列表，站位取各槽直段中点，输出 ID 和渲染规格来自清单|
|LeftViewProbe.cs 45–59、RemovedSectionProbe.cs 50–80|右排左端视图、切线外伸和断面包络阈值|投影制式、图框可用区、局部直径及各视图包络|
|DetailViewProbe.cs 46–69、FinalizeProbe.cs 45–74|指定肩部圆心、局部放大倍率和半径引出位置|details 指向圆角 ID，按真实弧心、弧半径与空白区确定比例和文字|
|AnnotationProbe.cs 48–85、115–126|A-A/B-B、KeyWidth/Depth、深度下偏差、D1/3/4/7 的 k6/m6/n6|按槽生成宽度与跨径尺寸，配合代号及上下偏差引用对应规格|
|HoleAnnotationProbe.cs 60–82|固定孔径和偏心、M8、Φ4 H7、PinOffset|孔口边识别、螺纹规格、底孔深度和偏心投影，无孔不建|
|validate-drawing-parameters.ps1 10–30、DrawingParameterConfig.cs 24–78|基准和七项特征公差清单，按字符串查找|验证引用闭合、类型、唯一性和单位，显式空集合须与特征相符|
|GdtProbe.cs 132–185、DwgLayoutProbe.cs 81–148|四个固定直径、两槽对称度、重建四框及相对偏移|datums、gtol 按 ID 关联到尺寸或面，按实际需重建类型计数|
|FinishProbe.cs 86–133、LeaderPlan.cs 51–72、90–126、150–196|指定 Axial、双断面、Ra 双来源、按位置排序认对象、肩坐标拼键|以面 ID 关联唯一 Ra 值，取相邻直径判外侧，重开按关联实体和视图身份核对|
|LayoutFinalProbe.cs 57–98|特定直径精度、半径注释、最右两符号排序和偏移|尺寸格式取规格，按目标面定位，包络求空位|
|PrintLayoutFix.cs 24–42、95–168、182–275|键宽深名前缀、Ⅰ、双基准、断面标题、两径向框和最外圆柱度|按语义枚举，字母池排除基准，按邻近障碍决定折弯与候选位置|
|AnnotationGeometry.cs 67–78、100–209、410–448、550–610、700–795|竖直剖切、固定避让距离、尺寸名前缀、单字符识别|按视图变换求切线方向，真实文本及符号包络加纸面余量，保留外侧、交叉及重开检查|
|DrawingLayout.cs 78–90、175–190|左边距、图框及标题栏保留区|从模板读图幅和禁入区，无法识别拒绝排版|
|ExportFinalProbe.cs 65–95、110–152|23 个值、配合偏差、基准面范围、五视图两断面七框 ABCD|比较独立期望集合与回读集合，要求双向无差集，禁止只核数量|
|test-drawing-pipeline.ps1 7–22、test-leader-landings.ps1 28–51|ABCD、源码镜像、旧图预期错误名|通用契约测试与项目快照分离，旧图按原始参数运行|
|D/evidence/review-13/check.py 9–末尾、regress.ps1 3–末尾|固定文件名、23/7/4、Axial 与 Cyl-D7、旧图路径|仅保留为 D002 基线夹具，通用检查器接收期望清单与实际产物路径|

## 项目数据边界

以下为源数据的实际行号。保留 D002 值作为项目输入，禁止复制为引擎默认值。

- `P/shaft.json:1–141` → segments，累计站位与包络由段长和直径计算。
  schema_version L2、part_type L3、units L4、axis L5、origin L6、total_length_mm L7、max_diameter_mm L8、analytic_volume_mm3 L9、segments L10、revolve_profile_points_mm L61、geometry_status L131、unresolved_manufacturing_details L132、release_status L140

- `P/model-02-input.json:1–24` → slots、finishes、holes 按所属特征引用。
  base L2、keyways L3、keyway_radial_direction_yz L7、shoulder_fillets L8、end_chamfers L16、left_end_holes L20

- `D/drawing-parameters.json:1–56` → title、配合、基准、公差、Ra 和技术要求。
  schema L2、units L3、title L4、datums L10、geometric_tolerances L16、surface_roughness L25、technical_requirements L39、fit_tolerances L48

- `D/leader-plan.json:1–167` → 面引用及引线偏好，删除重复 Ra 数值。
  section_labels L2、shaft L3、features L4、lower_first L5、targets L10

- `D/axial-dimensions.json:1–10` → 轴向链引用边界 ID。
