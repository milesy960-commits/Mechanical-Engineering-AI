# 05-Codex-Skills — Codex 入口适配层（非能力本体）

本目录名称沿用历史约定，但从现在起它只保存 Codex 的发现元数据、薄封装和 Codex 特有启动说明。**不得把唯一的机械工程规则、计算公式、CAD 模板、Schema、工作流或验收标准只放在这里。**

## 双入口原则

- Codex 自动读取仓库根目录 `AGENTS.md`，并可发现其用户级 `~/.codex/skills/` 技能。
- ChatGPT Work 不会自动扫描 Codex 的 Skill 目录。Work 的等价用法是打开同一个仓库文件夹，明确读取 `AGENTS.md` 与 `10-Documentation/DUAL-ENTRYPOINT-GUIDE.md`，并通过同一 MCP Server 调用 CAD 工具。
- 工程逻辑必须在 `03-Python`、`01-SolidWorks`、`02-CAD-CAXA`、`04-MCP`、`06-AI-Agents` 的普通文档/代码/Schema 中维护。

## 当前 Codex 专属资产登记

| 资产 | 所在位置/性质 | Codex 能力 | ChatGPT Work 等价方式 | 处理状态 |
|---|---|---|---|---|
| Codex Skill 自动发现目录 | `C:\Users\Lenovo\.codex\skills\solidworks-automation` | 自动发现 Skill 目录与 SKILL.md | Work 不扫描该路径；读取仓库 AGENTS/双入口指南并调用共享 MCP | 保留；等价流程已文档化 |
| 外部 Skill 主/子技能说明 | 外部仓库 `SKILL.md`、`subskills/*/SKILL.md` | Codex Skill 自动发现/注入 | Work 需授权外部试点文件夹后显式读取；通用规则已迁入本仓库 AGENTS/指南，工具执行走共享 MCP | 保留原文件，不复制/删改 |
| Codex Agent 元数据 | 外部仓库 `agents/openai.yaml`、`subskills/solidworks-fillet-chamfer-cnc/agents/openai.yaml`、`subskills/solidworks-threaded-holes/agents/openai.yaml` | 提供显示名、默认提示词、隐式调用元数据 | Work 由 AGENTS.md、双入口指南与任务开场指令提供相同工程约束 | Codex 专属元数据，不需也不能强制 Work 读取 |
| `codex mcp list/add` | Codex CLI | 查询/添加 Codex MCP | ChatGPT 桌面端 Settings → MCP servers；同一 Codex host 支持共享配置 | 两种入口分别说明 |
| 外部 MCP Server 与 Python 脚本 | 外部试点仓库 `mcp-server/`、`scripts/` | Codex 通过 MCP/Skill 调用 | Work 本地任务连接同一 MCP Server；云端任务需核验可达性 | 实现可共享，当前未安装依赖/未注册 |
| Codex 用户配置文件 | \`C:\Users\Lenovo\.codex\config.toml\` 与 \`C:\Users\Lenovo\.codex\skills\` | 保存 Codex MCP 配置与用户级 Skill | ChatGPT 桌面端 Settings → MCP servers 可配置同一 Codex host 的共享 MCP；Work 不自动读取用户级 Skill | 不复制用户私有配置，不依赖其存工程规则 |

## Codex 专属资产完整清单（当前已检查的外部试点）

1. `C:\\Users\\Lenovo\\.codex\\skills\\solidworks-automation`：Codex 用户级 Skill 自动发现路径；Work 不扫描此目录。Work 等价方式：读取仓库 AGENTS/双入口指南，并连接共享 MCP。
2. 外部试点 `SKILL.md` 和 `subskills/*/SKILL.md`：由 Codex Skill 加载；Work 可在授权外部仓库文件夹后显式读取，但常用通用流程已写入本仓库普通文档。
3. `agents/openai.yaml` 及两个子技能的 `agents/openai.yaml`：Codex Agent 显示/默认提示/隐式调用元数据；Work 以 AGENTS.md 和开场指令等价。
4. \`C:\Users\Lenovo\.codex\config.toml\`：Codex MCP/其他客户端设置文件；ChatGPT 桌面端可在 Settings → MCP servers 管理同一 Codex host 的共享 MCP，不应把其他 Codex-only 配置当成 Work 指令。
5. `codex mcp list` / `codex mcp add`：Codex CLI 专用管理命令；Work 等价操作为桌面端 Settings → MCP servers 与消息框中的 `/mcp` 检查。
6. `mcp-server/server.py`、`mcp-server/*` 与 `scripts/*`：不是 Codex 专属；这是共享本地工具实现，两个入口都应通过同一个 MCP Server/本地执行环境调用。

## 外部试点锁定信息

- 仓库：`wzyn20051216/solidworks-automation-skill`
- 固定提交：`07704974cbff9ce2714df031b9f19054a069ebea`
- 用户克隆路径：`D:\AI-Projects\External-Pilots\solidworks-automation-skill`
- Codex 安装路径：`C:\Users\Lenovo\.codex\skills\solidworks-automation`
- 安装状态：Skill 文件安装成功；Python 依赖未安装；MCP 未注册（安装命令显式使用 `--no-install-deps --no-register-mcp`）。
- 该版本含 SolidWorks 工具、SolidWorks 工程图子技能、AutoCAD 子技能及多种 MCP/脚本能力；未发现 CAXA CAD 专用子技能。
- 版本风险：外部项目文档把原生 SolidWorks 2026 作为当前支持/验收目标；用户设备是 SolidWorks 2023。不得假设兼容，先做 2023 真机能力探测。
- 不删除、不移动、不覆盖上述两份现有克隆或任何 Codex 用户配置。

## 完成定义

本目录中的 Skill 只能算入口包装。每项能力只有在 ChatGPT Work 与 Codex 都能发现同一共享实现、独立调用同一工具、生成并回读一致的真实工程结果后，才可标记为双入口完成。
