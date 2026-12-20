# 04-MCP — 两个入口共用的工具连接层

本目录是 ChatGPT Work 与 Codex 的共同 MCP 接入规范和工具目录。MCP 服务实现可以来自本仓库或经审查的外部试点；工程规则和工具 Schema 不得只写在客户端配置中。

## 当前状态（2026-12-20）

- 本仓库目录尚无自有 MCP Server 实现（此前只有占位文件）。
- 外部试点：`wzyn20051216/solidworks-automation-skill`，固定审查版本 `07704974cbff9ce2714df031b9f19054a069ebea`。
- 本机已克隆到 `D:\AI-Projects\External-Pilots\solidworks-automation-skill`，Codex Skill 已安装到 `C:\Users\Lenovo\.codex\skills\solidworks-automation`。
- 安装时使用 `--no-install-deps --no-register-mcp`：因此依赖未安装，MCP 尚未注册，不能声称 Work 或 Codex 已能调用 SolidWorks。
- 外部 Skill 的 `SKILL.md` / `agents/openai.yaml` 由 Codex Skill 发现机制使用；ChatGPT Work 的等价入口是读取本仓库 `AGENTS.md` 和 `10-Documentation/DUAL-ENTRYPOINT-GUIDE.md`，然后调用同一 MCP Server。
- ChatGPT 桌面端与 Codex 在同一 Codex host 上支持共享 MCP 配置；但 Work 云端任务对本机 stdio MCP 的可达性需逐任务验证。

## 共用调用协议

1. 连接同一个本地 SolidWorks MCP Server。
2. 使用 `sw_search_tools` 搜索工具，不假定所有原生工具都直接暴露。
3. 使用 `sw_describe_tool` 获取目标工具的完整 Schema、副作用级别和审批要求。
4. 使用 `sw_call_tool` 传入经校验的参数执行。
5. 读取 artifact / evidence，并重新打开 CAD 文件进行独立回读。工具返回 success 不是任务验收通过。

## 两个客户端配置

### ChatGPT Windows 桌面端 / Work
在 ChatGPT 桌面端 Settings → MCP servers → Add server 中添加本地 STDIO 服务，配置解释器为外部试点仓库的专用虚拟环境 Python，参数指向：
`D:\AI-Projects\External-Pilots\solidworks-automation-skill\mcp-server\server.py`。
当前专用虚拟环境和依赖尚未安装，因此先不要填写并启动正式服务。安装依赖后再按桌面端界面所需字段配置。保存后 Restart，在 Work 任务输入 `/mcp` 检查工具可见性。

### Codex
可通过 `codex mcp add solidworks -- <专用python.exe> <server.py路径>` 添加；也可在 ChatGPT 桌面端 MCP 设置中添加后，在同一 Codex host 验证共享。不要两边各自重复注册同名服务。用 `codex mcp list` 检查。

## 必须保持的安全边界

- 先读工具 Schema 与副作用等级；写入/导出/删除类工具按审批要求执行。
- 不将同一用户会话的审批账本误当成恶意进程隔离边界。
- 不把未经 SolidWorks 2023 真机验证的功能标为 verified。
- 外部试点的 AutoCAD 子技能不代表 CAXA CAD 支持；CAXA 需独立适配。
- 不把 Work 云端 MCP 访问能力建立在假设上；必须现场检查连接状态。

## 下一阶段工作

- [ ] 在外部试点专用 venv 中安装依赖并执行只读自检。
- [ ] 将同一 MCP Server 注册到 ChatGPT 桌面端/Codex 共享 host，分别验证工具可见。
- [ ] 在 SolidWorks 2023 上验证连接、单零件建模、保存重开和尺寸/体积回读。
- [ ] Work 与 Codex 各自独立完成五段阶梯轴建模及工程图，比较结果。
- [ ] 研究 CAXA CAD 的独立 MCP/API/脚本适配。
