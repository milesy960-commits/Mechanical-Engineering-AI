# 外部 CAD 自动化仓库分阶段试点登记

更新：2026-12-20（云端公开资料复核补充）  
主仓库：`milesy960-commits/Mechanical-Engineering-AI`  
原则：ChatGPT Work 与 Codex 是两个独立、能力对等的工程师入口；同一共享实现、同一 MCP、同一金样，必须分别独立完成验收。仅 Codex 可用不算完成。

## 当前总判定

- 阶段一主试点：已有 Codex Skill 文件与独立 Python 3.12 venv；登记记录显示依赖满足、MCP 协议可发现72个工具，但共享 MCP 尚未注册；SolidWorks 2023 SP5.0 真机兼容性及原生建模/工程图未验收。
- 阶段二 CAXA：外部仓库 v0.3.0 公开声明支持 CAXA CAD 2023+；用户已确认本机 CAXA CAD 为 2023 版；满足该仓库 README 声明的 CAXA 2023+版本门槛，可进入阶段二独立试点，但尚未安装/注册/真机测试。
- AutoCAD：本机 AutoCAD 2023 已安装的历史诊断记录存在；版本版型（完整 AutoCAD 或 LT）及本轮 File IPC 资格未确认。
- 阶段三 OmniSolidWorks：未启动；仅作阶段一失败后的参考备选。
- 双入口五段阶梯轴金样：Work 与 Codex 均未独立完成原生 SLDPRT + SLDDRW 保存、关闭、重开和回读；总体状态 `PARTIAL — ENTRYPOINT PARITY PENDING`。

## 四个外部仓库逐项评估

### 1. 主选：wzyn20051216/solidworks-automation-skill

- 仓库：`https://github.com/wzyn20051216/solidworks-automation-skill`；MIT。
- 已登记固定试点 commit：`07704974cbff9ce2714df031b9f19054a069ebea`。不得以浮动 main 替代固定版本；本次公开 README 检视到 v2.2.0 当前主线，若版本/commit不同必须先核对差异。
- README 依赖：Windows 10/11 x64、Python 3.10+（真机验收建议3.12）、Node.js 20+（安装器/工作台/MCP注册）、Git；原生 SLDPRT/SLDASM/SLDDRW 需要本机许可SolidWorks与COM；工程图PDF复核使用PyMuPDF。MCP入口可直接 `python mcp-server/server.py` 启动。
- 版本适用性：本机SolidWorks 2023 SP5.0；公开最新文档声明原生SolidWorks以2026为支持/验收目标，能力矩阵只承认明确列出的版本；SW2023不在当前主线已验证范围。结论：**保留受限试点，SW2023兼容性待真机验证，不得标兼容**。
- 能力与风险：72个命名工具，默认只展示3个发现入口；覆盖零件、装配、工程图、导出和验证；执行核心默认stdio且全局串行锁。README强调工具成功不等于任务成功。AutoCAD子技能不等于CAXA能力。版本漂移、COM/TLB不匹配、客户端配置差异、自动补依赖、审批信任边界是主要风险。
- 试点步骤：复核固定commit → 独立venv → pip check/只读cad_doctor与类型库探针 → 增量注册共享MCP → Work/Codex分别发现并读取Schema → SW2023五段轴保存重开与工程图回读。
- 双入口：同一Windows本地stdio server由共享Codex host配置启动；Codex执行 `codex mcp list`；Work必须在Work Local本机任务用 `/mcp` 确认。纯云端Work不可默认访问本机stdio。
- 止损：同一SW2023/COM卡点最多2小时；不将SW2026验证证据外推至SW2023；失败则停止并转Omni只读参考。

### 2. 阶段二：phosugar/caxa-mcp

- 仓库：`https://github.com/phosugar/caxa-mcp`；MIT；固定 `v0.3.0` / `d5f6b1438a07ec0662328dd1549c21e54c2c5baf`。
- 依赖：Python >=3.10；公开README支持Windows10/11 x64，CAXA CAD电子图板2023或更高；建议 `uv tool install 'git+https://github.com/phosugar/caxa-mcp.git@v0.3.0'`，或独立venv安装项目依赖。README的工具集包括状态、启动、绘制图元/尺寸、参数化零件、打开/导出、截图等11项。
- 本机适用性：CAXA精确版本待确认。用户已确认版本为CAXA CAD 2023，符合公开声明的最低版本门槛；明天只需读取本机产品信息/可执行文件作实机复核，随后可进入独立试点。
- 架构与风险：主要绘图引擎生成R2010 DXF并通过CAXA进程打开/预览；临时DXF不等于原生EXB。窗口控制要求已登录且未锁屏Windows桌面；路径探测需核对实际 `CDRAFT_M.exe`。不得以DXF能打开宣布原生工程图闭环。
- 试点步骤：确认产品版本/可执行文件 → 固定tag安装隔离环境 → `caxa-mcp --check` / `caxa_status` → 同一阶梯轴绘制 → 导出并由CAXA另存EXB → 关闭重开EXB → 图元/尺寸/图框回读 → 双入口独立重复。
- 双入口：同一Windows主机的同一stdio MCP服务；Codex和Work Local分别发现 `caxa_status` 等工具并调用；纯云端Work不算本机控制。
- 止损：版本不满足即跳过；版本满足但窗口/保存/重开半天无法通过，停止并记录；DXF只作为交换格式备选。

### 3. 条件备选：puran-water/autocad-mcp

