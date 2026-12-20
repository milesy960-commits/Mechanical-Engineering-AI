# Mechanical Engineering AI

面向真实机械工程工作的 AI 机械工程师知识与自动化系统。

**双入口目标：ChatGPT Work 与 Codex 是两个能力对等的 AI 机械工程师入口。** 两者共享本仓库、知识库、`03-Python/mechcalc`、CAD 参数契约与 MCP 工具；任何能力不得只保存在 Codex 专属 Skill/配置中。入口规则见 [AGENTS.md](AGENTS.md)，实际操作见 [双入口启动与使用指南](10-Documentation/DUAL-ENTRYPOINT-GUIDE.md)，验收门槛见 [双入口端到端验收](09-Testing/DUAL-ENTRYPOINT-ACCEPTANCE.md)。

## 1. 长期使命

建设一套能够理解机械工程任务、检索可靠工程知识、完成可追溯计算、辅助设计决策、驱动CAD/CAE工具、验证工程结果并形成完整交付资料的系统。

**减速器不是项目目标或长期中心任务。** A6组课程设计仅作为历史计算回归/已有能力验证样例保留，不围绕它规划后续路线。后续项目优先覆盖轴、机构、夹具、自动化设备、机械零部件与整机等真实工程任务。

## 2. 核心系统模块

- 01-SolidWorks：参数化零件、装配、工程图与模型检查
- 02-CAD-CAXA：二维工程制图、尺寸标注和图纸交付
- 03-Python：可复用、带单位、可测试的机械工程计算引擎
- 04-MCP：机械软件和工程工具的受控自动化接口
- 05-Codex-Skills：Codex 入口发现/薄封装层（非能力本体；通用规则与实现必须在共享目录）
- 06-AI-Agents：需求理解、方案规划、知识检索、任务编排和审查
- 07-Mechanical-Knowledge：教材、标准、手册、公式、材料与案例知识库
- 08-Projects：独立工程项目及其输入、设计、计算和交付物
- 09-Testing：公式、软件、模型、仿真和端到端验证
- 10-Documentation：系统文档、操作规范和工程交付模板

## 3. 系统总览文档

第十章知识库/计算引擎收尾审计（2026-12-20）：
- [第十章收尾审计](07-Mechanical-Knowledge/06-进度/第10章知识库与计算引擎收尾审计-2026-12-20.md)
- [图10-18/10-19中心线端点与来源复现审计](07-Mechanical-Knowledge/06-进度/第10章图10-18_10-19中心线端点与来源复现收尾审计_v1.md)


