# 模型特化_Agens（video 2.5 Flash / 2.5 · 槽位文件）

> 本文件是 `06` 的模型特化补充，适用 `target_model: agens-2.5f / agens-2.5`。
> 首版为**骨架**：全部字段 `待补充`，由 advisor〈模型说明文档〉采集经用户确认后填充，
> 或人工供给（`REF_模型资料_agens_{date}.md`）按 10 缺口协议顶槽。
> 在核心字段（segment_duration / ref_image_max / cut_phrase_table / body_lang）补齐前，
> **环节六对本模型阻断**（10§三.3），不得凭通用层猜测生成投喂稿。

## 一、模型定位（待补充）

| 字段 | Agens video 2.5 Flash | Agens video 2.5 | 状态 |
|---|---|---|---|
| segment_duration | 待补充 | 待补充 | ← advisor |
| ref_image_max / 参考形态 | 待补充 | 待补充 | ← advisor |
| body_lang | 待补充 | 待补充 | ← advisor |
| cut_phrase_table | 待补充 | 待补充 | ← advisor |
| token_budget | 待补充 | 待补充 | ← advisor |
| audio_mode | 待补充 | 待补充 | ← advisor |
| edit_mode_risk | 待补充 | 待补充 | ← advisor |

## 二、已知来源（固定采集路径）

- **Pavo（app.pavo-ai.cn）与 Agens 同源（用户确认，2026-12-23）**：Pavo CLI 包（cos-aigc-default.agnes-ai.cn，
  10§四.5 安装路径）内 SKILL/文档即该模型的"接入即得"权威来源，优先从中顶槽；
- 其余字段（版本差异、政策红线类）走搜索引擎定位官方说明+双源交叉（10§三），单源标 `待核实`。

## 三、通用层兜底（字段空缺期间已核实部分的替代策略）

- 格式层继续执行 09（两块式/八段/时间码/自包含）；
- 切镜表述：词表未建 → 按 06 禁止项现行版（无切镜词、新块+时间码）并在手册 `_meta.md` 记
  "cut_phrase_table 缺失，采用保守表述"；
- 台词/口型/风格引用按 05 通用层。
