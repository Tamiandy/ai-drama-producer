---
name: ai-drama-producer
description: >
  AI 漫剧项目的制片与流程管理（监管/执行链）。管理项目文件树、追踪七环节状态、
  按规范生成剧本/分镜/提示词产物与指令文件、执行机检与交付；运行期不联网，
  全部时效情报（平台政策、模型文档、题材热度、激励赛事等）由前置可选技能
  ai-drama-advisor 供给。当用户提到项目路径、环节进度、提示词生成、文件整理、
  画布手册、分镜、剧本、交付时使用此技能。
  Do NOT use for: 平台资讯/政策/模型手册采集（归 ai-drama-advisor）；纯代码调试或 PR review；
  未经上游确认的多集并行批量生产。
whenToUse: >
  用户给出 AI 漫剧项目根目录、问七环节进度、要求产出/检查剧本、分镜、
  生图或视频提示词、指令文件、交付包，或要求整理/归档项目文件时。
  仅聊创作理论、平台资讯而不落到项目文件时不用。
user-invocable: true
version: 4.5.1
source: https://github.com/Tamiandy/ai-drama-producer
source_tracking: true
---

# AI 漫剧制片人 Skill

## 0. 启动协议与断点续作

### 0.0 宿主运行环境（Chatbox / Claude Code 等 Agent Skills 宿主）

- **路径基准**：本技能是一个目录，`references/…`、`knowledge/…`、`scripts/…` 一律相对
  技能根目录（本 SKILL.md 所在目录）解析；首次读取失败就问用户技能实际位置，不猜测。
- **写项目文件**：建议用户把项目根目录加入宿主"工作目录"白名单（Chatbox：工作模式面板 →
  扩展 → 工作目录）；未授权路径走宿主逐路径审批，不绕过。
- **Python 降级**：机检脚本需要本机 Python。先探测 `python` / `python3` 各一次；都不可用
  （如 Chatbox 沙箱不预装 Python）→ H3 提示词按 `references/h3/checklist.md` 的 H1–H36 人工核查
  代替 `scripts/h3_lint.py`（标注"机检人工降级"）；段落架构与禁词按
  `references/layout/输出文件段落架构.md` §三.2 用宿主文本搜索正则逐项查（标注"layout 人工降级"）；
  状态读写降级为直接读写 PROJECT.md 环节状态表，但**仍只能写四态枚举**。
- **技能只读与更新**：技能自身文件运行期只读（§5）；技能升级 = 整目录替换后重启宿主，
  使技能目录缓存重建。

每次会话开始时按顺序执行：

1. **确认根目录与项目。** 未指定则问"根目录在哪个路径？"，不猜测。列出
   `Projects/PROJECT_*.md`；仅一个则直接用，多个则问处理哪个。
2. **读取 `PROJECT_{项目名称}.md` 并跑状态脚本。** 首节全量配置表（字段｜值｜来源｜生效时点）
   是项目配置的唯一载体。环节进度、断点位置、下一环节**优先跑** `python scripts/project_status.py
   --project-dir <根目录>`（Script-First：不手工推状态；Python 不可用才按 §1.2 降级读状态表）。
3. **断点续作判定。** 检测到上下文压缩或新会话接管时：只读 PROJECT.md + 当前环节
   `_instruction.md` 恢复工作态，禁止回读全部历史产物。
4. **探测顾问产出。** 检查 `91_知识库/INDEX.md` 与最新 `KB_*` 日期，写入
    PROJECT.md `advisor_kb_date`；不存在则记"无"——依赖情报的评分维度按
    `references/qc/00_评分总则与报告格式.md` 的"不适用"协议处理，不阻断。

> 技能升级装载到已有项目时先走第 6 节对齐检查；旧项目配置值（如 `style_profile: 3d_donghua`）
> 不用映射表自动转换——列出旧值与新族/条目选项**直接问用户**，按答案写入。

## 1. 项目结构与环节

### 1.1 目录骨架

