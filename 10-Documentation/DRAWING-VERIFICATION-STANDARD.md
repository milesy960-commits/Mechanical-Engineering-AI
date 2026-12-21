# 画图后强制核对与证据规范（P1.1）

适用于 ChatGPT Work 与 Codex 的共同项目；屏幕操作、宏或混合方式均执行。同一项目保存原始模型、图纸、BOM、计算书、P0 验算输入/报告、填写后的清单及证据。**没有逐项检查证据，不得宣称绘图完成。**

状态：共享规范、模板与本地校验实现；CAD 真机与双入口独立端到端使用未验证。本修订不修改 CAD 接口、宏或 P0 计算公式；P0 仅扩展计划编号与几何字段记录契约。校验器只读文件、检查记录完整性及记录之间的一致性；不执行 CAD、不判断实际干涉或强度、不认证证据内容、不替代《ENGINEERING-QUALITY-GATES.md》的工程放行。即使输出记录完整，也不代表设计正确。

## 1. 验收步骤与证据

| `checks` ID | 必做事项 | 证据 |
|---|---|---|
| `drawing_method` | 记录 screen（屏幕）、macro（宏）或 mixed（混合）；CAD 软件实际版本，SolidWorks 记录 SP；宏/混合记录每个宏的文件名与版本/提交号。 | 操作日志、软件版本截图、宏列表（如适用） |
| `popup_log` | 逐个记录弹窗的原文、原因、处理方式及最终状态；无弹窗也确认完整记录。 | 操作日志，以及每个弹窗的截图或原文日志 |
| `critical_dimensions` | 从保存后重新打开的模型回读关键尺寸、型号等，按对象、验算项及字段逐项与 P0 报告的提交值核对，写出两值、单位、容差依据及结果；不能从计算书直接抄写当作模型读回。 | 尺寸读回日志、截图；逐条有证据 |
| `assembly` | 运行干涉检查并记录干涉数；检查配合关系、自由度，排除悬空/浮动件。未约束数为0；设计要求的运动自由度需在证据中说明并验明约束符合预期。 | 干涉报告、配合/自由度检查记录 |
| `parameter_update` | **先另存独立副本，禁止修改原始文件**（装配体需隔离所有可能被修改的引用零件，不仅另存装配文件）。在副本上改变一个关键参数，重建并回读，再恢复、重建、回读。记录副本路径、参数、单位、前/后/恢复值、两次重建结果；确认原文件未改动。 | 副本、路径及引用隔离记录、前后截图/重建日志；建议记录原文件前后SHA-256 |
| `engineering_drawing` | 检查视图/剖视、关键尺寸完整性、尺寸链闭合、公差配合、基准、标题栏及明细栏与模型、BOM、计算书一致；无漏标关键尺寸。 | 图纸及尺寸链、标题栏、明细栏核对记录 |
| `calculation_coverage` | 以 BOM 或正式单零件对象清单为源，检查下节必验项逐对象是否声明、是否满足。 | BOM截图/导出、验算报告、对照记录 |

每个检查项填写 `result=通过/不通过/不适用`、`reason`（不通过/不适用必说明）、`evidence`（非空路径数组）。证据只能用实际文件，必须存在且大小>0，不能用空目录/空文件/文本占位。相对路径以清单 JSON 所在目录为基准；本机绝对路径也必须解析到同一目录或其子目录内，`..`、符号链接等导致越界一律判缺证据；模型、工程图、BOM来源模型及测试副本路径同样受目录限制。即使不适用也需要理由及证明适用范围的证据。仅零件可豁免装配检查、任务明确只交付模型且未附图纸可豁免工程图检查；绘图方式、弹窗、尺寸读回、参数更新、验算完整性不得豁免。纯二维无模型流程当前未覆盖，不能以此模板宣告记录完整。

证据文件（所有 `evidence`、`user_report_evidence` 列表）必须独立：按文件原始字节计算 SHA-256，同一项内、不同检查项、BOM、不同读回记录及警告记录之间均不得重复引用相同哈希，改名复制也不允许。各独立证据记录只使用一次，必要时应针对各检查实际生成独立截图或日志，禁止通过改写无关字节制造不同哈希。原模型与 BOM 来源模型指向同一模型是来源关联而非证据列表重复。输出 `evidence_files` 逐条登记通过路径、格式及去重检查的证据：记录位置 `location`、项目相对路径 `path`、`sha256`、`size_bytes`；被拒绝的引用在阻塞原因中显示。

