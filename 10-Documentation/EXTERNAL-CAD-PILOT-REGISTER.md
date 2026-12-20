# 外部 CAD 自动化仓库分阶段试点登记

更新：2026-12-20  
主仓库：`milesy960-commits/Mechanical-Engineering-AI`  
原则：ChatGPT Work 与 Codex 是两个独立、能力对等的工程师入口；同一共享实现、同一 MCP、同一金样，必须分别独立完成验收。仅 Codex 可用不算完成。

## 当前总判定

- 阶段一主试点：已克隆并安装 Codex Skill 文件；2026-12-20 本机复核现有独立 Python 3.12 venv 的两份 requirements 均满足，MCP 协议测试通过；共享 MCP 尚未注册，SolidWorks 2023 真机兼容性未通过验收。
- 阶段二 CAXA：版本条件符合项目记录中的 CAXA 2023；仓库版本和依赖已完成只读审查，尚未克隆/安装/注册/真机测试。
- 阶段三两个备选：未启动；严格等待阶段一失败后按条件启动。
- 双入口五段阶梯轴金样：Work 与 Codex 均未独立完成原生 SLDPRT + SLDDRW 保存、关闭、重开和回读；总体状态为 `PARTIAL — ENTRYPOINT PARITY PENDING`。

## 阶段一：主选 SolidWorks

### 仓库与固定版本

- 来源：https://github.com/wzyn20051216/solidworks-automation-skill
- 许可证：MIT。
- 固定试点 commit：`07704974cbff9ce2714df031b9f19054a069ebea`（2026-12-20）。
- 该 commit 的提交说明包含 SW2026 SP1.1 实体回读与 STEP 复测通过；项目本机目标是 SolidWorks 2023，不能把 SW2026 证据当作 SW2023 兼容证据。
- 仓库包括 Root Skill、MCP Server、SolidWorks 工程图子技能、AutoCAD 子技能、安装器、`cad_doctor.py` 与验证脚本。
- 仓库没有 CAXA 专用子技能。

### 已有本机试点记录（来源：本机操作截图及此前登记）

- 克隆目录：`D:\AI-Projects\External-Pilots\solidworks-automation-skill`。
- Codex Skill 目录：`C:\Users\Lenovo\.codex\skills\solidworks-automation`。
- 安装时使用 `--no-install-deps --no-register-mcp`，因此 Skill 文件存在，但 Python 依赖未完成安装，MCP 未注册。
- 本机安装依赖曾在 `kiwisolver` 构建阶段失败，报错要求 Microsoft Visual C++ 14.0+；不得将其误记为安装成功。
- 截图显示该 Skill 目录测试：1956 passed、18 skipped；MCP 定向测试：53 passed。它们是软件测试，不是 SolidWorks 2023 真机建模验收。
- 另一个本地 MCP Server 的 Node 语法检查退出码为 0；这不证明 COM 连接、建模或 Work 可调用。
- 先前 COM 连接故障记录：`0x8002802B` / 自动启动访问拒绝；更换强类型 Interop 31.5 的 CadClient v0.3 后，尚无五段轴保存重开与回读证据。
- 本机 `config.toml` 截图中存在 `mcp_servers.solidworks2023` 配置段，但它指向既有本地 `server.js`，不能据此认定本试点 MCP 已注册。此前 `codex mcp list` 未返回可读条目。

### 安装与共享入口事实

- 根目录 `install.js` 默认会安装依赖并尝试注册 MCP；此前显式跳过了这两步。
- `mcp-server/requirements.txt` 与根目录 `requirements.txt` 必须在该试点自己的虚拟环境内安装，不得污染全局 Python。
- `register_all_ai_mcp.js` 当前列出的客户端为 Codex、Claude Code/Desktop、Cursor、Windsurf；它没有独立的 ChatGPT Work 注册目标。
- 主仓库双入口指南记录：ChatGPT Windows 桌面端与 Codex 在同一 Codex host 上可能共享 MCP 配置；Work 云端任务不保证能访问本机 stdio MCP，必须在 Work 本地执行环境中实际发现工具。不能用“配置文件写入成功”代替 Work 工具发现验收。
- 两入口调用流程统一为先发现工具、读取完整 Schema/副作用，再调用；写操作遵守任务审批，不关闭全部安全门禁。

### 下一步验收门槛（任何一项失败即记录，不无限调试）

1. 独立 venv 中完成两份 requirements 安装，记录解释器版本和安装日志。
2. 只读运行 `cad_doctor`，记录 SolidWorks 实际版本、COM/类型库与后端状态；不自动修改系统注册表或全局策略。
3. MCP 在 Codex 和 ChatGPT Work 本地任务中分别可发现同一服务及相同工具 Schema。
4. 用主仓库金样 `01-SolidWorks/examples/stepped-shaft-5-step.json` 建立原生 SLDPRT：Ø25×30、Ø30×35、Ø40×50、Ø30×35、Ø25×30 mm，总长180 mm；基础体积基准141764.368493 mm³。
5. 保存、关闭、重开，回读实体数、段长、直径、总长、体积、包络；随后生成原生 SLDDRW 并回读视图/关键尺寸。
6. Work 与 Codex 各自独立完成以上步骤。任何单入口成功都不能宣布通过。