- [双入口统一工作规范](AGENTS.md)
- [ChatGPT Work 与 Codex 双入口启动指南](10-Documentation/DUAL-ENTRYPOINT-GUIDE.md)
- [双入口端到端验收门槛](09-Testing/DUAL-ENTRYPOINT-ACCEPTANCE.md)
- [外部 CAD 自动化仓库分阶段试点登记](10-Documentation/EXTERNAL-CAD-PILOT-REGISTER.md)
- [2026-12-20 云端预备完成：明日本机执行清单](10-Documentation/2026-12-20-CAD-PILOT-REMOTE-PREP.md)
- [系统总体架构](SYSTEM-ARCHITECTURE.md)
- [机械工程全领域能力地图](ENGINEERING-DOMAIN-MAP.md)
- [工程质量门槛](ENGINEERING-QUALITY-GATES.md)
- [项目建设路线图](PROJECT-ROADMAP.md)
- [Python计算引擎](03-Python/README.md)
- [最新知识库进度 v1.103](07-Mechanical-Knowledge/06-进度/建库进度-v1.103.md)
- [第10章疲劳图表原书扫描页哈希清单](07-Mechanical-Knowledge/03-公式数据库/第10章疲劳图表原书扫描页哈希清单.csv)
- [第10章图10-13像素坐标可复现性审计](07-Mechanical-Knowledge/06-进度/第10章图10-13像素坐标可复现性审计-2026-12-20.md)
- [第10章图10-18/10-19材料组引线与图注独立目视复核](07-Mechanical-Knowledge/06-进度/第10章图10-18_10-19材料组引线与图注独立目视复核_v1.md)
- [第10章例题10-1疲劳材料与寿命系数来源闭环审计](07-Mechanical-Knowledge/06-进度/第10章例题10-1疲劳材料与寿命系数来源闭环审计_v1.md)
- [第10章图10-20(d/e)双轴曲线追踪收尾审计](07-Mechanical-Knowledge/06-进度/第10章图10-20(d_e)双轴曲线追踪收尾审计_v2.md)
- [图10-13 v4扫描畸变保守误差数据](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-13_KFbeta_KHbeta原尺寸中心线复核_v4_含扫描畸变保守误差.csv)
- [第10章例题10-1循环次数与N>Nc经验区复核](07-Mechanical-Knowledge/06-进度/第10章例题10-1循环次数与N大于Nc经验区复核_v1.md)
- [第10章图10-13跨分辨率像素复核与扫描畸变审计](07-Mechanical-Knowledge/06-进度/第10章图10-13跨分辨率像素复核与扫描畸变审计_v1.md)
- [第10章图10-13原尺寸中心线v3独立结构复核](07-Mechanical-Knowledge/06-进度/第10章图10-13原尺寸中心线v3独立结构复核_v1.md)
- [图10-13 KFβ反向估算接口](03-Python/src/mechcalc/machine_elements/gear_figure_10_13_kfbeta.py)
- [图10-13 KFβ反向估算数据（源图估读）](03-Python/src/mechcalc/machine_elements/gear_figure_10_13_kfbeta_data.py)
- [表10-4 KHβ与图10-13 KFβ串联估算接口](03-Python/src/mechcalc/machine_elements/gear_face_load_factor_chain.py)
- [直齿圆柱齿轮载荷系数组合估算接口](03-Python/src/mechcalc/machine_elements/spur_gear_load_factor_bundle.py)
- [第10章齿轮传动收尾审计](07-Mechanical-Knowledge/06-进度/第10章齿轮传动收尾审计-2026-12-19.md)
- [第10章表10-3与表10-4异常值复核](07-Mechanical-Knowledge/06-进度/第10章表10-3与表10-4异常值复核-2026-12-19.md)
- [第10章图10-13坐标轴复核纠错](07-Mechanical-Knowledge/06-进度/第10章图10-13坐标轴复核纠错-2026-12-19.md)
- [第10章教材例题10-1独立复算基准](07-Mechanical-Knowledge/06-进度/第10章教材例题10-1独立复算基准-2026-12-19.md)
- [通用工程图表坐标数字化工具](03-Python/src/mechcalc/core/chart_digitization.py)
- [第10章图10-18/10-19原图组号端点复核 v2（历史估读，保留审计）](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-18_10-19原图组号端点复核_v2.csv)
- [第10章图10-18 KFN 原图中心线追踪 v3（269点，估读）](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-18_KFN原图中心线追踪_v3_估读.csv)
- [第10章图10-18 KFN 原图追踪审计 v3](07-Mechanical-Knowledge/06-进度/第10章图10-18_KFN原图追踪审计_v3.md)
- [第10章图10-19 KHN 原图中心线追踪 v3（156点，估读）](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-19_KHN原图中心线追踪_v3_估读.csv)
- [第10章图10-19 KHN 原图追踪审计 v3](07-Mechanical-Knowledge/06-进度/第10章图10-19_KHN原图追踪审计_v3.md)
- [第10章图10-20(c)左侧局部曲线追踪 v1（27点）](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-20_c_左侧局部曲线分支源图追踪_v1.csv)
- [第10章图10-20(c)左侧局部曲线追踪审计](07-Mechanical-Knowledge/06-进度/第10章图10-20(c)左侧局部曲线追踪审计_v1.md)
- [第10章图10-20(c)曲线追踪方法与标定 v2](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-20_c_曲线追踪方法与标定_v2.json)
- [第10章图10-20(c)材料线型—分支交叉核验 v2](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-20_c_材料线型分支交叉核验_v2.csv)
- [第10章图10-20(c)材料线型交叉核验审计 v2](07-Mechanical-Knowledge/06-进度/第10章图10-20(c)材料线型交叉核验审计_v2.md)
- [第10章图10-20(d/e)材料处理条件分支门禁 v1](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-20_d_e_材料处理条件分支门禁_v1.csv)
- [第10章图10-20(d/e)条件与双硬度轴门禁审计（历史版）](07-Mechanical-Knowledge/06-进度/第10章图10-20(d_e)条件与双硬度轴门禁审计_v1.md)
- [图10-20(d)六分支51点估读](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-20_d_六分支中心线追踪_v1_估读.csv)
- [图10-20(e)八分支69点估读](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-20_e_八分支中心线追踪_v1_估读.csv)
- [第10章图10-21(a)铸铁接触疲劳极限六分支中心线追踪v2（228点）](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-21_a_铸铁六分支中心线追踪_v2_估读.csv)
- [第10章图10-21(a)中心线追踪方法v2](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-21_a_铸铁六分支方法_v2.json)
- [第10章图10-21(a)追踪审计v2](07-Mechanical-Knowledge/06-进度/第10章图10-21(a)铸铁接触疲劳极限追踪审计_v2.md)
- [第10章图10-21(c)左侧局部曲线估读（27点）](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-21_c_左侧局部曲线分支源图追踪_v1.csv)
- [第10章图10-21(c)左侧追踪方法与标定](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-21_c_左侧局部曲线追踪方法与标定_v1.json)
- [第10章图10-21(c)左侧追踪审计](07-Mechanical-Knowledge/06-进度/第10章图10-21(c)左侧局部曲线追踪审计_v1.md)
- [第10章图10-21(c)材料线型—分支交叉核验 v2](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-21_c_分支线型与材料候选交叉表_v2.csv)
- [第10章图10-21(c)材料线型交叉核验审计 v2](07-Mechanical-Knowledge/06-进度/第10章图10-21(c)材料线型交叉核验审计_v2.md)
- [第10章图10-21(d)表面硬化钢及铸钢三分支估读（18点）](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-21_d_表面硬化钢及铸钢三分支源图追踪_v1.csv)
- [第10章图10-21(d)三分支追踪方法与标定](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-21_d_表面硬化钢三分支追踪方法与标定_v1.json)
- [第10章图10-21(d)三分支追踪审计](07-Mechanical-Knowledge/06-进度/第10章图10-21(d)表面硬化钢三分支追踪审计_v1.md)
- [第10章图10-21(d)六分支候选估读（27点）](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-21_d_渗碳及表面硬化钢六分支源图追踪_v2.csv)
- [第10章图10-21(d)六分支追踪方法与标定 v2](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-21_d_渗碳及表面硬化钢六分支追踪方法与标定_v2.json)
- [第10章图10-21(d)六分支追踪审计 v2](07-Mechanical-Knowledge/06-进度/第10章图10-21(d)渗碳钢与表面硬化钢六分支追踪审计_v2.md)
- [第10章图10-19 KHN 原图追踪审计 v3](07-Mechanical-Knowledge/06-进度/第10章图10-19_KHN原图追踪审计_v3.md)
- [第10章图10-18/10-19旧坐标轴锚点（历史审计，图10-18已由v3纠正）](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-18_坐标轴刻度锚点.csv)
- [第10章图10-18 KFN旧分段估读（已隔离）](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-18_KFN曲线分段采样估读.csv)
- [第10章图10-19 KHN旧分段估读（已隔离）](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-19_KHN曲线分段采样估读.csv)
- [第10章图10-20材料系列映射](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-20_材料系列与坐标映射.csv)
- [第10章图10-20(b)坐标轴锚点](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-20_b_坐标轴刻度锚点.csv)
- [第10章图10-20(b)σFlim估读数据](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-20_b_正火低碳钢铸钢_σFlim估读.csv)
- [第10章图10-21(b)坐标轴锚点](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-21_b_坐标轴刻度锚点.csv)
- [第10章图10-21(b)旧端点插值数据（历史估读）](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-21_b_正火处理钢铸钢_σHlim估读.csv)
- [第10章图10-21(b)600 dpi源图中心线追踪v3（28点，估读）](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-21_b_正火处理钢铸钢_600dpi中心线追踪_v3_估读.csv)
- [第10章图10-21(b)中心线追踪方法与标定v3](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-21_b_中心线追踪方法与标定_v3.json)
- [第10章图10-21(e)材料线型与ME/MQ/ML分支清单](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-21_e_材料线型与ME_MQ_ML分支清单_v1.csv)
- [第10章图10-21(e)六条可见分支源图审计](07-Mechanical-Knowledge/06-进度/第10章图10-21(e)六条可见分支源图审计_v1.md)
- [第10章图10-21(c)左侧分支线型—材料候选交叉表](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-21_c_分支线型与材料候选交叉表_v1.csv)
- [第10章图10-21(c)左侧分支线型交叉核验审计](07-Mechanical-Knowledge/06-进度/第10章图10-21(c)左侧局部分支线型材料候选交叉核验_v1.md)
- [第10章图10-21(b)600 dpi中心线追踪审计v3](07-Mechanical-Knowledge/06-进度/第10章图10-21(b)600dpi中心线追踪审计_v3.md)
- [第10章图10-21材料系列映射](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-21_材料系列与坐标映射.csv)
- [第10章图10-19旧接触寿命端点（已隔离）](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-19_KHN曲线锚点估读.csv)

