# 独立设计验算 CLI（P0 第一批、第二批）

状态：共享 Python 实现；本机测试证据见本次提交与交付报告。CAD 不在本批范围，未验证真机；Codex/ChatGPT Work 两个独立入口的端到端验收仍待完成。不能把单次命令成功写成双入口设计放行。

## 使用

在仓库根目录进入 `03-Python`，使用项目 Python 3.10+ 环境。无需额外第三方依赖。

```powershell
$env:PYTHONPATH = "src"
python -m mechcalc.verify examples/verification-textbook-pass.json --output verification-report.json
python -m mechcalc.verify examples/verification-textbook-fail.json
python -m mechcalc.verify examples/verification-textbook-pass.json --tolerance-percent 0.05
```

退出码 0：声明的验算项全部一致/满足；1：存在不一致、不满足或无法核验；2：文件、JSON 或报告级参数错误，不能生成有效验算结论。报告以 UTF-8 JSON 保存。不能覆盖原输入文件。

## 输入契约

共用 Schema：`03-Python/schemas/design-verification.schema.json`。顶层为非空 `checks` 数组；每项唯一 `id`、`kind`、`input_source`、`inputs` 和 `submitted`。Schema 描述完整有效输入；实际运行时缺字段返回无法核验或拒绝，禁止静默跳过。所有值是正的物理量，禁止布尔值、NaN、Infinity 或不明确的单位字段；请按字段名转换单位。真实任务 input_source 应注明项目需求/计算书的版本与原始数据来源；程序不替用户认证文档真实性。

| kind | inputs | submitted |
|---|---|---|
| shaft_torque | power_kw, speed_rpm | torque_nm |
| shaft_power | torque_nm, speed_rpm | power_kw |
| shaft_speed | power_kw, torque_nm | speed_rpm |
| stage | power_kw, speed_rpm, ratio, efficiency（明确输入轴状态、单级效率） | power_kw, speed_rpm, torque_nm（输出轴） |
| speed_ratio | input_speed_rpm, output_speed_rpm | ratio |
| gear_ratio | pinion_teeth, gear_teeth（整数） | ratio（大齿轮/小齿轮齿数比） |
| spur_center_distance | geometry=standard_external_spur, module_mm, pinion_teeth, gear_teeth | center_distance_mm |
| parallel_key | 见下 | width_b_mm, height_h_mm, nominal_length_mm |

功率/转速/转矩单级验算直接调用现有 powertrain API，缺失的逆向关系与齿数比、中心距只新增小型独立计算 API。不能将相互矛盾的设计提交结果重新填写为原始条件以取得通过。

## 判定和容差

确定性项：差异百分比 = (提交值−独立复算值)/独立复算值×100%，绝对差异不大于容差且提交值为正则一致。默认 0.1% 在 `mechcalc/verification_config.py`，是项目采用的数值复算策略：覆盖《机械设计》第十一版例题10-1 p.223 的显示位数和第6版《机械设计课程设计》p.17 的9550换算与9549之间的近似差异。不是教材规定的制造公差，也不是 p.16 的总传动比设计允许误差±5%。调用时可覆盖，不作用于强度安全门槛。

平键：只覆盖普通平键静连接（connection=static_parallel_key）。提供 shaft_diameter_mm、hub_length_mm、torque_nm、key_type=A/B/C、layout=single 或 two_opposed_180（两相同规格相隔180°）、weakest_material=forged_steel/cast_iron、load_condition=static/light_impact/impact、allowable_pressure_mpa 和明确的 allowable_basis。程序查表核对截面及许用范围，不自动采用有利端点。缺少可靠依据时不得填充模拟数据。

根据式(6-1)，计算挤压应力，反求最小有效工作长度；A/B/C 分别加回 b/0/b÷2 得出每根键最小名义长度。双键按教材 p.117–118 只计1.5倍单键工作长度。报告标出提交长度、强度所需最小长度、余量百分比=(提交长度/所需最小长度−1)×100%、应力与许用值。够长且强度满足即满足；不足为不满足/安全风险；比较容差不能放宽强度。截面不适用、超出一般长度建议需另核时无法核验；超出轮毂或表列长度范围是独立的几何约束不满足，而非因强度裕量偏大而错误。此工具不验证标准长度系列、剪切（静连接教材以挤压为主）、键槽加工/公差、轴/轮毂强度或其他布局；这些需要单独校核。