**止损规则：**同一 SW2023/COM 卡点累计不超过2小时。到时仍不通过，停止重复调试，登记错误、证据和未完成门槛，转入阶段三备选评估；不在同一接口上耗整天。

## 阶段二：CAXA 版本匹配后试点

### 仓库与版本

- 来源：https://github.com/phosugar/caxa-mcp
- 固定版本：`v0.3.0`，tag commit `d5f6b1438a07ec0662328dd1549c21e54c2c5baf`。
- 许可证：MIT。
- `pyproject.toml` 项目版本0.3.0，Python >=3.10；依赖包含 MCP、ezdxf、Windows pywin32、Pillow。
- README 声明目标为 CAXA CAD 2023，提供11个 MCP 工具，包括状态检查、启动、参数化阶梯轴/法兰/底板、图元与尺寸、打开/导出、截图。
- 项目环境历史记录为 CAXA 电子图板 2023，因此满足进入阶段二的版本门槛；本轮尚未从本机进程/安装路径重新读取版本号。

### 当前状态与下一步

- 已完成远程仓库、MIT 许可、v0.3.0、依赖与工具清单只读审查。
- 尚未克隆、安装、注册或在 CAXA 2023 真机运行。
- 阶段一主选完成阶段性结论后，进入本阶段；在独立 venv 安装并执行 `caxa_status`，再以同一阶梯轴/工程图输入完成 DXF/EXB/DWG/PDF 产物与回读核验。
- Codex 与 Work 必须分别发现并调用同一个本地 CAXA MCP；两入口工具可见性、图纸文件和回读数据分别留证。
- 半天止损：版本、进程控制或图纸保存回读若半天仍无法通过，停止深挖，记录卡点与替代路径。
- DXF 可打开不等于 CAXA 原生 EXB 已验收；最终必须检查 EXB 保存重开。

## 阶段三：仅在前序失败时启用的备选

### AutoCAD 备选

- 来源：https://github.com/puran-water/autocad-mcp
- 许可证：MIT；默认分支 `main`。
- 两种后端：Windows AutoCAD File IPC（要求 AutoCAD LT 2024+ 或完整 AutoCAD）与跨平台 ezdxf headless。
- 原生 DWG 真机任务必须使用 File IPC；ezdxf headless 仅生成/处理 DXF，不等于 AutoCAD 原生 DWG 验收。
- 阶段一 Skill 已包含 AutoCAD 子技能。若其 AutoCAD 小测通过，不再单独评估/安装本仓库；若小测失败且本机 AutoCAD 版本满足条件，再启动此备选。
- 当前 AutoCAD 精确版本及本机 File IPC 验收状态未确认，尚未克隆/安装。

### SolidWorks 备选（参考优先）

- 来源：https://github.com/Haruhi764/OmniSolidWorks-Skill
- 许可证：MIT。
- 参考版本：`v1.0.1-RC1`，tag commit `cdd501e8443f224ec460d21bae7c24cb91defac8`。
- README 声明 SolidWorks 2014 x64 SP0 有真实测试；SW2024 未完成实机验证；SW2026 兼容补丁仅模拟测试、等待实机复测。没有 SW2023 实机兼容证据。
- 按既定指令只作为阶段一 SW2023 失败后的参考/备选；阶段一未失败前不安装、不替换主选，也不覆盖现有 MCP/Skill。

## 双入口证据矩阵

| 试点 | Work 独立调用 | Codex 独立调用 | 原生 CAD 真机产物 | 当前结论 |
|---|---|---|---|---|
| SolidWorks 主选 | 未验收 | 已有 Skill 文件；MCP 未注册，未验收调用 | 未见本试点五段轴 SLDPRT/SLDDRW 保存重开证据 | 进行中，SW2023兼容性未通过 |
| CAXA v0.3.0 | 未验收 | 未安装 | 无本试点 EXB/DWG/PDF | 版本符合，待阶段二 |
| AutoCAD MCP | 未验收 | 未安装；主选内含子技能但未真机验收 | 无本试点 DWG 回读证据 | 条件性备选，未启动 |
| OmniSolidWorks | 未验收 | 未安装 | 无本机SW2023五段轴证据 | 条件性参考备选，未启动 |

## 双入口共同完成标准