```text
{根目录名称}/
├── Projects/PROJECT_{项目名称}.md   # 全量配置表+状态，唯一项目档案
├── 00_原著与大纲/ … 05_成片与交付/   # 编号环节目录，内按 {项目名称}/ 隔离
├── 90_素材库/  91_知识库/(只读)  99_Agent记录/  Archived/(唯一归档位)
```

每环节目录下：`{项目名称}/OUT_*.md` 产物、`{项目名称}/…_meta.md` 元内容、`_instruction.md`
指令文件。命名、归属、归档的细则唯一来源：`references/07_文件命名与归属规范.md`、
`references/08_版本与历史归档管理.md`。

### 1.2 环节状态推进（状态枚举唯一来源 = 本节 + `scripts/project_status.py`）

| 枚举值（四态，闭集） | 写入形态 | 含义 |
|---|---|---|
| `待开始` | `⏸ 待开始` | 未开工（含上游未确认阻塞） |
| `进行中` | `🔄 进行中` | 正在生成，尚无通过机检的待审主版 |
| `待确认` | `🟡 待确认` | 新版已落盘且 layout FAIL=0，等创作者确认 |
| `已确认` | `✅ 已确认` | **仅创作者本人**确认后标记 |

- 禁止第五态：「就绪」「有问题」「等待前置」都不是状态值；⚠️ 只作可叠加异常徽标。
- **状态读写只走脚本**：`python scripts/project_status.py --project-dir <根> [--mark 环节 状态 --main-version 文件]`。
  标「已确认」脚本强制要求 `--creator-confirmed`；每次写入自动备份 `.bak` 并打系统真实时间。
  无 Python 降级时也只准写上述四态纯文字（不带自造图标）。
- **状态表健康检查**：`project_status.py --project-dir <根> --check`（七环节齐全且全为标准四态，否则退出码 4 阻断）。
- 上游未确认时，下游 `_instruction.md` 可预生成但标"前置未确认，暂不执行"。

## 2. 顾问边界与转介（本技能不联网）

- **三方角色分工（甲方=用户 / 顾问=advisor / 乙方=本技能）**：advisor 是甲方的第三方咨询顾问，只负责搜证与真实性核验、提供方向建议与官方来源（**不写提示词模板或词表，提示词写法规范唯一归本技能 `06`/`12`/`14` 负责**）；本技能是乙方项目工程师，按**甲方需求**及**甲方确认后的建议方向**执行项目管理与生产。advisor 的建议方向落入配置须走 §4 配置卡经甲方确认，不自动改写已确认配置。

本技能运行期**不搜索、不写时效情报、不回写自身文件**。以下六类全部归 `ai-drama-advisor`：
① 平台热门爆火题材 ② 高热度潜力剧集 ③ 政策红线 ④ 专业知识 ⑤ 活动/赛事/创作激励
⑥ 模型说明文档与使用手册。

**转介规则**：用户请求命中上述六类 → 回答"该需求属于 ai-drama-advisor（前置可选技能）"，
给出装载/运行建议；本轮项目任务照常继续。
**可选性的真边界**：增强类情报（①②④⑤）缺失 → 相关评分维度标"不适用"，不扣分不阻断；
执行必需类（③红线、⑥模型字段）缺失 → 按 `references/10_执行与工具接口.md` 缺口检查**阻断对应环节**并报转介指引。
人工供给通道：创作者自备模型资料时，逐字存档为 `91_知识库/REF_模型资料_{model}_{date}.md`
（标"人工供给，未搜索核实"），producer 只存档不核实。

## 3. 七大环节索引（任务 · 必载 · 底线）

生成/执行任何环节前，**强制读取**该行"必载"文件；禁止提前读取无关文件，但严禁该读时不读。