任何不一致、不满足、无法核验均阻止整体通过；输入空清单拒绝。整体通过仅指声明的数值检查范围，不能用于工程放行。

## 教材基准

已目视核对本地教材原页：

- 濮良贵等《机械设计》第十一版，例题10-1，印刷页222–223、226（PDF225–226、229）：11 kW、970 r/min、108.3 N·m（由原书1.083×10^5 N·mm换算）、最终模数2 mm、齿数35/112、中心距147 mm。功率与转速逆向例项使用原书同组值反向检验，不声称是独立题目。
- 同书例题11-1，印刷页282–283（PDF285–286）：9 kW、1450 r/min、传动比20，初估效率0.8；原书转矩式展开 P2=9×0.8=7.2 kW、n2=1450/20=72.5 r/min，刊载转矩约948.4 N·m。初估效率仅是教材本例回归输入，不是通用设计依据。
- 同书例题6-1，印刷页118（PDF122）：轴径70 mm、轮毂宽100 mm、转矩2200 N·m、A型20×12×90 mm；锻钢轻微冲击，教材110 MPa。单键149.7 MPa不满足，双键99.8 MPa满足。反求每根键最小名义长度分别为115.2381 mm、83.4921 mm，此为从原题公式独立推导的最小值，不是原书列出的结果。
- 冯立艳、李建功《机械设计课程设计》第6版，印刷页14、16–17（PDF28、30–31），式(2-6)、(2-11)～(2-13)提供传动比及动力参数计算依据。

第一批两个示例 JSON 均取自上述教材；负向测试通过删除字段、修改一个教材输入/提交值等故障注入检查门禁，不作为新教材基准。

## 轴强度（第二批第一个独立变更）

`python -m mechcalc.verify examples/verification-shaft-textbook.json`。

- `shaft_torsion_min_diameter`：表15-3 p.386（PDF389）的材料组及 A0 或许用扭转切应力二选一，`sizing_basis=table_a0/table_allowable_shear_mpa`，`coefficient_value`、`selection_basis` 明示选取理由；式15-2/15-3。实心或常用空心比0.5–0.6；键槽直径经验增量 p.387，必须明确数量和百分比，空心带键槽暂不支持。不是最终强度校核。
- `shaft_bending_torsion`：输入危险截面的 M、T（N·m）、对称弯曲、扭转循环类型、材料、热处理、毛坯直径、选材依据；表15-1 p.378–379（PDF381–382）查许用弯曲应力；p.388–389 式15-5 按精确圆截面模量反推最小直径，名义截面不扣除键槽，未计应力集中、轴向应力、变载荷谱、精确疲劳及刚度。不得用于替代这些核验。
- 两类提交 `diameter_mm`，大于等于最小值即满足，余量=(提交/最小−1)×100%；小于即不满足/安全风险，不使用数值容差放宽。每项报告均有 scope。标量单位按字段名；错单位字段/字符串拒绝，误将数值写入正确单位字段无法自动识别。
- 新 kind 必须声明 `source_quality=verified` 并给出处；`estimate_only` 或标注估读值/非放行依据时返回无法核验（估读值），不得整体通过；旧 kind 可选同字段。表内查表或精确公式不属于图上估读。来源的真实性和工况匹配仍需设计者审查。

基准：濮良贵等《机械设计》第十一版例题15-1，p.394–397（PDF397–400）。P=9.41 kW、n=93.61 r/min、A0=112，教材初算52.08 mm，初选55 mm（尚未加键槽增量）。C截面 M=270.938 N·m、T=960 N·m、d=70 mm、α=0.6、许用60 MPa。原书按0.1d³得18.56 MPa；引擎按πd³/32得18.90 MPa，反算最小47.6312 mm。教材未给实际毛坯直径，示例以已明确选用的表15-1毛坯≤200 mm行上界作条件性复演，不视为实物毛坯记录。真实任务必须提供实际毛坯和来源。50/40 mm反例为故障注入而非教材选型；另测键槽增量、等于门槛、缺字段、错误单位、超范围、估读门禁。Windows Python 3.12 全部548项回归通过；CAD/双入口独立验收依旧未验证。

## 滚动轴承寿命（第二批第二个独立变更）

