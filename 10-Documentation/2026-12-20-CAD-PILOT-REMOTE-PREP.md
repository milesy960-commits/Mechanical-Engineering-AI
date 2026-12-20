# 2026-12-20 云端预备完成：明日本机执行清单

> 范围：本文件只准备步骤与判定标准。当前会话为 Instant 云端环境，未访问 Windows 本机、未写用户 MCP 配置、未运行 CAD、未安装依赖。所有本机动作须在明天有本机访问能力的 Work/Codex 环境执行。

## 0. 开工前同步与保护

1. 在 `D:\AI-Projects\Mechanical-Engineering-AI` 打开 PowerShell，执行：
   ```powershell
   Set-Location D:\AI-Projects\Mechanical-Engineering-AI
   git status --short --branch
   git fetch origin
   git log -20 --oneline --decorate
   git pull --ff-only
   ```
2. 如果工作区有未提交修改，先记录路径与 diff；不得 stash、覆盖或清理用户修改。若分支不是可快进状态，停止并报告。
3. 依次读取 `AGENTS.md`、`PROJECT-ROADMAP.md`、`README.md`、`10-Documentation/EXTERNAL-CAD-PILOT-REGISTER.md`、`07-Mechanical-Knowledge/06-进度/建库进度-v1.103.md`。
4. 确认本机仍为 Windows 11、Python 3.12.10、SolidWorks 2023 SP5.0（ProductVersion 31.5.0.0052）、AutoCAD 2023。CAXA 精确版本仍待读取，不得沿用历史记录当作本轮实测。
5. 记录开始时间。SW2023/COM 同一故障累计最多 2 小时；到时即停止该路径，保存日志并按登记转备选，不反复重试。

## 1. 独立环境与只读诊断

主试点固定工作树：`C:\Users\Lenovo\.codex\skills\solidworks-automation`（先核对当前目录确实为已登记试点仓库和固定版本；不要自动更新到 main）。

首选复用已验证的专用解释器：
`C:\Users\Lenovo\.codex\skills\solidworks-automation\.venv-py312\Scripts\python.exe`

1. 运行 `python -V`、`git rev-parse HEAD`、`git status --short`。
2. 运行该解释器的 `-m pip check`；分别检查根目录与 `mcp-server\requirements.txt` 的直接依赖。若环境缺包，只在此 venv 安装，不使用全局 pip；保存完整日志。
3. 运行 `scripts\cad_doctor.py` 和 `scripts\sw_capability_probe.py` 的只读模式。不要使用会启动 CAD 的探测选项，不修改注册表。
4. 判定：解释器为 Python 3.10+、依赖满足、COM/类型库诊断完整才进入注册；SW 2023 连接失败要区分 CAD 未运行、COM 注册/权限故障和 API 版本不兼容，不将 doctor 的“已安装”视为建模通过。

## 2. 注册 Work 与 Codex 共用 MCP

### 2.1 写入前备份

1. 读取 `%USERPROFILE%\.codex\config.toml` 当前内容，复制为同目录带时间戳的只读备份。
2. 计算原文件 SHA-256，确认备份哈希一致。
3. 保留既有 `node_repl`、`blender`、`solidworks2023` 配置；只增量新增 `solidworks_automation_pilot`，不覆盖旧服务、不删除条目。
4. 当前登记中存在已生成的 `shared-mcp-registration.pending.toml`，但云端没有该文件的原始字节/内容可核对。明天先读取它并与下方参数逐项比对；不得盲目覆盖现有配置。

### 2.2 目标 MCP 配置参数

使用 MCP Server README 明确的启动入口 `python mcp-server\server.py`。配置应等价于以下 TOML（路径按实际核验结果调整；不要复制不存在的路径）：

```toml
[mcp_servers.solidworks_automation_pilot]
command = 'C:\\Users\\Lenovo\\.codex\\skills\\solidworks-automation\\.venv-py312\\Scripts\\python.exe'
args = ['C:\\Users\\Lenovo\\.codex\\skills\\solidworks-automation\\mcp-server\\server.py']
cwd = 'C:\\Users\\Lenovo\\.codex\\skills\\solidworks-automation'

[mcp_servers.solidworks_automation_pilot.env]
SW_MCP_DISCOVERY = 'search'
SW_MCP_APPROVAL = 'task'
SW_AUTO_INSTALL_DEPENDENCIES = 'off'
SW_API_LOOKUP_AUTO_INSTALL = 'off'
```