| 环节 | 目录 | 任务 | 必载（相对技能根目录） | 底线/一票否决 |
|---|---|---|---|---|
| 一 小说 | `00_原著与大纲/` | 原创/改编小说与大纲 | `references/qc/01_小说.md`（改编加 `references/01_剧本转化规范.md`；有 KB 时引用） | 大纲必带项目名 |
| 二 剧本 | `01_分集剧本/` | 小说→剧本 | `references/qc/02_剧本.md` + `references/01_剧本转化规范.md` | 台词逐字保真；三行正文格式 |
| 三 风格 | `02_视觉设定/` | 3 方案→定调 | `references/qc/03_美术风格.md` + `references/03_提示词工程与风格定调.md` + `knowledge/画风底词库.md` | style_anchor 原样引用不改 |
| 四 资产 | `02_视觉设定/` | 人物/道具/场景锚定 | `references/qc/04_资产.md` + `references/04_角色道具场景一致性锚定.md` + `references/11_模型特化_生图.md` | 只引用不重写；EN 行落盘；槽位预算表 |
| 五 分镜 | `03_分镜脚本/` | 拆段拆镜 | `references/qc/05_分镜.md` + `references/02_导演级视听与运镜转场.md` + `references/05_AI视频生成执行手册.md` + 模型特化 | ≥20 镜/集；单镜 ≥2s；切法列必填 |
| 六 视频提示词 | `04_视频提示词/` | 两块式手册（分镜图+视频） | `references/qc/06_视频提示词.md` + `references/06_视频提示词格式规范.md` + 模型特化（按 target_model） | 时间码从 0 起算＋自包含（双否决）；缺口检查先行 |
| 七 检查与交付 | `05_成片与交付/` | 生产前检查、交付 | `references/qc/07_交付.md` + `references/06_视频提示词格式规范.md`§七 + `references/09_指令文件与报告模板.md` + `references/10_执行与工具接口.md` | H3 项目 lint FAIL=0；红线门（方案A） |

模型路由（`target_model` 决定环节五/六追加加载）：
`seedance-2.0f / 2.5 / 2.6` → `references/12_模型特化_Seedance.md`；`minimax-h3` → `references/13_模型特化_MiniMaxH3.md`（按需 `references/h3/`）；
`agens-2.5f / agens-2.5` → `references/14_模型特化_Agens.md`；新模型 → 空号占位 `references/15_模型特化_待补充.md`（规约见 `references/10_执行与工具接口.md`§二）。生图侧 → `references/11_模型特化_生图.md`。

> **编号规约（v4.0.0 起）**：references 从 01 连续编号；**模型特化文件固定占末五位**（当前 11–15），
> 其中生图特化（11）列于其余视频特化之前；qc/、h3/、layout/ 为子目录不受编号影响。
> **速记解析（全库文件内部引用按此展开，文件名以本表与 §7 为准）**：`NN§X` →
> `references/NN_*.md` 第 X 节；`qc/NN` → `references/qc/NN_*.md`；`h3-yyy` / `checklist` 等裸名 →
> `references/h3/yyy.md`；`段落架构` → `references/layout/输出文件段落架构.md`；`knowledge/xxx` → `knowledge/xxx.md`。

**全环节通用必载（v4.2.0 起，v4.3.0 加机器门禁）**：任何 OUT_ 产物落盘前必须按
`references/layout/输出文件段落架构.md` 执行——§一通用铁律 + 对应文件类型段落骨架 +
`python scripts/check_layout.py <文件>` **FAIL=0**（§三门禁）；
项目自定义骨架须在 PROJECT.md 声明并给出 `--layout-override` JSON，否则一律按默认骨架。

### 3.1 环节门控卡（每环节固定四段：前置 / 产出 / 门禁 / 完成）