`python -m mechcalc.verify examples/verification-bearing-textbook.json`（包含原书不满足候选，因此预期退出码1）。`rolling_bearing_life` 只验基本额定寿命：恒定转速及实际总 Fr/Fa、90%可靠度 L10、普通温度区间 ft=1（表13-4 p.335），载荷性质和 fd 选取依据（表13-6 p.337）；由现有引擎计算 P=fd(XFr+YFa)、L10h 及反求 Cmin，见式13-4～13-6、13-8a。球轴承指数3、滚子10/3。输入总轴向载荷须已包含派生轴向力或成对支点实际负荷；不自动计算反力或轴向分配。

- 支持单个60000深沟球（需要同型号可追溯C0，表13-5插值、拒绝外推）、单个70000AC/70000B角接触球、单个30000圆锥滚子（同型号目录 e、Y 必须显式提供），以及例题13-3 的70000AC面对面/背对背同一支点成对安装。配对 C 必须是组合额定值，不能把单个 C 当组合值。15°的70000C暂不支持：表13-5 的 e、Y 随 Fa/C0 变化，现有固定系数接口不可直接用于该验算；其他未支持类型一律无法核验。
- 提交 `model`、`bearing_type`、`rating_arrangement`、`basic_dynamic_capacity_n` 以及 `capacity_input_source`（具体型号、教材版本/页码或产品目录定位；如有 C0/e/Y，同一来源须覆盖这些值）、`capacity_source_type=verified_textbook/verified_catalog`。外部来源由提交者查证、CLI不联网认证真实性；无法提供可靠出处或数据则无法核验，不从型号猜测 C。来源质量 `source_quality=verified`；含估读值、非放行标记或未核验依据的结果不能整体通过。
- 型号仅用于关联提交数据，不与教材或推荐型号作一致性比较。C≥Cmin 满足，反之不满足/安全风险；余量按 C 计算，显示 P、L10h、Cmin、X/Y、fd、ft 等。无论配置容差多大均不放宽安全阈值。
- 本项不覆盖变载荷、非90%可靠度、高温、纯轴向、低速静强度设计、润滑、限速、预紧、配合、轴承尺寸及实际损伤状态。未纳入的工况应另核，不可据此放行。

教材例题基准均为目视核对原页（濮良贵等《机械设计》第十一版）：

| 例题、页码 | 型号与原书额定动载荷 | 复算当量载荷 P / N | 所需 C / N | 复算寿命 / h | 判定 |
|---|---|---:|---:|---:|---|
| 13-3 p.357–358/PDF360–361 | 7209AC 成对，59.5 kN | 14566 | 58505.76 | 37866.70 | 满足 +1.70% |
| 同例原书另一个候选 | 7009AC 成对，41.8 kN | 14566 | 58505.76 | 13129.11 | 不满足 −28.55% |
| 13-1 p.355/PDF358 | 6310 单个，61.8 kN、C0=38 kN | 8868.63 | 63953.90 | 4511.64 | 不满足 −3.37% |

13-3 的要求为36000 h；13-1 为5000 h。13-1 原书将插值Y先舍入1.597，得8870.28 N、4509.12 h；引擎保留1.596491…全精度，差异小于0.1%，判定不变。原书例题未报告实测温度，按原书未加温度修正复演；工程输入应明确真实温度条件。测试包含缺失 C/来源、错误单位字段、超适用范围、单个/成对额定值错用、等于安全门槛、估读闭锁等；非教材数值只用于边界/故障注入，不作为正式例题数据。

第二批收工：轴强度独立提交 16bc4d9（548项本机回归、GitHub CI成功）；轴承寿命完成后 Windows Python 3.12 全量语法检查及561项单元测试全部通过。第一批已获用户确认；第二批实现与软件测试有证据，待用户确认，未做 CAD 真机或独立双入口验收。绘图后核对清单为下一项，等确认后执行，所有副线未动。

## P1.1 计划编号与几何读回契约

在建模前登记顶层可选 `planned_ids`（非空、唯一、不得含 ::，含全部计划对象及传动级），各验算 ID 使用 `planned_id::kind`。CLI 校验编号并将计划集合原样写入报告；旧 P0 独立计算输入仍有效，已存在的这种 ID 前缀作为历史计划编号。P1 的实际对象必须独立由 CAD/BOM 证据获取并对应计划，不得由验算报告生成。

P0 报告保留原有强度与数值判断，新增 `geometry_values` 记录成功计算实际使用的成品/配合几何输入与提交值（mm、齿数；不把材料查表毛坯直径当作成品尺寸）。已有提交行仍为权威，如平键长度带挤压强度字段。P1 必须读回这些及配置矩阵中的全部几何尺寸，不得分类为 design_choice。