证据格式按声明路径的扩展名（不区分大小写）检查：PNG、JPG/JPEG、WEBP、BMP检查对应文件头；PDF以 `%PDF` 开头；CSV、TXT、JSON、XML、TSV、LOG、MD须按UTF-8读取、非空白且不含NUL，JSON还须可解析为合法JSON；XLSX须是非空有效ZIP并通过CRC检查。其他不支持的格式（含旧版二进制XLS）拒绝，必要时原样保留原文件并另外导出CSV/PDF等受支持证据。格式错误均判缺证据。原生CAD模型路径独立进行存在性、大小及目录检查，不把原生CAD字节当图片或文本格式验证。

### 警告停机规则

中英文关键词配置在 `03-Python/src/mechcalc/drawing_verification_config.py`，不区分英文大小写：错误、警告、无法、冲突、过定义、重建失败、失败、悬空、Error、Warning、Cannot、Failed、Over defined、Rebuild（含常见连字符变体）。**原文包含任一关键词：停止当前操作，不得自行点掉，先向用户报告原文、截图和建议处理方式，等待明确决定；之后记录实际处理及复查。** 无法确认原因时标未核验，不得伪造原因。警告存在本身不必然失败，但未报告或未处理、缺用户决定/报告证据则阻塞。

`popup_log.all_events_recorded=true` 表示已逐个记录全过程；`events=[]` 只在确无弹窗时使用，仍须在 `checks.popup_log.evidence` 附日志。事件结构（尖括号内容须替换为真实记录）：

```json
{"original_text":"<原文>","cause":"<已确认原因>","action":"<实际处置>","status":"已处理","evidence":["<截图或日志>"],"reported_before_dismissal":true,"user_decision":"<用户实际决定>","user_report_evidence":["<报告及决定记录>"]}
```

## 2. 模型证据决定必验对象，不允许反向生成

### P1.1 单零件替代清单

仅当 `model.type=part`、`deliverable=model_only` 且无图纸时，允许 `part_objects` 代替 BOM；带图纸或装配体仍必须提交 BOM。已有合法模型零件表仍可使用。模型保存、关闭、重新打开后独立截图：特征树及展开后的实体文件夹（两张独立截图，不与其他检查重复使用）；按截图真实名称逐个转录实体，记录实际实体总数 `body_count`。模型文件 `model.sha256` 及清单 `model_sha256` 应与校验器重新计算的原始文件 SHA-256 一致；模型缺失或无法读取为无法复核，哈希不符阻塞。原件与清单来源路径必须指向同一文件。实体数、清单对象数、不同实体名称必须一致；多余、重复或缺失实体一律未核验。只有实际核对完成才填写 `all_instances_reconciled=true`，不得从验算报告反推实体、名称或数量。

```json
{"source":"part_feature_tree","source_model":"04-Models/<原生文件>","model_sha256":"<真实SHA-256>","all_instances_reconciled":false,"feature_tree_evidence":[],"body_folder_evidence":[],"body_count":null,"objects":[{"id":"<实际对象ID>","planned_id":"<P0计划编号>","body_name":"<CAD实体实际名称>","name":"<零件名称>","quantity":1,"roles":["shaft"]}],"gear_stages":[]}
```

BOM 或单零件清单缺失、不完整或证据无效时，输出 `未声明的必验项: "范围未确定"`，不得以空数组表示已覆盖。机器仅能校验登记数量与证据文件，不能读取图片内容或自动识别 CAD 实体，必须人工核对截图所示数量和名称。


在模型完成且重开后，从模型零件表（单零件）或装配体 BOM 导出/截图，保留原始文件；逐个实例核对并转录 `bom.objects`，重复型号按数量展开，**每个实例都有独立ID且 quantity=1**，不能把三个轴合并为一个“轴类”。保留 BOM 行号、原始名称、实例ID及角色；一体齿轮轴兼具 `shaft` 与 `gear`；无法分类不得任意标 other，必须核对原模型及其功能。`other` 需 `classification_basis` 解释为何不在本批必验范围，例如紧固件；该分类不免除其他工程质量门。`all_instances_reconciled=true` 只能在逐行核对截图/导出数量后填写。不得从验算报告反推 BOM 或删去未验算实例。

