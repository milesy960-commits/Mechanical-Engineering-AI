# T-002 B1 · #22 真机核验

执行提交 829b1064a099b46a10f0e356eee09e909a47187a，Windows 同机，SolidWorks 2023 SP5.0。参见[复现步骤](../../01-SolidWorks/part-schema/README.md)、[启动顺序](cold.log)、[逐项比对](comparison.log)、[新会话记录](reproduction.md)。两个零件均未放行制造。本轮未生成图纸。

|运行目录|原生实体数|包络 mm|段、槽、孔|特征及子特征检查数|错误|
|---|---:|---|---|---:|---:|
|[D002 A](../../08-Projects/D002-API闭环/design-gate/example-15-1/runs/b1-a) · [B](../../08-Projects/D002-API闭环/design-gate/example-15-1/runs/b1-b)|1|402 × 82 × 82|7、2、2|53|0|
|[beta A](../../08-Projects/T002-shaft-beta/runs/b1-a) · [B](../../08-Projects/T002-shaft-beta/runs/b1-b)|1|180 × 44 × 44|4、1、0|34|0|

每次从 part.json 生成 profile.json、features.json。每个目录的 process.log 记录启动前零实例、PID、创建时间与退出。native/run.log 记录保存、关闭、重开、特征检查。native/readback.json 记录原生几何，volume.json 记录独立积分。两次均成功。

## 体积和历史对照

- [已验证容差](../../08-Projects/D002-API闭环/design-gate/example-15-1/model-02-verification.md) 为独立积分体积的 2 ppm。D002 独立积分 1398350.365499466 mm³，最高精度实测约 1398350.499216001 mm³，差 0.133717 mm³，小于 2.796701 mm³。beta 无修边，积分 183771.319101376 mm³，实测 183771.345244592 mm³，与手工基线 183771.319 mm³ 差 0.026245 mm³，小于 0.367543 mm³。
- 试跑中 IMassProperty2 的 beta 读数约 183771.727852228 mm³，超差。相同零件改读 GetMassProperties2 的 maximum 精度，固定用于两轴验收。保留旧接口原值，仅用于历史比较。未调整尺寸或放宽 2 ppm。
- 以旧脚本 [model-02-final-readback.json](../../08-Projects/D002-API闭环/design-gate/example-15-1/model-02-final-readback.json) 为对照。段、槽、孔、修边、实体数、总长、版本、重建状态完全相等。第九项旧接口体积 A 原始差为 0，B 为 −2.3283064365386963×10⁻¹⁰ mm³，即一个双精度浮点步长。按六位小数相同，B 不是逐位相等。六位小数仅用于显示对照，不替代体积验收。
- [契约 30 项](contract.log)、[撤除 14 项](mutations.log)、[计算单测 628 项](unit.log) 通过。[真实入口负例](negative.log) 包括孔重合、重复边、闭环和已有目录，均非零退出，目录快照不变。创建进程的调用位于校验和独占创建目录之后。

独立 Codex 会话恢复中断后完成 README 复现。另四次冷启动全部通过，运行号见 reproduction.md。旧接口 D002 原始体积差为 −4.656612873077393×10⁻¹⁰ mm³。指挥台和路线图由主会话更新。
