# BK-MD11-CH3｜轴疲劳应力集中与修正系数知识卡

- 知识卡ID：KC-MD11-CH3-001
- 来源：濮良贵等，《机械设计》第十一版（第一至四篇），第3章“机械零件的强度”。
- 本卡已核验页：印刷页27–28、35、43–49；PDF物理页31–32、39、47–53。
- 核验方式：原始PDF高分辨率渲染并检查公式和图表。
- 核心目标：建立第3章疲劳修正系数到第15章轴疲劳安全系数的可追溯计算链。

## 1. 必须区分的系数

1. 理论应力集中系数 alpha：由几何形状和名义应力定义决定，描述弹性理论局部峰值与名义应力的关系。
2. 缺口敏感系数 q：材料对缺口的敏感程度。
3. 有效应力集中系数 k：考虑材料缺口敏感性后的疲劳有效影响。
4. 尺寸及截面形状系数 epsilon：实际尺寸/截面形状对疲劳极限的影响。
5. 表面质量系数 beta：不同表面质量对疲劳极限的影响。
6. 表面强化系数 beta_q：表面强化处理对疲劳极限的影响。
7. 综合疲劳影响系数 K：把 k、epsilon、beta、beta_q 按教材式(3-12)/(3-16)合成后，供疲劳安全系数公式使用。

不能把 alpha、q、k、K、epsilon、beta、beta_q互相替代。尤其第15章式(15-7)/(15-8)分母使用大写K_sigma/K_tau，不可直接把小写k传入。

## 2. 理论应力集中系数：轴肩圆角（附表3-2）

- 来源：印刷页43，PDF物理页47。
- 变量：r/d为圆角半径与小轴径之比；D/d为大轴径与小轴径之比。
- 弯曲和扭转分别有独立表格，数据保存在轴肩与横孔理论应力集中系数附表3-2_3-3.csv。
- 程序 select_shaft_shoulder_theoretical_stress_concentration 支持表格已有的精确r/d和D/d网格值。
- 当前不插值；输入落在表格网格之外时拒绝查值。
- 返回值是理论alpha，不是疲劳有效k。

## 3. 理论应力集中系数：轴横向孔（附表3-3）

- 来源：印刷页44，PDF物理页48。
- 变量：d/D为横孔直径与轴径之比。
- 表列弯曲alpha_sigma：d/D=0、0.05、0.10、0.15、0.20、0.25、0.30时，依次为3.00、2.46、2.25、2.13、2.03、1.96、1.89。
- 表列扭转alpha_tau：同一组d/D下，依次为2.00、1.78、1.66、1.57、1.50、1.46、1.42。
- 程序 select_transverse_hole_theoretical_stress_concentration 支持精确网格查值；不插值。

## 4. 有效应力集中系数：轴键槽（附表3-4）

- 来源：印刷页45，PDF物理页49。
- 表中按材料强度sigma_B给出弯曲k_sigma、扭转k_tau。
- 弯曲：sigma_B=500/750/1000 MPa时，k_sigma=1.50/1.75/2.00。
- 扭转：sigma_B=600/700/800/900/1000 MPa时，k_tau=1.50/1.60/1.70/1.80/1.90。
- 表中空白单元不补值，不插值。
- 表下注明名义应力按扣除键槽的净截面积计算；使用者必须保持名义应力定义与表格一致。

## 5. 有效应力集中系数：外花键（附表3-5）

- 来源：印刷页45，PDF物理页49。
- 表中按sigma_B=400、500、600、700、800、900、1000、1200 MPa给出：
  - 弯曲k_sigma：1.35、1.45、1.55、1.60、1.65、1.70、1.72、1.75；
  - 矩形齿外花键扭转k_tau：2.10、2.25、2.36、2.45、2.55、2.65、2.70、2.80；
  - 渐开线齿外花键扭转k_tau：1.40、1.43、1.46、1.49、1.52、1.55、1.58、1.60。
- 程序按应力模式、材料强度和齿形精确查表，不插值。
- 如果使用这些表列k值，不得再对其重复应用q修正。

## 6. 缺口敏感系数q：附图3-1（初步数字化）