- [第10章图10-13原尺寸中心线复核 v3（67点，估读）](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-13_KFbeta_KHbeta原尺寸中心线复核_v3.csv)
- [第10章图10-21(a)铸铁六分支源图候选点](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-21_a_铸铁六分支源图候选点_v1.csv)
- [第10章图10-21(d)渗碳钢9个稀疏候选点一致性审计](07-Mechanical-Knowledge/06-进度/第10章图10-21(d)渗碳钢稀疏候选数据独立一致性审计_v1.md)

## 4. 初始技术环境

已知环境：Windows、SolidWorks 2023、CAXA、Git/GitHub；Python环境和各软件自动化接口须逐项检测，不将“已安装”误认为“已集成”或“已验证”。

## 5. 工程原则

1. 以任务书、适用标准和可核验资料为依据。
2. 公式、材料数据和设计结论保留来源、版本、页码和适用条件。
3. 计算显式处理单位、边界条件、假设和误差。
4. CAD模型与工程图必须与批准的参数和计算记录一致。
5. 通过单元测试、教材例题、独立复算和项目验证逐级证明可靠性。
6. 安全关键设计及正式工程发布必须由具备资质的工程人员审核批准。
7. 将项目经验沉淀为可复用知识、计算模块和自动化技能。

## 6. 历史验证样例与后续项目

A6组二级展开式直齿圆柱齿轮减速器仅作为历史课程设计与计算回归样例保留，不是当前长期建设目标。后续端到端验证优先选择轴类零件、机构、工装夹具、自动化设备及其他非减速器机械工程任务。

- [第10章图10-21(e)六分支中心线追踪 v1（75点，估读）](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-21_e_六分支中心线追踪_v1_估读.csv)
- [第10章图10-21(e)双硬度轴标定方法 v1](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-21_e_六分支中心线追踪方法与双轴标定_v1.json)
- [第10章图10-21(e)六分支中心线追踪审计 v1](07-Mechanical-Knowledge/06-进度/第10章图10-21(e)六分支中心线追踪审计_v1.md)

- [第10章图10-20(d)六分支中心线追踪 v1（51点，估读）](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-20_d_六分支中心线追踪_v1_估读.csv)
- [第10章图10-20(d)双硬度轴标定方法 v1](07-Mechanical-Knowledge/03-公式数据库/齿轮图10-20_d_六分支中心线追踪方法与双轴标定_v1.json)
- [第10章图10-20(d)六分支中心线追踪审计 v1](07-Mechanical-Knowledge/06-进度/第10章图10-20(d)六分支中心线追踪审计_v1.md)
