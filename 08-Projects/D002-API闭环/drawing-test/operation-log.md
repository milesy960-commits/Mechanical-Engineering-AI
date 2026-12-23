# D002 五段阶梯轴工程图运行记录

分支从合并 PR #1 的 `85a8a8e` 建立，工作树位于 D 盘。SolidWorks 2023 SP5.0 使用本机 GB A3 模板，1:1，第一角投影。两版图纸的材料栏均为“未指定”，用途说明为“流程验证，不用于制造”。

| 验收项目 | 原图 | 改径图 |
|---|---|---|
| 直径 mm，从左到右 | 25、30、40、30、25 | 25、32、40、30、25 |
| 总长与左起四段 mm | 180；30、35、50、35 | 180；30、35、50、35 |
| 重开后尺寸 | 10 个，均附着，无悬空，无数值覆盖 | 10 个，均附着，无悬空，无数值覆盖 |
| PDF | [导出文件](original-06/SteppedShaft-original-06.pdf) · [10 个文字框核对](original-06/pdf-verification.json) | [导出文件](changed-01/SteppedShaft-changed-01.pdf) · [10 个文字框核对](changed-01/pdf-verification.json) |
| DWG | [导出文件](original-06/SteppedShaft-original-06.dwg) · [AutoCAD 读数](original-06/dwg-verification.log) | [导出文件](changed-01/SteppedShaft-changed-01.dwg) · [AutoCAD 读数](changed-01/dwg-verification.log) |
| 原生 API | [回读](original-06/readback.json) · [运行日志](original-06/run.log) | [回读](changed-01/readback.json) · [运行日志](changed-01/run.log) |

两个 DWG 均在 AutoCAD 2023 Core Console 打开，包含 10 个 DIMENSION 实体。尺寸定义点核对仅第 2 段直径发生变化。PDF 共 1 张 A3，每个原生尺寸与相应数值文字框一一匹配且互不重叠。原始 SLDPRT 的 SHA-256 与建模阶段一致，生成使用原件或改径件的只读副本。SLDPRT、SLDDRW 留在本机工作树。

版面复核发现，SolidWorks 创建的中心线仅覆盖最左一段，标题栏其余未赋值字段沿用模板。两版可用于本次尺寸关联验证，完整国标版面仍待复核。已用完本次允许的五次原图重跑。

## 原图尝试记录

1. [original-01](original-01/run.log) 编译发现 `MultiplyTransform` 返回 `object`，按 interop 转换成 `IMathPoint`。
2. [original-02](original-02/run.log) 主视图参考校验失败，改为打开本轮模型副本后建图并核对实际引用。
3. [original-03](original-03/run.log) 空组件参数未返回轮廓边，改为取视图可见组件并重建视图。
4. [original-04](original-04/run.log) 第 4、5 段缺少一侧轮廓，增加读取真实圆缘的路径。
5. [original-05](original-05/run.log) 在纵向投影中直接调用直径尺寸得到倍值，改用圆缘的投影高度，并与源圆直径交叉核对。
6. [original-06](original-06/run.log) 保存重开正向通过。随后用同一脚本运行改径图并通过。

Windows 单元回归 618 项通过。共享脚本可复用，Codex 完成原生与导出尺寸验证。ChatGPT Work 独立出图 **PARTIAL — ENTRYPOINT PARITY PENDING**。