说明：
- 此配置是 Codex host 的用户级 TOML 表达目标；先用当前 Codex 版本的 MCP 配置 Schema/CLI 校验字段格式。若 `cwd` 或 env 的 TOML 结构与当前版本不符，采用 `codex mcp add` 的等价配置，不猜字段。
- 默认发现模式只展示三个入口：`sw_search_tools`、`sw_describe_tool`、`sw_call_tool`；72 个底层工具通过发现入口检索。不要期待初始工具列表直接列出全部工具。
- 保持任务级审批边界；禁止设置 `SW_MCP_APPROVAL=off`。自动安装依赖关闭，API 查询自动补装关闭。

### 2.3 双入口独立发现验收

A. Codex 新会话：
1. 执行 `codex mcp list`，确认服务名称、启动状态无错误。
2. 通过 MCP 工具列表确认三个发现入口。
3. 调用 `sw_search_tools` 搜索“connect SolidWorks / create part / drawing / inspect model”，保存结果。
4. 对至少 `solidworks_connect`、零件建模、工程图创建、模型检查各一个工具调用 `sw_describe_tool`，保存完整 Schema 与副作用/审批等级。
5. 不调用写操作，只验证发现与 Schema。

B. ChatGPT Work 本地任务：
1. 在 Windows ChatGPT 桌面版 Work Local/本地计算机任务中打开同一仓库。
2. 新任务首条明确要求读取根目录 `AGENTS.md` 和路线图。
3. 使用 `/mcp` 或工具面板确认同一个 `solidworks_automation_pilot` 服务可见。
4. 独立执行同样的工具搜索和 Schema 读取，导出工具名、Schema 哈希/规范化内容，不能复用 Codex 会话的工具发现结论。
5. 两边服务名、工具入口、工具 Schema 和服务端版本必须一致；任一侧不可见即登记 `PARTIAL — ENTRYPOINT PARITY PENDING`，不得开始宣称双入口闭环。
6. 注意：纯云端 Work 不保证可访问本机 stdio MCP。若 Work 当前任务不是本地执行环境，立即停止本机 CAD 写操作；改用 Work Local 或受控 Windows HTTP MCP 桥接方案，禁止假称已连接。

## 3. SolidWorks 2023 五段阶梯轴真机验收

金样文件：`01-SolidWorks/examples/stepped-shaft-5-step.json`；Schema：`01-SolidWorks/schemas/shaft-cad-parameters-1.0.0.schema.json`。

输入固定为：
- 轴线 X，左端面中心为原点，单位 mm；
- Ø25×30、Ø30×35、Ø40×50、Ø30×35、Ø25×30；
- 分段起点 0/30/65/115/150 mm，终点 30/65/115/150/180 mm；
- 总长 180 mm，最大直径 40 mm；
- 不含倒角/圆角的理论体积 141764.368493 mm³；
- 本金样 geometry-only，未指定材料、热处理、公差、粗糙度、倒角/圆角、键槽及基准。禁止自行补齐并当成制造图。

### 3.1 建模
1. 先由仓库参数桥接生成 payload，执行 JSON Schema 校验和独立解析。
2. 使用已发现的 MCP 工具创建旋转实体；先建立空白零件文档，明确选择 X 轴旋转基准。
3. 草图必须完全约束或提供等价可回读的尺寸/关系；禁止用 Fix 全部几何掩盖设计尺寸。
4. 创建一个 360°旋转凸台；不得附加未在输入中声明的倒角、圆角、键槽等特征。
5. 保存到独立验收目录：`09-Testing/dual-entry-stepped-shaft/2026-12-21/<entrypoint>/model/stepped-shaft.SLDPRT`，并导出 STEP 作为辅助证据。

### 3.2 保存重开与几何回读
1. 关闭本轮创建的文档（不退出用户已有的其他 CAD 文档），重新打开刚保存的 SLDPRT。
2. 回读实体数必须为 1；五段直径/长度与输入完全一致；总长180 mm；最大直径40 mm。
3. 体积与141764.368493 mm³的相对误差目标 ≤0.01%（单位/密度无关的几何体积）；若 API 单位转换误差更大，停止并定位，不可放宽阈值掩盖。
4. 回读包络尺寸应为 X=180、径向包络=40 mm；记录质量属性、特征树、重建错误、文件大小、SHA-256、SolidWorks 主版本/SP。
5. 体积或尺寸不符、实体数不为1、重开失败、模型需修复、草图失约束，均判失败。不得只看工具 success 或截图判通过。