最终样本固定使用主仓库五段阶梯轴 JSON 与 Schema。Work、Codex 必须独立创建原生模型和工程图，分别保存、关闭、重开并回读几何、体积、工程图视图与尺寸；文件、日志、回读 JSON、截图和检查报告归档到 `09-Testing/dual-entry-stepped-shaft/<date>/`。一端失败则总体仍为 `PARTIAL — ENTRYPOINT PARITY PENDING`。

## 2026-12-20 Work 本机执行复核

- Windows PowerShell 7.7.0、主机 WBK、Python 3.12.10 x64 可实际运行。真实主仓库路径为 `D:\AI-Projects\Mechanical-Engineering-AI`，本地 HEAD `948695e`，工作区原有 `.gitignore` 未提交修改，未覆盖；试点登记尚未同步到此克隆，因此从 GitHub 读取。已读取本地 AGENTS、ROADMAP、README、v1.103 进度及最近20提交。
- 主仓库 Windows 本地全量单元测试：521/521，0 failures，0.124s；对应本地 HEAD，未修改计算代码。外部试点 HEAD 与固定 commit 完全一致且工作区当时干净。
- 在授权的 C 盘工作区创建新 venv（Python 3.12.10）；两份 requirements 联网安装因本机执行环境到 127.0.0.1 的连接超时而失败，未安装全局包。随后检查已存在的试点专用 `C:\Users\Lenovo\.codex\skills\solidworks-automation\.venv-py312`：10 项直接依赖全部满足版本限制，`pip --python <venv> check` 返回 No broken requirements found，全部相关模块成功导入。故复用现有环境，不宣称新 venv 下载完成。
- cad_doctor 使用该现有独立环境及 `--live-cad`（不执行允许启动 CAD 的 --probe-cad）：SolidWorks 2023 已安装、COM 已注册，AutoCAD 2023 已安装；SolidWorks 可执行文件 ProductVersion 31.5.0.0052，存在 sldworks.tlb/swconst.tlb。运行实例握手返回 not_running；既有 solidworks2023 MCP 单独返回 MK_E_UNAVAILABLE (0x800401E3)。未更改注册表、未启动/关闭软件；doctor 内置目录探针报告 Documents 在当前任务沙箱内不可写。可选 OCP/CalculiX 等未验证，不计作原生建模通过。
- 外部试点的 validate_mcp.py 使用固定版本源代码与现有专用 venv 成功执行：完整模式 72 个工具可见，发现模式 3 个入口、69 个必需工具均可按名称检索及读取 Schema。仅为本机 stdio 协议验证，不是客户端注册或两入口独立验收。
- 共享配置读取成功，当前 MCP 名称为 node_repl、blender、solidworks2023；外部试点尚无独立条目。当前任务授权写入范围在 C 盘指定工作区及临时目录，不包括 D 盘真实克隆或用户级 .codex 配置，故未写入配置、未覆盖既有 MCP。需要在允许该配置写入的本地任务中增量注册，之后双入口独立发现和真机验证。
- 本机日志位置：`C:\Users\Lenovo\Documents\ChatGPT\Mechanical-Engineering-AI\external-cad-pilot-runtime`（dependency-install.log、cad-doctor-existing-venv.json、mcp-protocol-validation.log）。
- 结论：依赖可复用、协议已通；双入口注册和真实 CAD 闭环保留 PARTIAL。未切换阶段二或备选。

## 当前执行边界

本次 Work 本机 PowerShell 与文件读取已验证；实际主仓库和用户级 MCP 配置不在当前任务的授权写入范围内。继续注册需通过允许写入该配置的本地环境完成，不要求用户检查代码。


## 后续本机注册准备（2026-12-20）

- 再次读取本地 AGENTS、路线图、README、v1.103 进度、最近20次提交及 GitHub 最新登记；真实 D 盘克隆仍为 948695e，原有 .gitignore 未提交变更保持不动。
- Windows 任务实际工作目录仍为 `C:\Users\Lenovo\Documents\ChatGPT\Mechanical-Engineering-AI`，当前系统授权写入范围未包含真实 D 盘克隆或用户级 `.codex` 配置。用户明确同意注册和备份，但任务宿主权限未发生变化；不绕过限制。
- 用户级 config.toml 已在当前授权工作区 `external-cad-pilot-runtime` 中完成原文件备份并验证 SHA-256 一致；原配置保持不变，现有 node_repl、blender、solidworks2023 三个服务未被覆盖。已生成并通过 TOML 解析检查的 `shared-mcp-registration.pending.toml`，拟新增独立 `solidworks_automation_pilot`，指向固定试点源码和已验证独立 Python 环境，保留任务审批且禁用自动补装依赖。
- 尚未写入实际 MCP 配置，不将待应用片段算成注册成功；未执行双入口真机验收或产生新 CAD 文件。下一项仍为实际注册并分别从 Work、Codex 独立发现工具。当前为权限阻断，非新增 COM 故障；未启动备选或阶段二。