- 来源：印刷页45，PDF物理页49；使用原始教材整页扫描图像。
- 横轴：几何不连续处圆角半径r，单位mm，图示范围0–4 mm；纵轴为q，范围0–1。
- 图中不带括号的强度极限用于弯曲q_sigma：350、420、560、700、980、1400 MPa。
- 图中括号内的强度极限用于扭转q_tau：420、560、840、1250 MPa；它们分别对应同一条曲线的配对标签560、700、980、1400 MPa。
- 数字化控制点保存在钢材缺口敏感系数附图3-1数字化.csv，共200行。
- 程序 lookup_steel_notch_sensitivity_q 在0–4 mm范围内分段线性插值，不允许外推。
- 重要精度说明：这是从扫描曲线图人工/像素数字化的估读数据，不是教材表格精确值。图中0–1.5 mm部分存在曲线标签遮挡，采用低置信度人工重建；接口提示绝对±0.03估计不确定度。必须显式传入 allow_approximate=True 才能查询。
- q曲线可用于研究和辅助计算，但不得直接作为工程放行依据。正式设计前需工程人员对照原图复核关键半径点。

## 7. 尺寸及截面形状系数epsilon：附式3-5、附图3-2和附图3-3

定义（印刷页46，PDF物理页50）：
- epsilon_sigma = sigma_-1d / sigma_-1
- epsilon_tau = tau_-1d / tau_-1

### 附图3-2：弯曲尺寸及截面形状系数epsilon_sigma
- 横轴为截面特征尺寸h（mm），纵轴为epsilon_sigma。
- 图中有三种截面示意图，程序暂用 diamond_icon_section、circular_icon_section、square_icon_section 中性标识，避免在未完成教材结构解释前擅自赋予更具体的截面类型。
- 三个曲线组已形成控制点，程序 lookup_shaft_bending_size_factor 在0–140 mm范围内分段线性插值。

### 附图3-3：圆截面扭转剪切尺寸系数epsilon_tau
- 横轴为圆截面外径D（mm），纵轴为epsilon_tau。
- 实心圆轴曲线已数字化；图中d/D=0.6、0.7、0.8、0.9虚线水平读数也已记录为估读值。
- 程序 lookup_shaft_torsional_size_factor 仅接受图示范围和明确列出的空心比。

以上曲线均为扫描图估读，查询必须显式传入 allow_approximate=True，图示范围外拒绝外推，统一附带绝对±0.03估计不确定度提示。

## 8. 表面质量系数beta：附式3-6、附图3-4

定义（印刷页47，PDF物理页51）：
- beta_sigma = sigma_-1beta / sigma_-1
- beta_tau = tau_-1beta / tau_-1

- 附图3-4横轴为材料强度极限sigma_B（MPa），图示范围约400–1400 MPa；纵轴为弯曲表面质量系数beta_sigma。
- 已按图中表面状态整理：抛光、磨削、精车、粗车、未加工五类曲线。
- 程序 lookup_steel_surface_quality_factor 按表面状态和sigma_B在控制点间分段线性插值。
- 教材指出无扭转试验数据时，beta_tau可近似取beta_sigma。程序将扭转查询明确标记为教材近似，不伪装为独立试验数据。
- 曲线为扫描图估读，统一附带绝对±0.03估计不确定度；不得作为工程放行的唯一依据。

## 9. 表面强化系数beta_q：附式3-7、附表3-9至3-11

定义：
- beta_q = sigma_-1q / sigma_-1

- 来源：印刷页47–48，PDF物理页51–52。
- 附表3-9至3-11分别给出高频表面淬火、表面化学热处理、表面硬化加工的强化系数范围。
- 数据保存在轴表面强化系数附表3-9_3-11.csv，由 lookup_shaft_surface_strengthening_factor_range 按工艺、试件直径和应力集中状态返回原表范围。
- 程序不自动选择范围端点；实际取值必须结合工艺、试件尺寸、应力集中状态和教材说明。

## 10. 从局部缺口系数到综合疲劳影响系数K_sigma/K_tau：式(3-12)、(3-16)

这是将q、alpha、epsilon、beta、beta_q接入第15章疲劳计算的关键公式，已从印刷页28（PDF物理页32）高分辨率原图核对：

K_sigma = (k_sigma / epsilon_sigma + 1 / beta_sigma - 1) / beta_q

K_tau = (k_tau / epsilon_tau + 1 / beta_tau - 1) / beta_q