### 3.3 原生工程图
1. 使用已保存并重开的 SLDPRT 创建原生 SLDDRW；使用已确认的工程图模板/图纸幅面，不得虚构模板路径。
2. 生成主视图（轴线方向）、端视图；若需要表达台阶结构可加等轴测视图。视图必须关联模型，不得画独立线稿代替。
3. 标注总长180、五段长度30/35/50/35/30、直径Ø25/Ø30/Ø40/Ø30/Ø25；检查尺寸不重复、不冲突、尺寸链闭合。
4. 由于材料、公差、粗糙度、倒角、键槽和基准均未给出，标题栏/技术要求明确标“待设计输入/未指定”，不得自造。
5. 保存 SLDDRW，关闭并重开；检查视图链接未断、关键尺寸可回读且与模型一致。
6. 导出 PDF，核对纸张方向/比例、视图完整、标注未裁切、标题栏与明细栏无伪造信息。
7. 检查清单：尺寸链闭合；公差配合没有无依据标注；视图与剖视满足表达；标题栏字段一致；模型与图纸参数一致；无重建错误；文件哈希和证据齐全。

### 3.4 Work 与 Codex 独立重复
- Work 与 Codex 各自从新会话独立完成 3.1–3.3，输出到各自子目录。
- 入口之间不得共享临时模型或执行日志来冒充独立完成。
- 比较参数 JSON、SLDPRT 回读 JSON、体积、包络、SLDDRW关键尺寸和 PDF；结果必须在上列公差内一致。
- 证据包含：原始输入、工具发现/Schema、命令日志、CAD 版本、模型/图纸/STEP/PDF、回读 JSON、截图、SHA-256、检查报告。
- 归档到 `09-Testing/dual-entry-stepped-shaft/2026-12-21/<entrypoint>/`。

## 4. 失败备选与止损

| 失败点 | 立即动作 | 备选/止损 |
|---|---|---|
| 依赖安装失败 | 保存 pip/uv 日志、pip check、失败包和构建链 | 不污染全局 Python；在独立 venv 尝试仓库锁定依赖或 wheel；仍失败则记录并停 |
| MCP Server 无法启动 | 记录 stderr、Python 路径、cwd、环境变量 | 先执行 README 的直接启动命令验证；不要同时换多个变量 |
| Codex 可见、Work 不可见 | 保存两侧发现结果与配置来源 | Work Local；若仍不可用，受控 Windows HTTP MCP（只接单客户端、串行锁、认证/审批、超时）作为单独架构任务 |
| SW2023 COM/类型库不匹配 | 记录 HRESULT、ProgID、TLB 版本、ProductVersion | 同一故障累计2小时即停止；不把SW2026兼容性补丁强套SW2023 |
| 模型生成失败 | 保存宏/工具输入、FeatureManager、错误状态 | 回退到主仓库实验性 VBA 宏作为诊断路径；仍需真机编译/保存/重开，不能视为已通过 |
| 工程图 API/模板失败 | 保留已通过的零件模型证据 | 先由模型生成基础三视图，再逐项加入尺寸；不得退化成独立DXF冒充SLDDRW |
| 主选 SW Skill 2023 不兼容 | 形成阶段一 PASS/STOP 记录 | 按登记评估 OmniSolidWorks（只读参考先行）；其公开证据只有SW2014实机与SW2026模拟，SW2023无兼容证据 |
| AutoCAD 2023 原生 File IPC 不兼容 | 不启用原生执行 | ezdxf 仅作为DXF中性输出；原生DWG验收另找与2023版本匹配的方案 |
| CAXA 版本/接口不匹配 | 先确认实际产品版本和 EXB 保存能力 | CAXA MCP 若要求2023+且实测版本满足，再独立试点；DXF能打开不等于EXB通过 |

## 5. 外部仓库试点选择摘要（2026-12-20云端文档审查）

- `wzyn20051216/solidworks-automation-skill`：主选。固定工作树须以登记的 commit 为准；公开最新 README v2.2.0要求 Python3.10+、Node20+，SolidWorks原生目标为2026，不能把SW2026真机验证套到本机SW2023。保留试点，但严格先做SW2023真机预检和2小时止损。
- `phosugar/caxa-mcp`：阶段二。v0.3.0、MIT、Python>=3.10，README目标CAXA CAD 2023或更高，默认 `C:\CAXA`/`E:\CAXA` 路径探测；本机CAXA精确版本待明天确认。依赖通过独立 `uv tool` 或 venv 安装。它声称有11个工具，但图纸生成实际以DXF为基础并由CAXA打开；必须验证原生EXB保存重开，不能将DXF成功等同原生验收。
- `puran-water/autocad-mcp`：条件备选。当前主线 v3.2.0，Python>=3.10，Windows原生后端需要pywin32与AutoCAD；README写明AutoCAD LT 2024+（Windows），完整AutoCAD Windows也列为可用路径但当前原生现场资格证据有限，AutoCAD2023版型/版本资格不明。AutoCAD 2023若为LT，原生File IPC跳过；若为完整AutoCAD，先做只读预检和临时图验证，不能预先承诺兼容。ezdxf可跨平台生成DXF，不代表原生DWG。仅在主选AutoCAD子技能小测失败后考虑。
- `Haruhi764/OmniSolidWorks-Skill`：条件参考备选。固定参考v1.0.1-RC1，MIT、Windows x64、Python3.12+、PowerShell5.1；SolidWorks2014 x64 SP0有实机证据，SW2024未验证、SW2026仅模拟测试，SW2023无证据。不得直接用于本机SW2023生产建模；先只读审查代码/兼容矩阵，若要试点必须新目录/独立venv/空白副本，绝不替换主选。

