# 04-MCP — Codex 使用的工具连接层

本目录是 Codex 的共同 MCP 接入规范和工具目录。MCP 服务实现可以来自本仓库或经审查的外部试点；工程规则和工具 Schema 不得只写在客户端配置中。

## 当前状态（2026-12-20）

- 本仓库目录尚无自有 MCP Server 实现（此前只有占位文件）。
- 外部试点：`wzyn20051216/solidworks-automation-skill`，固定审查版本 `07704974cbff9ce2714df031b9f19054a069ebea`。
- 本机已克隆到 `D:\AI-Projects\External-Pilots\solidworks-automation-skill`，Codex Skill 已安装到 `C:\Users\Lenovo\.codex\skills\solidworks-automation`。
- 安装时使用 `--no-install-deps --no-register-mcp`：因此依赖未安装，MCP 尚未注册，不能声称 Codex 已能调用 SolidWorks。
- 外部技能的发现配置不能代替共享实现。

## 共用调用协议

1. 连接同一个本地 SolidWorks MCP Server。
2. 使用 `sw_search_tools` 搜索工具，不假定所有原生工具都直接暴露。
3. 使用 `sw_describe_tool` 获取目标工具的完整 Schema、副作用级别和审批要求。
4. 使用 `sw_call_tool` 传入经校验的参数执行。
5. 读取 artifact / evidence，并重新打开 CAD 文件进行独立回读。工具返回 success 不是任务验收通过。

## Codex 配置

专用环境就绪后用 `codex mcp add solidworks -- <专用python.exe> <server.py路径>` 注册一次，用 `codex mcp list` 检查并实测工具发现。

## 必须保持的安全边界

- 先读工具 Schema 与副作用等级；写入/导出/删除类工具按审批要求执行。
- 不将同一用户会话的审批账本误当成恶意进程隔离边界。
- 不把未经 SolidWorks 2023 真机验证的功能标为 verified。
- 外部试点的 AutoCAD 子技能不代表 CAXA CAD 支持；CAXA 需独立适配。
- 不把 Codex MCP 访问能力建立在假设上；必须现场检查连接状态。

## 下一阶段工作

- [ ] 在外部试点专用 venv 中安装依赖并执行只读自检。
- [ ] 将同一 MCP Server 注册到 Codex，验证工具可见。
- [ ] 在 SolidWorks 2023 上验证连接、单零件建模、保存重开和尺寸/体积回读。
- [ ] Codex 独立完成五段阶梯轴建模及工程图，比较结果。
- [ ] 研究 CAXA CAD 的独立 MCP/API/脚本适配。