禁止角色伪装：当 `roles=["other"]` 且名称含“轴、齿轮、齿、键、轴承、shaft、gear、key、bearing、pinion”中的任一关键词（英文不区分大小写、按子串匹配），判未核验项，提示“名称显示为承载或传动件,不得归为other”。名称误命中也不得通过改名绕过；应核实实际角色、由用户审查后有需要再调整规则。

`bom.source=model_part_table/assembly_bom`，`source_model` 须与本次原模型相同，`evidence_format=screenshot/export`，附相应原始文件路径。BOM截图/导出内容、转录完整性和角色分类需人或CAD回读审核；本脚本不解析任意BOM格式或截图，无法识别故意隐瞒的BOM行。

对象结构：`{"id":"<实例ID>","bom_row":"<表行>","name":"<零件名>","quantity":1,"roles":["shaft"],"classification_basis":"<分类依据>"}`。ID不得含 `::`。每一啮合级在 `bom.gear_stages` 登记 `id`, `pinion_id`, `gear_id`, `pairing_basis`（依据实际装配关联）；前两者之外的 gear ID 不得遗漏、同一齿轮不能重复归级。本初版适用于独立标准外啮合直齿轮对，其他拓扑须扩展规范后再验收。

| `design_type` | BOM 最低要求 | 必验类型 |
|---|---|---|
| `transmission_shaft` | ≥1轴 | 各轴：扭转初估、弯扭合成 |
| `parallel_key_connection` | ≥1键 | 各键：平键强度 |
| `spur_gear_drive` | ≥2齿轮、1级 | 每级：输出P/n/T、齿数比、转速比、中心距、齿轮接触与弯曲强度；存在的各轴还需动力状态 |
| `rolling_bearing_support` | ≥1轴承 | 各轴承：基本额定寿命 |
| `two_stage_spur_reducer` | ≥3轴、4齿轮、1键、1轴承、恰好2级 | 各轴P/n/T及两类强度、各级齿数/转速比、中心距和两类齿轮强度、各键强度、各轴承寿命 |

最低数量不是完整数量；BOM中存在的所有 shaft/key/bearing/gear 角色都会触发相应必验项，不论设计类型。齿轮传动和减速器必须提交装配体及其BOM，不得以单零件豁免装配检查。特殊无键/不同结构减速器或未知设计类型不在首批矩阵适用范围，禁止凑假对象。成对轴承仍保留两个物理实例；原P0成对额定寿命可在两实例的独立记录中注明同一个实际支点/成对计算依据，不得把单只容量当作成对容量。轴的两个强度种类按相应轴段记录，若一个轴需多危险截面，工程检查证据应逐截面覆盖；本初版脚本仅强制每实例每类至少一条。

### 报告对照契约

生成 P0 验算输入时，依据设计时独立登记的计划编号，使用 `id=<planned_id>::<kind>`；P0可显式声明顶层 `planned_ids`（含不需强度验算的对象、传动级），旧报告已有的编号前缀作为历史计划编号；P1实际对象/传动级须分别填写唯一 `planned_id`，与P0计划集合一一对应，不得用实际ID无条件替代，P0 正常产生的报告原样保存。不得事后将无关计算改名以充数。`kind` 为现有 `shaft_torsion_min_diameter`、`shaft_bending_torsion`、`parallel_key`、`rolling_bearing_life`、`gear_ratio`、`speed_ratio`、`spur_center_distance` 等；每级动力状态须有完整 `stage` 三字段，各轴可使用其完整 `stage` 三字段或三个 `shaft_power/shaft_speed/shaft_torque`。逐行状态必须为一致/满足且报告总体通过，必验字段须有提交值、复算或最低需求值及来源。报告中其他已声明的不满足、无法核验、不一致或标注估读/非核验来源的行亦阻塞。