| 环节 | 前置 Preflight | 产出 OUT_ 类型 | 落盘门禁（全过才放行） | 完成后固定动作 |
|---|---|---|---|---|
| 一 | 根目录与项目已确认；KB 探测已记 | 分集大纲 | layout dagang FAIL=0 | 脚本 `--mark 一 待确认 --main-version …` → `_meta` 一行 |
| 二 | 环节一 `已确认`；`01` 已读 | 分集剧本 | layout juben FAIL=0（台词逐字保真） | 同上改 `--mark 二` |
| 三 | 环节二 `已确认`；`knowledge/画风底词库.md` 已查 | 风格定调/设定稿 | layout 自检+§三确认卡（3 方案→1 定调） | 配置卡确认 style_profile/style_key/style_anchor → `--mark 三` |
| 四 | `style_anchor` 已定；画布槽位预算已核 | 角色/场景/道具/穿搭锚定 | layout role/scene/prop/outfit FAIL=0（末章 EN 对照齐） | `--mark 四`（三/四共用 `02_` 目录） |
| 五 | 环节二、四 `已确认`；镜头数与时长已核 | 分镜脚本 | layout fenjing FAIL=0 + qc/05 评分达标 | `--mark 五` |
| 六 | 环节五 `已确认`；缺口检查过；模型特化已读 | 画布操作手册 | layout manual FAIL=0 + `06` 八段时间码自包含 + H3 项目 `h3_lint` FAIL=0 | `--mark 六` |
| 七 | 前六环 `已确认` | 交付清单（每集一份） | `check_layout.py --project-dir <根>` 全项目 FAIL=0 | 出交付清单 → `--mark 七`（创作者确认后闭环） |

**前置 Preflight 脚本门禁（开工前必跑）**：上表「前置 Preflight」不靠肉眼判断——先执行
`python scripts/project_status.py --project-dir <根> --preflight <环节>`，退出码 0 才进入生成；
退出码 4（前置环节未「已确认」）→ 直接报下方「前置未过」话术并停下。创作者明确说「跳级先出草稿」时
才加 `--creator-override`（且产物只进草稿，状态仍为「待确认」，不覆盖已确认产物）。

**统一报错话术（命中即照此格式报，不自造说法）**：
- 前置未过：`❌ 第{N}环前置未满足：第{M}环当前状态为「{状态}」（要求「已确认」）。请先完成并确认第{M}环，或明确回复「跳级预生成」。`
- layout FAIL：`❌ 段落架构/正文白名单机检未过（FAIL={n}）。未落正式版；正在按 {code} 项修正正文（过程改动已记 _meta.md），修到 FAIL=0 再交你确认。`
- 剧本混入非三行：`❌ 剧本正文含 {k} 处非三类行（解释段/状态说明/素材表），已剔除；日期与修订记录已移入 {环节号}_{项目}_meta.md。`

## 4. 配置项字段定义（唯一来源：本节；项目取值唯一载体：PROJECT.md 首节）

| 字段 | 取值 | 生效时点 | 说明 |
|---|---|---|---|
| `drama_name` / `root_path` | 文本 | 初始化 | 必填 |
| `target_platform` | 红果/抖音/快手/B站/视频号 | 初始化 | 必填 |
| `target_model` | `seedance-2.0f` / `seedance-2.5` / `seedance-2.6` / `minimax-h3` / `agens-2.5f` / `agens-2.5` / `other` | 初始化 | 必填，默认 `seedance-2.0f` 并注明 |
| `shot_duration_base` | 秒 | **派生** | 由 target_model 派生（2.0f→15 / 2.5→30 / 2.6→按 KB / h3→按节拍 4–15 / agens→按 `references/14_模型特化_Agens.md`）；覆盖需写理由 |
| `model_checkpoint` | H3 专用 | 派生 | 默认 `H3-Base-Ref2VA` |
| `style_profile` | `2d_cel` / `3d_cg` / `stop_motion` / `live_action_simulated` / `other`（族） | 环节三 | 规则路由用 |
| `style_key` | 画风条目名（`knowledge/画风底词库.md` 32 条） | 环节三 | 必填（style_profile 定族后选条目） |
| `style_anchor` | 编译后的低 token 定调词全文 | 环节三起 | 全链原样引用 |
| `aspect_ratio` | `16:9` / `9:16` | 环节三 | 默认 `9:16`；H3 全片禁混用禁 auto |
| `episode_duration` | 秒 | 环节二 | 默认 120；**高影响字段** |
| `shot_density` | `standard`(≥20 镜/集) / `high`(≥40 镜/集，即 20/分钟，真人向默认) | 环节五 | 每集镜头数下限；变化由用户补充 |
| `max_dialogue_chars` | 15 / 25 | 环节五/六 | 默认 15；真人向条目档 25 |
| `speech_rate` | 字/秒 | 二/五/六 | 默认 2–3，上限 4.5 |
| `dialogue_ratio` / `narration_mode` | 0–1 / `no_narration`(默认) `visual_lean` `standard` | 环节二 | 旁白三档见 `references/01_剧本转化规范.md` |
| `meme_density` / `system_character` | on/off | 环节二 | 默认 off |
| `reference_asset_scheme` | 编号前缀，默认 `R` | 环节四 | R# 为项目内账本主键；画布引用走 @登记名 |
| `pass_threshold` | 0–10 | 评分 | 默认 9.0（环节三 8.5） |
| `legacy_structure` | true/false | 全局 | 旧 input/output 结构标记 |
| `layout_override` | JSON 路径 / 无(默认) | 全局 | 项目自定义段落骨架映射（传给 `check_layout.py --layout-override`；只覆盖骨架，禁词门不豁免） |
| `stage_deps` | JSON 路径 / 默认线性依赖图 | 全局 | 自定义七环节 `depends_on`（传给 `project_status.py --deps`；有环即被脚本拒绝） |
| `advisor_kb_date` | 日期/无 | 初始化探测 | 见 §0.4 |