其中：
- k_sigma、k_tau：有效应力集中系数，不是理论alpha；
- epsilon_sigma、epsilon_tau：尺寸及截面形状系数；
- beta_sigma、beta_tau：表面质量系数；
- beta_q：表面强化系数。

若几何只有理论应力集中系数，则先按附式3-3/3-4计算：
- k_sigma = 1 + q_sigma * (alpha_sigma - 1)
- k_tau = 1 + q_tau * (alpha_tau - 1)

若使用附表3-4/3-5直接给出的有效应力集中系数，则直接使用表列k，不可再重复乘一次q修正。

程序接口：
- calculate_effective_stress_concentration_from_theoretical(alpha, q)
- calculate_shaft_fatigue_influence_factors(k_sigma, k_tau, epsilon_sigma, epsilon_tau, beta_sigma, beta_tau, beta_q)

所有修正输入均要求显式提供。未进行表面强化时，调用者仍须明确输入beta_q=1.0；程序不会默认为1。扭转表面质量系数如无扭转试验数据，只有在明确采用教材近似时才可令beta_tau约等于beta_sigma，并保留近似标记。

## 11. 第15章疲劳安全系数公式连接：式(15-6)至(15-8)

印刷页389（PDF物理页392）式(15-6)至(15-8)，并与第3章印刷页35（PDF物理页39）式(3-37)相互核对：

S_sigma = sigma_-1 / (K_sigma * sigma_a + phi_sigma * sigma_m)

S_tau = tau_-1 / (K_tau * tau_a + phi_tau * tau_m)

S_ca = S_sigma * S_tau / sqrt(S_sigma^2 + S_tau^2) >= S

其中phi_sigma、phi_tau是材料平均应力相关常数。印刷页27（PDF物理页31）式(3-6)给出：
- phi_sigma = (2*sigma_-1 - sigma_0) / sigma_0
- 低碳钢可参考phi_sigma约0.1–0.2；合金钢约0.2–0.3（教材给出的经验范围，仍需材料数据核验）。

印刷页28（PDF物理页32）式(3-15)给出：
- phi_tau = (2*tau_-1 - tau_0) / tau_0
- 教材说明phi_tau可近似取0.5*phi_sigma。

sigma_0、tau_0必须使用与教材极限应力图定义一致的材料参数，不能未经核对就把抗拉强度、屈服强度或其他强度指标代入。程序接口：
- calculate_bending_mean_stress_sensitivity_phi
- calculate_torsional_mean_stress_sensitivity_phi
- approximate_torsional_phi_from_bending（必须显式同意教材近似）
- build_shaft_mean_stress_sensitivity

当前计算器仍要求显式输入或明确选择近似，不根据不完整材料信息自动猜值。

特别区分：
- k_sigma、k_tau：局部有效应力集中系数；
- K_sigma、K_tau：由式(3-12)/(3-16)计算的综合疲劳影响系数；
- 第15章式(15-7)/(15-8)分母使用大写K_sigma/K_tau，不能把小写k直接传进去。

## 12. 程序现状与工程安全边界

已实现：
- 轴肩圆角附表3-2理论alpha精确网格查表；
- 横向孔附表3-3理论alpha精确网格查表；
- 轴键槽附表3-4有效k_sigma/k_tau查表；
- 外花键附表3-5有效k_sigma/k_tau查表；
- 附图3-1 q曲线受控估算；
- 附图3-2/3-3尺寸系数epsilon曲线受控估算；
- 附图3-4表面质量系数beta曲线受控估算；
- 附表3-9至3-11表面强化系数范围查询；
- 教材式(3-12)/(3-16)综合疲劳影响系数K_sigma/K_tau计算。

仍需完成：
- q、epsilon、beta曲线关键点独立复核，尤其文字遮挡区域和截面图标含义；
- phi_sigma、phi_tau材料常数的来源/适用条件核验和可追溯输入；
- 将K_sigma/K_tau与第15章应力幅、平均应力数据流闭环，并用教材例题验证中间过程；
- Windows本机测试和A6项目轴系闭环验证。

工程安全边界：不允许把缺失的q、epsilon、beta或beta_q默认成1；不允许把理论alpha直接当作有效k；也不允许把小写k直接作为第15章式(15-7)/(15-8)中的大写K。估读曲线必须保留人工复核标志。没有完整可靠输入时，疲劳校核必须标记为“输入不足/不可放行”。
