# 通用工程项目归档规范（P2）

ChatGPT Work 与 Codex 共用同一结构、命名规则和初始化命令。本规范适用于轴、螺栓连接、支架、法兰、夹具、传动装置、装配机构等任意机械设计；不预设某一产品的尺寸、载荷、材料或计算流程。初始化只建立空工作区，不能代表设计、验算、绘图或验收完成。

## 1. 创建与标识

在仓库源代码环境的 `03-Python` 目录运行（无需 CAD）：

```powershell
$env:PYTHONPATH = 'src'
python -m mechcalc.init_project --id P001 --name '项目名称' --design-type other
```

默认目标为仓库 `08-Projects/<项目编号>-<项目名称>/`。项目编号由使用者分配并保持唯一；命令禁止覆盖已经存在的同名目录（含仅大小写不同），拒绝两项中的 Windows 非法字符 `< > : " / \ | ? *`、控制字符、保留设备名（CON、PRN、AUX、NUL、COM1–9、LPT1–9，含扩展名及大小写变体）、末尾的点和空格；允许中文。项目根目录、所有初始子目录和文件的绝对路径均须不超过200个UTF-16代码单位；后续新增文件也应遵守。创建前预读并校验模板，创建期间失败时保留现场、报告路径，不自动删除或覆盖。已存在的历史项目不自动迁移。

`project.json` 记录项目 ID、名称、设计类型、UTC创建时间、工作版本（初始R00）、状态（初始未完成）、验算状态（初始未验证）、负责人、审核者、需求来源、交付清单与文件索引。空字段由真实任务资料填写，不猜测。`design_type` 直接采用 `mechcalc.drawing_verification_config.DESIGN_PROFILES` 的键，初始化代码引用同一配置，不维护第二份类型列表；`other` 用于当前矩阵未覆盖的通用设计，如螺栓连接、支架等，**可创建并归档，但目前无法通过 P1 校验**，不得为取得通过而改填不真实的类型。若真实设计类型发生变化，须同步更新 `project.json` 和根目录 `checklist.json`，保留变更依据。

## 2. 唯一目录结构

```text
08-Projects/<项目编号>-<项目名称>/
├── project.json
├── checklist.json            # 唯一填写用 P1 清单，固定在项目根目录
├── 01-Inputs/                # 原始需求、输入数据、约束、来源、项目概述
│   └── project-brief.md      # 复用已有 PROJECT-TEMPLATE.md
├── 02-Calculations/          # 计算书、参数、选型依据
├── 03-Verification/          # P0 验算输入及输出报告
├── 04-Models/                # 原生模型、装配体、隔离测试副本
├── 05-Drawings/              # 原生工程图、交换文件及PDF
├── 06-BOM/                   # 零部件明细、模型导出记录
├── 07-Inspection/            # 校验输出及证据，绝不另放填写用 checklist.json
│   └── evidence/             # 独立截图、读回记录及日志
├── 08-Delivery/              # 经批准的最终交付版本或交付清单
└── 09-Lessons-Learned/
    └── lessons-learned.md    # 日期、现象、根因、修复、检查关口、通用场景
```

目录由初始化命令实际创建。Git不跟踪空目录，这是正常状态；初始空目录无需提交占位结果、空报告或伪造证据。复用已有项目概述模板填写需求/风险/设计决策，并引用真实归档文件；计算数值与验算结论只在对应原始记录中维护，不在概述中重复抄写。

命名规则：项目编号与名称固定；优先使用清晰的 `<对象ID>-<用途>-<版本>.<扩展名>`，例如输入、计算、模型和工程图均用相同的对象ID与工作版本关联，不覆盖已交付的旧版本。`project.json`、`checklist.json` 为固定名称；其余建议采用 `verification-input.json`、`verification-report.json`、`drawing-verification-report.json` 等用途命名。归档链接以项目根目录为基准使用相对路径（JSON中使用 `/`）；不得记录只有某一入口才能访问的专属位置。交付修订后重新验算和核对，并保存相应版本的输出。

## 3. P0 / P1 衔接