齿轮强度 (`spur_gear_strength`) 是必验项，但 P0 CLI 尚未接入，现阶段列为未核验，**即使人为填入满足也不能通过**。P1.1 新报告将已验算输入/提交中的成品与配合几何字段（mm、齿数）按原值登记为 geometry_values（不视为新的强度计算；毛坯直径是材料查表条件而非成品尺寸）。缺少这些可追溯字段的历史报告仍阻塞对应尺寸，不得伪造值。未实现齿轮强度仍阻塞。其他设计类型/强度、疲劳、刚度等按真实任务质量门增加，本规范不是完整工程校核。

`critical_dimensions` 每条记录：

```json
{"object_id":"<实际实例或传动级ID>","category":"verified","kind":"shaft_bending_torsion","field":"diameter_mm","unit":"mm","model_value":null,"report_value":null,"comparison_tolerance":null,"tolerance_basis":"<设计允许的对照误差依据>","result":"","evidence":[]}
```

`report_value` 从对应验算行的 `submitted` 直接取值（不是 minimum_required 或 calculated）；轴径按两类验算逐条记录，键记录长度/宽/高，齿轮级记录中心距、模数、两个齿数。轴承型号使用 `field=model, unit=型号`，与对应 `rolling_bearing_life` 行的 `model` 比较完全相等（不是与教材推荐型号比较）。数值对照必须明确单位和合理的对照容差及依据；记录一致性检查只验证读回值、报告值及所声明容差之间是否自洽，不决定工程上容差是否合理。每条必须声明 category。P0已提交或必验矩阵内的尺寸必须为 verified，且以真实提交值/geometry_values对照；换单位、改类别或删除必验记录均不能通过。P0没有对应字段且不属于必验矩阵的独立设计取值可为 design_choice，必须明确 CAD 定位、design_basis、design_value、实际 model_value、单位、对照容差及依据，report_value 为 null，逐条附独立读回证据。报告另列“未经强度验算的设计取值”，不可据此认定强度已核验。未读回或不一致仍阻塞。

```json
{"object_id":"<实际实例ID>","category":"design_choice","kind":"segment_length","field":"length_mm","unit":"mm","model_locator":"<实际特征/截面>","design_basis":"<真实设计依据>","design_value":null,"model_value":null,"report_value":null,"comparison_tolerance":null,"tolerance_basis":"<依据>","result":"","evidence":[]}
```


## 3. 执行、阻塞与限制

复制 `10-Documentation/templates/drawing-verification-checklist.json` 到项目目录，按实际结果填写；保留空值的模板本身不能通过。项目环境下：

```powershell
Set-Location .\03-Python
$env:PYTHONPATH = 'src'
python -m mechcalc.verify_drawing <清单JSON路径> <P0验算报告JSON路径>
```

输出 JSON：`overall` **仅为“记录完整”或“未完成”**。记录完整附 `仅表示检查记录齐全,不代表设计正确`；只有此时退出码0。其他情况退出码1，列出 `blockers`（category/location/reason）以及 `未声明的必验项`。阻塞分类仅为缺证据、缺必验项、未核验项、未处理警告、验算不满足；输入格式无效也视未核验。独立工程判断仍由设计者完成并接受用户验收，不能以非空文件、手工勾选或通过命令代替真实证据核对。

### 已知局限

本脚本不识别图片内容，不能证明截图真实，只能提高伪造成本。文件头正确并不代表图片能完整解码、PDF可正常显示或ZIP内部确为Excel工作簿；SHA-256仅检测完全相同的字节，不能识别同一截图的重新编码、内容造假或证明记录生成时间。BOM 转录及角色分类、原始模型未修改声明、图片/日志内容仍需真实 CAD 回读和人工核对。路径/格式及哈希均为校验时的文件快照，不证明之后没有修改；任何变更后须重跑校验并保存新报告。

2026-12-21：P1 初版 Windows Python 3.12 语法检查、JSON模板解析及584项全量单元测试通过（新增23项记录校验测试）。用户验收逻辑通过并要求补丁；补丁新增7项测试，全部591项回归通过。本机软件测试使用临时非空记录文件、格式签名测试数据和P0例题回归报告，只验证记录逻辑；不冒充真实模型/截图，不构成 CAD 真机或双入口独立验收。所有真机行为仍标未验证。第一、第二批P0已获用户确认；P1补丁完成后待用户核验，P2未启动。
