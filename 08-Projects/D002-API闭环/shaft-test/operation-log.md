# D002 阶梯轴零件 API 闭环

- 基于 `cad-loop-01` 的 `dab731a` 独立工作树实施。参见[原工作区比对](original-worktree-comparison.md)。
- 建模值取自 JSON 半剖面，并逐点对照同一输入中的分段。另用金样 JSON 对照重开后零件实际几何。轴线已通过圆柱面中心和方向验证为全局 X，左端面中心为原点。实体由 `GetBodies2` 回读，端面来自圆柱面边界相邻平面，体积来自 `CreateMassProperty`。
- `positive-01` 在输入解析阶段失败，Windows PowerShell 5.1 将小数反序列化为 Decimal。增加 Decimal 支持。
- `positive-02` 在编译阶段失败。按本机 2023 interop 把 `Select4` 的选择数据参数改为 `SelectData`。
- [positive-03](positive-03/readback.json) 退出 0，SolidWorks 2023 SP5.0 保存、关闭、重开并读回 1 个实体，总长 180 mm，最大直径 40 mm，体积 141764.36849323945 mm³。第 1 至 5 段直径分别为 25、30、40、30、25 mm，长度分别为 30、35、50、35、30 mm，轴向站点为 0、30、65、115、150、180 mm。
- [negative-01](negative-01/readback.json) 退出 2，换用 [变更副本](changed-segment.json) 后重开回读第 2 段 Ø32×35 mm，体积 145172.99652238435 mm³。原始金样核对报告恰好两项不符，第 2 段直径及总体积。
- 两轮均记录 `AddToDB` 恢复、保存和重开状态、生成模型 SHA-256。两件 SLDPRT 留存于独立工作树的对应运行目录。
- 运行方式见 [一页说明](../../../01-SolidWorks/STEPPED-SHAFT-RUN.md)。Python 完整单元回归 618/618；本阶段未执行工程图和 Work 独立真机。CI 状态待远程运行。

| 验收项 | 状态 |
|---|---|
| shared-implementation | 仓库共享 PowerShell CLI 和 C# COM 实现 |
| codex | 2023 SP5.0 实机保存／关闭／重开，正向通过、反向正确拒绝 |
| chatgpt-work | **PARTIAL — ENTRYPOINT PARITY PENDING**，待独立本机复现 |
| native-app-version | SolidWorks 2023 SP5.0（31.5.0） |
| evidence | 各轮 `run.log`、`readback.json`、本地 SLDPRT |

整体状态 **PARTIAL — ENTRYPOINT PARITY PENDING**。