P0 输入按现有 `03-Python/schemas/design-verification.schema.json`，通过 `mechcalc.verify` 产生原始报告，输入、报告保存在 `03-Verification/`；不改写报告格式或凭空生成验算结果。初始化不创建空的 P0 报告，未计算前即为未完成。

根目录 `checklist.json` 直接读取 `10-Documentation/templates/drawing-verification-checklist.json` 并填入项目编号和设计类型，其余检查字段不预填通过。根据 P1 路径门禁，模型、图纸、BOM、测试副本和证据均须位于清单所在项目目录内；相对路径例如 `04-Models/<文件>`、`07-Inspection/evidence/<文件>`。`07-Inspection/` 只存校验输出与 `evidence/` 目录，**填写用清单始终是项目根目录的 `checklist.json`**。证据逐项独立，不重复引用同一 SHA-256，符合原 P1 规范。

例如在 `03-Python` 中将 `$project` 设为实际项目绝对路径后：

```powershell
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
python -m mechcalc.verify "$project/03-Verification/verification-input.json" --output "$project/03-Verification/verification-report.json"
python -m mechcalc.verify_drawing "$project/checklist.json" "$project/03-Verification/verification-report.json" | Set-Content -Encoding utf8 "$project/07-Inspection/drawing-verification-report.json"
$LASTEXITCODE
```

空项目或缺失 P0 报告时，P1 应输出“未完成”且退出码非0。完整记录的说明仍为“仅表示检查记录齐全,不代表设计正确”。交付前须由设计者依据工程质量门及用户审核真实成果，不能用初始化成功或目录存在替代验收。

## 4. 二进制文件体积与追溯原则

仓库仅提交最终交付版本的二进制文件；中间模型、试验副本、缓存、重复导出及过大文件不入库。过大与否按实际仓库限制及任务体积判断，不自动上传。对留在项目本地的中间副本及过大成果，在 `project.json` 的 `artifact_index` 登记相对路径、SHA-256、类型/用途、版本、是否入库；保持原文件可追溯，必要时由用户批准单独存储。SHA-256应按实际文件原始字节计算（如 PowerShell `Get-FileHash -Algorithm SHA256`），不能填假哈希。最终交付文件也建议登记；不能以路径/哈希代替 P1 要求的实际证据，文件须在核验时位于项目内部。严禁盲目 `git add -A`，提交前明确检查已暂存文件体积及范围；本命令不更改.gitignore、不提交任何二进制、不删除中间文件。

## 5. 经验记录与验收状态

使用 `09-Lessons-Learned/lessons-learned.md` 记录实际发生的缺陷及复验结果：日期、现象、根因、修复、本应拦住它的检查关口、可推广的通用场景。未知根因标记待核验，不能将某例参数当通用知识；若需补充计算引擎或CAD能力，应独立提出面向通用场景的变更并验收。

2026-12-21：Windows Python 3.12 语法检查、JSON解析及601项全量单元测试通过（新增10项初始化及联通测试）。空项目调用P1返回未完成，项目内合法证据放行路径/格式检查但仍不构成验收通过。共享实现及软件联通测试有证据；CAD真机、完整项目交付和双入口独立端到端验收仍未验证。P2 只负责项目归档，不拓展 P0/P1 的已知适用范围或修改计算/CAD接口，待用户验收。

### P1.1 截图取证建议

截图只截 SolidWorks 窗口（保留模型文件名、特征树、实体文件夹或测量读数及必要上下文），不要截整个桌面；优先清晰的 PNG，控制单张体积，建议约 1 MB 以内，清晰度不足时允许超出，不压缩至尺寸不可辨。不同检查项使用实地独立截图，不得重复引用、改名或二次编码同一截图；历史证据原样保留。仅 model_only 单零件可用正式零件对象清单代替 BOM，其他仍用 BOM。所有模型须登记并由校验器复算 SHA-256，缺文件不得放行。SolidWorks 的 `~$*` 临时锁定文件任何情况下不得提交，Python `*.egg-info/` 亦不提交。