- 仓库：`https://github.com/puran-water/autocad-mcp`；MIT；当前公开 `pyproject.toml` 项目版本3.2.0，Python >=3.10；依赖MCP、ezdxf、matplotlib、Pillow、structlog，Windows原生IPC另需pywin32。
- README当前File IPC声明：AutoCAD LT 2024+（Windows）或完整AutoCAD（Windows）；但公开真机资格证据主要为AutoCAD LT 2027，完整AutoCAD现场资格仍有限。ezdxf后端跨平台，但仅为DXF。
- 本机适用性：本机AutoCAD 2023。若为LT 2023，**原生File IPC明确跳过**（低于LT2024）；若为完整AutoCAD 2023，列为**未证实版本/版型，先做临时图只读预检，不得直接生产**。纯DXF生成可作为中性格式能力，但不代表DWG原生验收。
- 主要风险：AutoLISP能力边界、File IPC当前build资格文件、Python必须为Windows原生解释器、活动图纸目标必须明确；自动文档切换/DXF转换有明确限制。
- 试点步骤：先核对产品版型 → 独立uv环境 `uv sync` → `system.status`确认backend=file_ipc → 对一次性副本做变量回读、图层/实体修改、保存、关闭重开 → 检查DWG版本、实体和截图；ezdxf单独标记。
- 双入口：同一Windows MCP服务；Work Local/Codex独立发现八类工具与Schema。若只能用ezdxf，两个入口也只能共同验收DXF。
- 止损：LT2023跳过原生；完整AutoCAD2023若原生资格不明确，最小测试失败即停；不得用LT2027证据宣称2023兼容。

### 4. 条件参考备选：Haruhi764/OmniSolidWorks-Skill

- 仓库：`https://github.com/Haruhi764/OmniSolidWorks-Skill`；MIT；固定参考 `v1.0.1-RC1` / `cdd501e8443f224ec460d21bae7c24cb91defac8`。
- 依赖：Windows x64、Python 3.12+、Windows PowerShell 5.1、已许可SolidWorks；需在新目录安装，不覆盖现有Skill/配置。
- 版本适用性：公开README明确PASS仅SolidWorks 2014 x64 SP0；SW2024未验证，SW2026补丁仅模拟测试待外部复测；**SW2023没有兼容证据，当前不适合直接试用，标记SKIP FOR SW2023 PRODUCTION**。
- 能力与风险：证据驱动的参数化零件、装配、工程图/BOM/重开检查；但面向Codex的Skill而非已证实Work可发现的共享MCP。必须先构建Work等价调用适配层，才能参与双入口公平验收。
- 试点步骤：阶段一主选正式STOP后，先只读审查环境兼容矩阵/安装脚本/第三方许可；若仍决定试点，仅用隔离目录、独立venv、空白零件会话，先跑preflight，再做一个无关键制造参数的测试件。
- 双入口：Codex可发现Skill；Work不能假定能读Codex私有Skill目录。必须将调用契约/通用实现移至仓库共享目录或提供共享MCP，再分别验证。
- 止损：SW2023 preflight拒绝或COM版本不匹配即跳过；不降级、不改注册表、不替换主选。

## 双入口共同完成标准

最终样本固定使用 `01-SolidWorks/examples/stepped-shaft-5-step.json` 与对应Schema。Work、Codex必须独立创建原生模型和工程图，分别保存、关闭、重开并回读几何、体积、工程图视图与尺寸；文件、日志、回读JSON、截图和检查报告归档到 `09-Testing/dual-entry-stepped-shaft/<date>/`。一端失败则总体仍为 `PARTIAL — ENTRYPOINT PARITY PENDING`。

## 本机已有证据（沿用登记，不视为今晚重新执行）

- 2026-12-20 Windows复核：PowerShell 7.7.0、Python3.12.10 x64；SolidWorks 2023 ProductVersion 31.5.0.0052，COM/TLB存在；AutoCAD 2023已安装。SW运行实例握手not_running，旧solidworks2023 MCP返回 `MK_E_UNAVAILABLE (0x800401E3)`。
- 试点独立venv直接依赖满足、pip check无破损；MCP协议工具发现测试72工具/3入口/69个可按名称检索。该证据不是客户端注册，也不是Work/Codex独立发现。
- 用户级配置尚未写入；待应用TOML片段存在本机授权工作区，云端未读取其原始内容。现有服务node_repl、blender、solidworks2023必须保留。
- 本文档及明日步骤不声称今晚执行了任何本机操作。

## 状态术语

- `PASS`：真实目标软件版本、目标入口和原生文件保存重开回读均有证据。
- `PARTIAL`：部分步骤有证据，但缺客户端发现、版本、原生文件或回读证据。
- `SKIP`：明确版本不满足或风险不可接受，不做硬适配。
- `STOP`：触发止损条件，记录证据后转备选。


## 用户确认的本机 CAD 版本补充（2026-12-20）

- CAXA CAD：2023版（用户明确确认）。满足 caxa-mcp v0.3.0 README 的 CAXA CAD 2023+最低版本声明；实际安装路径、产品完整版本和EXB保存重开仍需本机诊断。
- AutoCAD：2023完整版，明确不是LT（用户明确确认）。因此不适用 AutoCAD LT 2024+ 的版本门槛；但 puran-water/autocad-mcp 对 AutoCAD 2023完整版的原生 File IPC 仍需实机验证，不能将“完整版”推导为“已兼容”。
- 这两项是用户确认的环境信息，不是今晚重新读取本机注册信息所得的诊断证据。