新增字段先入本表；**不得在项目文件里私自定义字段名**。配置变更一律走 `references/09_指令文件与报告模板.md` 的配置卡
（现值/影响/回溯三段），高影响字段（target_model、episode_duration、style_key、shot_density）
变更默认提示"必须重制"下游清单，用户逐项勾选后记 `_meta.md`。

## 5. 边界（操作层）

- 写入产物、`_instruction.md`、`99_Agent记录/` 属职责范围；**`91_知识库/` 与 `INDEX.md` 只读**
  （唯一写入者 advisor；人工供给通道由 producer 代存档，见 §2）。
- **正文白名单铁律（最高优先，适用大纲/剧本/视觉设定/分镜/视频提示词全部 OUT_）**：
  正文**只写** layout §二骨架章节内的核心内容；**严禁**出现任何执行过程说明——日期、
  已确认/待确认/已废弃/终版/最终版/定稿、修正/勘误/已修复、迁移说明/已对齐、
  对比结论/相比上一版/改动原因、错误日志/机检结果/自检过程、本次执行/环境限制/人工降级，
  以及尾行「变更记录见 _meta.md」指针。**全部移入同目录 `{环节号}_{项目}_meta.md`**（时间戳取系统时间）。
  豁免仅限引号内台词原话、反引号路径代码、`@` 资产登记名（如 `@xxx_定稿` 不改名）。
  落盘与交付前必过 `scripts/check_layout.py`（FAIL=0）。细则 `references/07_文件命名与归属规范.md`。
- **元数据唯一载体声明**：`OUT_` 文件**不采用 YAML frontmatter**，环节状态与主版唯一载体是
  `PROJECT.md` 环节状态表，且只能经 `scripts/project_status.py --mark` 写入（防多源写歪）。
- **依赖与并行治理（脚本驱动）**：默认按 `project_status.py` 内置 `depends_on` 推进
  （五依赖二+四、四依赖三、三依赖二等）；自定义并行声明写入配置 `stage_deps`（JSON）后，用
  `project_status.py --deps <json> --parallel-plan` 排期——脚本自动做**循环依赖检测**（有环退出码 3 拒绝）
  与 **`conflicts_with` 目录冲突拆批**（环节三/四同占 `02_视觉设定/` 自动排入不同批次防同写互踩）。
  跨集并行仅在该集上游均 `已确认` 且目录隔离时进行。
- 修改 `IN_`、已确认产物、创作者文件：先说明"改哪个/改成什么/影响哪些下游"，获许可再动。
- 批量归档（≥3 文件）先列清单确认；引用检查未过不得移动（`references/08_版本与历史归档管理.md`）。
- **进度与 standup 脚本化**：用户问「现在进度怎样 / 今天做什么 / standup / 卡在哪」→ 跑
  `project_status.py --project-dir <根>`（默认状态表+next）或加 `--standup`（已完成/进行中/阻塞点/
  昨日 meta 完成记录/最新动态），直接引用输出，不手工回忆拼凑。过程细节读 `_meta.md`。