## 6. 结束判定

- 双入口 MCP发现与Schema一致：通过/未通过。
- 双入口五段阶梯轴 SLDPRT保存重开回读：通过/未通过。
- 双入口 SLDDRW保存重开与PDF复核：通过/未通过。
- 双入口结果对比：通过/未通过。
- 任一缺证据，整体保持 `PARTIAL — ENTRYPOINT PARITY PENDING`。


## 6. 双入口能力差距清单（当前证据）

| 能力 | ChatGPT Work 当前缺口 | Codex 当前缺口 | 共同补齐方法 |
|---|---|---|---|
| 仓库规则读取 | 需 Work Local 授权并在每个新任务显式读取 AGENTS.md；纯云端没有本机仓库事实 | 本地打开仓库可自动读取 AGENTS.md，但仍须执行路线图/进度/提交检查 | 仓库 AGENTS/README/路线图作为唯一共享规则源；两边都留读取证据 |
| 本地文件与命令 | 云端任务不具备 D 盘本地文件/PowerShell；必须确认 Work Local | 可访问已打开的本地仓库与终端，但需确认工作区路径、权限与未提交修改 | 同一克隆、同一分支；每次先 git status/fetch/pull；不得覆盖脏工作区 |
| Skill 自动发现 | 不会自动扫描 `.codex/skills` 私有目录 | 能发现 Codex Skill；这是入口特有能力 | 共享能力必须落入仓库普通文件或 MCP；Work通过共享MCP/文档调用，不把Codex Skill算共享能力 |
| MCP 连接 | 纯云端不能保证访问本地stdio；Work Local是否共享Codex host须实测 | 可通过Codex用户级配置连接stdio；当前待正式注册 | 单一共享Windows MCP Server；备份配置后增量注册；两端独立发现相同Schema |
| 工具审批/副作用 | 需验证Work端工具调用的审批与本地桌面权限边界 | 现有配置可有审批策略，但服务端task模式不等同逐工具真人确认 | 保留task审批和服务端参数/目标限制；写操作前明确用户任务授权，不关闭安全门禁 |
| 计算引擎 | 当前云端不能直接调用本机mechcalc；Work Local需实测Python解释器 | 可在本地终端运行mechcalc；尚需与Work输出对照 | 同一03-Python包、同一依赖锁/输入输出Schema；相同基准回归 |
| SolidWorks真机 | 没有本机会话不能COM调用；Work Local需确认MCP与SolidWorks会话 | Skill文件存在但MCP尚未注册；SW2023 COM握手曾失败 | 共用MCP + SW2023五段轴原生保存重开回读；两边分别独立生成 |
| 工程图 | 尚无Work独立SLDDRW/PDF证据 | 尚无Codex独立SLDDRW/PDF证据 | 共用模板/检查器；分别生成、重开、回读尺寸/视图/PDF |
| CAXA/AutoCAD | 尚无Work本机原生文件证据 | 尚无Codex本机原生文件证据 | 各自接入同一服务；CAXA验EXB，AutoCAD验DWG，DXF只作交换格式 |
| 交付归档与自检 | 尚无Work独立证据归档流程实测 | 尚无Codex独立证据归档流程实测 | 同一09-Testing结构、日志/回读JSON/截图/hash/报告；入口标识分目录 |

### 能力对等的验收定义

- 共享代码、知识、Schema、模板与MCP工具属于共同实现，不要求复制两份。
- Work和Codex各自必须独立完成工具发现、参数计算/读取、CAD写操作、保存重开、回读和报告；不得由一端执行、另一端只总结。
- 任何一端受限时，明确记录受限层（云端/本地、MCP发现、工具Schema、CAD版本、COM、原生文件回读），不得把“理论可行”记为PASS。


## 用户补充的 CAD 版本确认（2026-12-20）

- CAXA CAD：2023版，用户明确确认。明天核对安装路径和产品版本信息后，可进入 caxa-mcp v0.3.0 阶段二试点。
- AutoCAD：2023完整版（非LT），用户明确确认。可进入 autocad-mcp 原生 File IPC 的只读预检/临时图小测，不触发 LT 2024+ 跳过规则；仍须实测保存、关闭重开和DWG实体回读。
- 以上是用户确认，不是本机会话实时诊断。