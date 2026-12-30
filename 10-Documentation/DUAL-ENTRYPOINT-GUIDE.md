> 备选后置，当前不执行、不作验收条件

# 双入口 AI 机械工程师启动与使用指南

本指南按“照着点、照着说”编写。目标是 ChatGPT Work 和 Codex 都能独立完成设计、计算、建模和出图，而不是一个做设计、另一个只转述。

## 一、先认识两个入口

- **ChatGPT Work**：从 ChatGPT Windows 桌面版进入 ChatGPT/Work；可以在获得授权后处理本机文件和桌面软件。它不会因为 Codex 装了 Skill 就自动获得该 Skill。
- **Codex**：在 Codex 中打开同一份本地仓库；会自动读取仓库根目录的 `AGENTS.md`，适合直接修改代码、运行测试和调用工具。
- **共同工具层**：`03-Python` 的 `mechcalc`、`04-MCP` 的工具连接说明、`01-SolidWorks` / `02-CAD-CAXA` 的模板和脚本。两入口必须调用同一套实现，不能复制出两套计算公式。

## 二、ChatGPT Work：Windows 桌面版启动

1. 打开 **ChatGPT Windows 桌面版**，登录平时使用的账号。
2. 从左侧/顶部模式入口选择 **ChatGPT**；如果界面有 Chat 和 Work 分开的选项，选择 **Work**。
3. 在 Work 新任务中，使用打开文件夹/本地文件的入口，选择你的仓库本地克隆根目录（就是里面能看到 `PROJECT-ROADMAP.md`、`README.md`、`03-Python` 的那一层）。
4. 按提示授权访问该文件夹。不要只上传单个 README；要让 Work 能访问同一仓库目录及其子目录。
5. 在第一条任务指令中粘贴：
   ```text
   这是 Mechanical-Engineering-AI 双入口工程师任务。先读取仓库根目录 AGENTS.md，再按它的开工顺序读取 PROJECT-ROADMAP.md、README.md、07-Mechanical-Knowledge 最新进度和最近20条提交。你是独立机械工程师，不是传话前台。计算必须调用03-Python/mechcalc；CAD任务必须尝试调用本机已连接的MCP工具并完成模型/图纸回读。先报告当前可访问的本地文件、Python环境、MCP工具清单和SolidWorks版本，再执行任务。
   ```
6. 要让 Work 真正画图，还要让它能访问本机 CAD 执行环境：保持桌面版运行、电脑在线，并在需要时允许访问 SolidWorks/CAXA/AutoCAD。只授权当前任务需要的文件夹和应用。

**重要：**如果 Work 当前任务实际运行在纯云端，不能默认它能访问本机文件夹、Windows COM 或本地 stdio MCP。需要使用 Work Local，或在支持的设置中启用本地计算机访问；进入任务后用 `/mcp` 查看服务器/工具是否可见。若本地 MCP 不可见，先不要声称能驱动 SolidWorks，切换到本地执行模式或规划受控远程 MCP。

## 三、Codex：打开同一仓库

1. 打开 Codex 桌面端/IDE。
2. 选择 **Open folder / 打开文件夹**。
3. 选择与 ChatGPT Work 完全相同的本地仓库根目录。
4. Codex 会自动读取根目录 `AGENTS.md`。新任务仍建议发送：
   ```text
   按仓库根目录 AGENTS.md 执行。先核对路线图、README、最新知识库进度、最近20条提交和git status；计算调用03-Python/mechcalc；CAD使用共同MCP服务和仓库参数契约。不要只给方案，要独立执行并回读验证。
   ```
5. 用 Codex 的终端执行 Python 测试；用 `codex mcp list` 检查 Codex 侧的 MCP 连接状态。

## 四、两入口共用计算引擎

在两个入口里都遵循同一操作：
1. 打开仓库根目录下的 `03-Python/README.md`，先查已有函数和限制。
2. 在本机仓库执行：
   ```powershell
   Set-Location .\03-Python
   python -m pip install -e .
   python -m unittest discover -s tests/unit -v
   ```
3. 设计计算时从 `mechcalc` 调用现有模块，不要在聊天里手抄公式替代引擎。调用前核对函数输入单位、来源和适用条件。
4. 结果要保存输入参数、完整结果对象、公式/来源标识、软件版本和运行日志到项目目录。

## 五、两入口共用 SolidWorks / CAXA / AutoCAD 工具