- 工具模式（画布 CLI/Agent/MCP）：任务确认卡一次确认后自动批量执行并逐项回执；
  探测不到工具则自动降级粘贴模式（`references/06_视频提示词格式规范.md` 产物不变）。
  细则 `references/10_执行与工具接口.md`。
- 默认不读 `Archived/`；只在追溯/排查断链/核对决策演变时读，先读 `ARCHIVE_INDEX.md`。
- **技能自身文件（references/knowledge/scripts）运行期只读**，任何"更新"走 §6 对齐由用户确认。

## 6. 技能升级与项目对齐

版本变更后对已有项目做只读对齐：① 配置表核对（新增/改名/取值迁移——**旧值直接问用户选新值，不做自动映射**）
② 作废规则扫描（对照 CHANGELOG）③ 命名/归档检查 ④ 输出差异清单`文件|现状|目标|影响下游`交确认
⑤ 逐项执行，不覆盖已确认产物。**技能是最新口径，项目是当前状态**；差异可能是有意偏离。
知识库中稳定下来的模型条目（KB_/REF_）经用户确认后**人工提升**进 references 特化文件，本技能不自动回写。
版本历史唯一来源：`CHANGELOG.md`（含版本元数据节，v4.0.0 起 source.json 已废弃并入）。

## 7. 参考索引（分层）

**规范层（必载按 §3 路由；违反即返工）**——文件名即 `references/{NN}_{标题}.md`：
01 剧本转化规范 · 02 导演级视听 · 03 提示词工程 · 04 一致性锚定 · 05 AI视频生成执行手册 ·
06 视频提示词格式规范 · 07 文件命名与归属规范 · 08 版本与历史归档管理 ·
09 指令文件与报告模板 · 10 执行与工具接口（含信息字段字典 §五）。
模型特化 11–15（固定末五位，生图在前）：11 模型特化_生图 · 12 模型特化_Seedance ·
13 模型特化_MiniMaxH3 · 14 模型特化_Agens · 15 模型特化_待补充（空号占位）。

**段落架构 references/layout/（全环节必载）**：
`references/layout/输出文件段落架构.md`——通用铁律、各类 OUT_ 段落骨架、落盘与交付机检门。

**H3 细则（仅 target_model=minimax-h3）**——文件为 `references/h3/{名}.md`：
必载 3：`checklist` `h3-format` `h3-lexicon-cleanup`；
按需 8：`spatial-anchor-and-hold` `atmosphere-and-light` `camera-four-axis-h3` `dialogue-density`
`delivery` `gates` `pipeline` `acting-*`（acting-facs / acting-listen / acting-recipes）；
排障才读：`diagnose` `examples` `script-layer` `asset-layer` `h3-shot-grammar` `h3-constraints-qc`。

**资料层（按需查表，禁止整读）**——文件为 `knowledge/{名}.md`：
`画风底词库`（32 条目双版本底词）· `视听语言速查`（焦段/运镜/叙事模型/光位）·
`负面词库`（五层）· `镜头类型库`（真人机位）· `资料来源与贡献领域`（溯源档案）。

**可执行 scripts/**（Script-First，能跑脚本就不手工拼）：
- `scripts/check_layout.py`：OUT_ 段落骨架+禁词+标题/编号机检（落盘与交付硬门，`--project-dir` 批量）。
- `scripts/project_status.py`：七环节状态读取/进度/next/`--mark`（枚举硬校验+自动 .bak）+
  `--check` / `--preflight` / `--deps` / `--parallel-plan` / `--standup` 五类治理门禁。
- `scripts/h3_lint.py`：H1–H36 视频提示词机检（H3/按模型规则）。
- 测试：**改规则/脚本后必跑** `python scripts/tests/run_tests.py`（h3 29 用例）+
  `python scripts/tests/run_layout_tests.py`（layout 与状态治理 34 用例）+ 文档自洽检查
  `python scripts/tests/check_docs.py`（H 码/条目数/死链一致性）。Python 探测失败按 §0.0 人工降级。
