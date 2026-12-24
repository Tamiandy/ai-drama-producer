# ai-drama-producer

> AI 漫剧项目制片与流程管理技能包（遵循 Agent Skills / agentskills.io 规范，适配 Chatbox 工作模式与 Claude Code 等宿主）

**本仓库为正式版本分发源（含 Releases）**；私有集合库仅作本地备份。

## 📦 版本信息

- 版本：**4.5.1**
- 更新日期：2026-12-24
- 变更记录：[CHANGELOG.md](./CHANGELOG.md)
- 来源追踪：`SKILL.md` frontmatter `source` 字段（旧 `source.json` 已废弃并入 CHANGELOG）

## 功能概览

- **七环节制片流程管理**：项目文件树管理（`00_原著与大纲` – `05_成片与交付` 按项目子目录隔离）、环节状态追踪（唯一四态枚举：`⏸ 待开始 / 🔄 进行中 / 🟡 待确认 / ✅ 已确认`，`PROJECT.md` 唯一状态载体）
- **全流程产物生成**：大纲、分集剧本（三行正文锁，台词逐字保真）、风格定调、角色/场景/道具/穿搭锚定、分镜脚本、两块式画布操作手册（分镜图 + 视频提示词）、交付清单
- **输出段落架构统一**：`references/layout/输出文件段落架构.md` 定义各产物段落骨架，配 `scripts/check_layout.py` 机器门禁（`FAIL=0` 才准落正式版与交付）
- **正文白名单（零过程说明）**：成品正文严禁混入日期、确认/废弃状态、终版/修正/勘误、迁移说明、对比结论、错误日志、执行环境说明等过程文字（连尾行 `_meta` 指针也不写），一律归入 `_meta.md`；引号内台词与资产登记名自动豁免不误伤
- **CCPM 式状态与依赖治理**：`scripts/project_status.py` 提供 Script-First 状态读写（写前自动 `.bak` 备份）、`--preflight` 前置门禁、`--deps` 依赖图与循环检测、`--parallel-plan` 无冲突并行拆批、`--standup` 与 `--check`
- **多模型特化**：`seedance-2.0f / 2.5 / 2.6`、`minimax-h3`（H3 细则与 `h3_lint.py` H1–H36 机检已内化进本仓）、`agens-2.5f / 2.5`、生图特化；新模型提供 `15` 空号占位规约（Wan 已移出特化支持）
- **宿主与运行环境友好**：运行期不联网；平台政策/题材热度/模型手册等时效情报由前置可选技能 `ai-drama-advisor` 供给（不配 advisor 也可跑基础流程）。无 Python 环境时提供人工降级检查协议

## 🚀 快速开始（安装）

```bash
# 克隆仓库（仓库根目录即技能本体目录）
git clone https://github.com/Tamiandy/ai-drama-producer.git

# Chatbox 手动安装（Windows，复制到 Chatbox skills 目录并命名为 ai-drama-producer）
xcopy /E /I ai-drama-producer "%APPDATA%\xyz.chatboxapp.app\skills\ai-drama-producer\"

# Chatbox 手动安装（macOS）
# cp -r ai-drama-producer ~/Library/Application\ Support/xyz.chatboxapp.app/skills/ai-drama-producer/

# 也兼容 Claude Code 技能目录（~/.claude/skills/ai-drama-producer）
```

**方式二：Chatbox 技能管理界面安装**
1. 打开 Chatbox → 工作模式 → 技能管理
2. 选择从 GitHub 添加技能，填入：`https://github.com/Tamiandy/ai-drama-producer`（选择仓库根目录 SKILL.md）

**触发**：重启 Chatbox 后，在工作模式用 `/ai-drama-producer`，或直接说「帮我跑某某项目的剧本/分镜/提示词」「查一下项目进度」。

> 建议将项目根目录加入 Chatbox「工作目录」白名单（工作模式面板 → 扩展 → 工作目录），避免频繁授权弹窗。

## 📚 详细文档

- [技能入口 SKILL.md](./SKILL.md)
- [输出文件段落架构规范](./references/layout/输出文件段落架构.md)
- [剧本转化规范（三行正文锁）](./references/01_剧本转化规范.md)
- [视频提示词格式规范（两块式八段）](./references/06_视频提示词格式规范.md)
- 评分体系：[qc/00 评分总则与报告格式](./references/qc/00_评分总则与报告格式.md)（`references/qc/01` – `07` 对应七环节）
- 模型特化：
  - [11 生图特化](./references/11_模型特化_生图.md)
  - [12 Seedance 特化](./references/12_模型特化_Seedance.md)
  - [13 MiniMax H3 特化](./references/13_模型特化_MiniMaxH3.md)
  - [14 Agens 特化](./references/14_模型特化_Agens.md)

## 🧪 脚本与自检

本技能自包含运行所需的规范、知识库与脚本，无需额外拉取外部技能仓库：

| 脚本 | 作用 |
|---|---|
| `scripts/check_layout.py` | OUT_ 段落骨架、标题版本一致性、章节编号、正文过程词禁词（M01–M09）机检 |
| `scripts/h3_lint.py` | H1–H36 视频提示词机检 |
| `scripts/project_status.py` | 状态/进度/next/standup/preflight/依赖并行治理唯一脚本入口 |

修改规则或脚本后运行回归测试：

```bash
python scripts/tests/run_tests.py          # H3 机检 29 用例基线
python scripts/tests/run_layout_tests.py   # 段落架构与状态治理 34 用例
python scripts/tests/check_docs.py         # 文档自洽与死链检查
```

## 🛠️ 依赖与来源说明

- **H3 细则来源**：本技能 `references/h3/` 与 `scripts/h3_lint.py` 的核心约束提取自 [forest-laoli-h3](https://github.com/lixiaoxiao9888-create/forest-laoli-h3)，已完整内化进本仓库（许可证见 `scripts/H3_LICENSE`），运行期不依赖外部仓库。
- **前置情报（可选）**：[ai-drama-advisor](https://github.com/Tamiandy/ai-drama-advisor) 负责平台政策、市场题材、模型手册等时效情报采集，producer 运行期只读其落盘的 `91_知识库/`。

---

## 📄 许可

本仓库技能包仅供个人学习与非商业使用。

---

## 📮 联系

- GitHub: [@Tamiandy](https://github.com/Tamiandy)
- 邮箱: 2030873943@qq.com