### SolidWorks
- 本仓库已有五段阶梯轴 JSON 契约和 Python 参数桥接/实验性宏生成器，但当前仓库记录仍明确：尚未完成 SolidWorks 2023 真机创建、保存重开、测量和自动工程图闭环。
- 外部试点仓库 `wzyn20051216/solidworks-automation-skill` 已克隆到 `D:\AI-Projects\External-Pilots\solidworks-automation-skill`，Codex 侧 Skill 安装位置为 `C:\Users\Lenovo\.codex\skills\solidworks-automation`。本次安装使用 `--no-install-deps --no-register-mcp`：**文件已装入 Codex Skill 目录，但 Python 依赖未安装，MCP 尚未注册**。
- 要使 Work 和 Codex 都调用它，应让两个入口连接同一个本地 MCP Server。ChatGPT Windows 桌面版可在 Settings → MCP servers → Add server 添加本地 STDIO server；Codex 可用 `codex mcp add`，桌面 ChatGPT 与 Codex 在同一 Codex host 上共享 MCP 配置。建议只选一种配置入口，不要重复添加同名服务。
- 由于依赖尚未安装，当前不要启动 server。后续经确认后，在试点仓库建立独立虚拟环境并安装 `requirements.txt` 与 `mcp-server/requirements.txt`，再配置 server。MCP server 的启动解释器必须指向该试点仓库自己的 `.venv\Scripts\python.exe`，避免污染全局 Python。
- MCP 连接建立后，两个入口都按同样步骤：先 `sw_search_tools` 搜索需要的操作，再 `sw_describe_tool` 读取完整 Schema/副作用等级，最后通过 `sw_call_tool` 调用。执行写操作前遵守审批提示。不要假设工具名或参数，必须先发现和读取 Schema。

### AutoCAD
- 外部试点包含 `subskills/autocad-automation` 和相关脚本/工具；如果 MCP Server 成功注册，两个入口都从共同 MCP 工具发现流程调用。
- AutoCAD 2023 仍需本机真机兼容性测试；仓库存在子技能不代表 AutoCAD 2023 已验收。

### CAXA CAD
- 当前外部试点树中没有独立 CAXA CAD 子技能；本仓库 `02-CAD-CAXA` 也尚未有已验证的自动化适配器。
- 不得把 AutoCAD/DXF 能力说成 CAXA 原生能力。CAXA 需要单独调研 COM/API/命令脚本/中间格式和真机回读验收。
- 在 CAXA 适配器完成前，两入口可共同生成/检查中性 DXF 的方案，但必须标记为中性格式过渡，不等于 CAXA 原生工程图闭环。

## 六、成果存放位置

每个项目都在 `08-Projects/<项目编号或名称>/` 下建立目录，至少保存：
- `requirements.md`：需求和约束；
- `design-input.json`：参数和单位；
- `calculations/`：计算输入、输出、来源和日志；
- `models/`：SLDPRT、SLDASM、STEP 等；
- `drawings/`：SLDDRW、DWG、DXF、PDF 等；
- `bom.csv`、`design-report.md`、`verification-report.md`；
- `evidence/`：截图、回读数据、测试日志、版本信息。

同一项目由两个入口交替工作时，先 pull/sync 并检查 Git 状态；不得让两边同时改同一文件或覆盖对方未提交成果。

## 七、五段阶梯轴双入口金样验收

两入口各自从干净任务开始，使用同一份 `01-SolidWorks/examples/stepped-shaft-5-step.json`：
- 五段：Ø25×30、Ø30×35、Ø40×50、Ø30×35、Ø25×30 mm；
- 总长180 mm，最大直径40 mm；
- 不含倒角/圆角时理论体积141764.368493 mm³；
- 两边分别生成原生 SLDPRT、SLDDRW，并保存独立执行日志；
- 保存、关闭、重新打开，再读回实体数、总长、各段直径/长度、体积、工程图视图与尺寸；
- 两份模型/图纸的几何与标注结果在声明公差内一致；
- 任何倒角/圆角等新增特征必须在输入 JSON 与体积基准中同步体现。

目前这项验收**尚未执行**，因此两入口能力状态不能标为“对等完成”。

## 八、当前状态一眼看懂

| 能力 | ChatGPT Work | Codex | 结论 |
|---|---|---|---|
| 读取普通仓库文档 | 打开/授权文件夹后可读；新任务需明确要求读 AGENTS | 打开仓库后自动读 AGENTS | 入口方式不同，内容共用 |
| 计算引擎 | 本地运行/调用同一 `mechcalc`，需验证当前 Work 执行环境 | 本地运行/调用同一 `mechcalc` | 共享实现，需双端实测 |
| Codex Skill 自动发现 | 不会自动扫描 `.codex/skills` | 会扫描 `.codex/skills` | Codex 专属；Work 等价方式为读取共享文档并调用共享 MCP |
| SolidWorks MCP | 桌面本地 MCP 可配置；当前未注册 | 可配置；当前未注册 | 尚未接通 |
| SolidWorks 2023 真机建模/出图 | 未验收 | 未验收 | 未完成 |
| AutoCAD 2023 | 外部子技能可供共同 MCP 调用，未真机验收 | 同左 | 未完成 |
| CAXA CAD | 无已验证适配器 | 无已验证适配器 | 未完成 |

## 九、参考官方操作说明

- ChatGPT Work 桌面端本地文件夹与本机任务：OpenAI Help Center「Agentic tools in ChatGPT」。
- ChatGPT 桌面端 MCP 配置及与 Codex 的共享配置：OpenAI「Model Context Protocol」。
- Windows/macOS 桌面应用控制：OpenAI「Computer Use」。
