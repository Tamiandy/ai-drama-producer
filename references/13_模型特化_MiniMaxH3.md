# MiniMax H3 模型特化（索引 + 硬规速查页）

> 本文件是 `06` 的模型特化补充，适用 `target_model: minimax-h3`（checkpoint：`H3-Base-FL2VA` / `H3-Base-Ref2VA`）。
> **细则已内化**：深度规则在 `references/h3/`（20 份原文，加载分层见 §五），机检脚本在 `scripts/h3_lint.py`。
> 与 06_视频提示词格式规范冲突时本文件优先（06§八）。设计前提：H3 吃图不吃复杂文字／按词找画面（否定词被丢弃、词根被渲染）／
> 抽象词=通用滤镜／正文必须英文（仅 `<d>` 台词保留中文）／单段 4–15s 独立生成零记忆／门窗-画外动作-坐标必须显式锁死。

## 一、出稿硬规 20 条（速查，细则出处见 h3/）

1. 单段 4–15s，与 `duration_seconds` 一致。
2. Ref2VA：图≤9、视频≤3（每段2–15s总≤15s）、音频≤3（必须挂图/视频）、总数≤12；**全片图槽一次钉死、每段全挂不省图**（省中间图→后续 Picture N 全部错位）。
3. 正文英文；`<d>[Chinese] …</d>` 语言标签必带。
4. 词根零容忍：分号后禁否定/镜头术语/抽象评价/心理动词/比喻/声音词（h3-lexicon-cleanup）。
5. 镜行两区：分号前 景别·机位·运镜；分号后 只写可见状态与动作。
6. 首镜无时间戳；后续 `[Shot N] At 00:04.000,` 严格递增且<段时长。
7. 切镜只用官方短语：`the camera cuts to / the shot cuts to / transitions to / changes to / switches to`。
8. 越轴只写正向不变式，不写 line/axis/frame：`The camera stays on the same side of them throughout; she is on the left…`
9. `[Shot 1]` 必有一个具名主体；禁"X与Y同框"并列；禁悬空代词。
10. 画外声固定公式 `says in an off-screen voiceover: <d>[Chinese]…</d> while lips remain completely closed`；整段不入画角色**不写 `<Subject N>` 标签**（会画进屋里）。
11. 同性别多说话人声学反差锁（音高/音质/语速反写），做不到拆段（H26）。
12. 情绪落成四区肌肉（眉/眼/口/颌可见动作+计数），禁结论词（h3 acting-facs）。
13. 运镜带物理刻度+文戏收敛：推拉给距离+时长+轨道；禁升格/Hit-Stop/急速变焦/摇臂等；对话段固定机位主力、15s 段最多 1–2 镜微推。
14. 道具首现必写支撑面（H22 接地）。
15. 段首复述同一张空间锚点卡（只列资产图真实存在的单数家具，禁 wall of/rows of，H28）；每镜末正向维持句（H24）；末镜 1 秒定格句（H27）。
16. 一镜一个主角动作+正文 ≤70 词（>75 WARN，>100 FAIL，H23/H25）。
17. 门窗状态锁：人绝不穿过门/窗洞（alpha 融化，H29）；未开门段全程 `stays shut`；段末有开关门→场景标 `partially_preserved` 且段首锚点只锁墙面家具（H31 防双扇门分裂）。
18. 同框硬锁：一镜最多两人，第二人禁旁观动词（H30）；段内无走位依托物禁跳变（H32 防分身）。
19. 画外声源动作隔离：门外敲门等严禁写进正文，正文只写可见受迫结果，声音归 soundscape（H31）。
20. 三层分工：**外形锁图、空间锁位、氛围靠写**（09 三区原则的 H3 实证版）；段首氛围六件套（光源方向/光质/介质/色板/前景/高光，最少①③⑤）在 `[Shot 1]` 前，顺序 风格→光位→空气→空间锚点；空词（atmospheric/moody/cinematic/volumetric…）必删（H35）。

## 二、格式映射（09 八段 → H3）

- 投喂稿两型：**三字段**（T2VA/I2VA/FL2VA/L2VA：integrated_multimodal_description / overall_soundscape /
  non_diegetic_music）；**六段式**（Ref2VA：subject_definitions / summary / retention_analysis /
  detailed_description / overall_soundscape / non_diegetic_music，顺序固定）。
- 06 的 @登记名 → H3 `<Subject N>`/`<Picture N>` 槽表：在 `OUT_…_H3图槽表.md` 维护
  `@登记名 ↔ 槽号 ↔ 文件`；正文只用槽标签。**锚定词一律取 05 `EN:` 落盘行，禁止现场翻译（R16）**。
- 09 时间码 → `[Shot N] At mm:ss.mmm`；首镜无时间戳。
- 09 段长派生：按情绪节拍 4–15s（非固定 15/30）。

## 三、G0 六项锁（投 H3 项目开工前）

A 模式(T2VA/I2VA/L2VA/FL2VA/Ref2VA 默认 Ref2VA)｜B 时长档(4/5/8/10/12/15)｜C 画风基底
(BASE_LIVE/ANIME/2D/INK，未定不动手)｜D 资产形态(M1 文字/M2 锁图)｜E 段缝(尾帧锚/换机位硬切/空镜——即 09 段缝切法)｜
F 空间锚点卡(家具清单+座位站位+三方位+门窗初态，未钉不动手)。
画幅：推荐 9:16，16:9 实测可用；**全片一个画幅、禁 auto、画幅不进正文只进载荷 aspect_ratio**。

## 四、机检（H1–H36 · 环节七门）

```bash
python scripts/h3_lint.py 稿.md --duration 12            # 单段/多段合稿自动切段
python scripts/h3_lint.py 稿.md --duration 12 --aspect 16:9
python scripts/h3_lint.py 清单.json --json               # 清单模式，图槽越界 H36
```
FAIL 必须清零；WARN 逐条处置记 `_meta.md`。无 python 环境→13 速查表人工对照+标"未经机检"（10/qc07）。

| 码 | 检查 | 码 | 检查 |
|---|---|---|---|
| H1–H3 字段集/六段序；时间戳递增<时长；4–15s | FAIL | H20–H22 台词密度65–98%；回合制换嘴；道具接地 | WARN |
| H4–H7 全英+`<d>`标签；定义≤9先定后引；保留度合法；(Sx)序 | FAIL/WARN | H23–H25 词数>75WARN>100FAIL；维持句；单镜过薄<35词 | FAIL/WARN |
| H8–H12 栏名【】/@/坐标FAIL；画外声公式；声音分层；首现语气；首镜具名 | FAIL/WARN | H26–H28 同性别声反差；定格句；尺度膨胀 | WARN |
| H13–H14 词根清洗；画幅全片一致 | FAIL/WARN | H29–H31 穿门融化；同框分身；门窗锁+画外敲门污染 | WARN |
| H15–H19 推拉刻度；禁用运镜；运镜×景别矛盾；连续同运镜；位移+变焦同镜 | FAIL/WARN | H32–H33 依托物跳变；高危死锁(全蹲+窄缝穿物) | WARN |
| H34 跨段图槽类型错位 | FAIL | H35 氛围层缺失(光位/介质/前景缺2类) | WARN |
| H36 图槽越界(正文最大 N > images 数) | FAIL | — 全表细则 → `references/h3/h3-constraints-qc.md` | |

## 五、references/h3/ 加载协议（按需，禁止整读）

| 层 | 文件 | 何时 |
|---|---|---|
| **必载** | checklist.md（62 项出稿清单）/ h3-format.md（三字段六段式规格）/ h3-lexicon-cleanup.md（词根清洗） | 每次出 H3 稿 |
| 按需 | spatial-anchor-and-hold（站位/门窗/分身）· atmosphere-and-light（氛围六件套）· camera-four-axis-h3 · dialogue-density · delivery（剥壳投喂包）· gates（P0/P1/P2）· pipeline · acting-facs/recipes/listen | 对应症状/阶段 |
| 排障才读 | diagnose.md（D01–D50+卡死四维排查）· examples · script-layer · asset-layer · h3-shot-grammar · h3-constraints-qc | 片子崩/卡/核对 |

> 上游包 `forest-laoli-h3@2.1.1` 已整包内化（见 CHANGELOG v4.0.0"版本元数据"与 `h3/UPSTREAM_CHANGELOG.md`）。
> 改本文件/投喂稿后必跑 `python scripts/tests/run_tests.py`（29 用例回归）与 `python scripts/tests/check_docs.py`（已适配 h3/ 布局，可直接运行）。

## 六、producer 11 字段字典汇总（供 `10` §三缺口检查直读；值均出自本文件与 h3/ 已核实细则）

| 字段 | 已核实值（Ref2VA 主模式，其它模式注差异） |
|---|---|
| `segment_duration` | **4–15s**（可选档 4/5/8/10/12/15，与 `duration_seconds` 一致；按情绪节拍 4–15s） |
| `ref_image_max` | **≤9 张**（Ref2VA；全片图槽一次钉死，每段全挂不省图） |
| `ref_video_max` | **≤3 段**（Ref2VA；每段 2–15s 且总时长 ≤15s） |
| `ref_audio_max` | **≤3 段**（Ref2VA；音频参考必须搭配挂图/视频） |
| `ref_total_max` | **≤12 项**（Ref2VA 合计上限） |
| `cut_phrase_table` | `the camera cuts to` / `the shot cuts to` / `transitions to` / `changes to` / `switches to`（仅此 5 个官方短语；首镜无时间戳，后续 `[Shot N] At mm:ss.mmm` 严格递增且 < 段时长） |
| `token_budget` | 单镜正文 **≤70 词**（>75 WARN、>100 FAIL，H23–H25）；台词密度按 H20–H21 规则（细则 `h3/dialogue-density`） |
| `body_lang` | **英文正文**（仅 `<d>[Chinese] …</d>` 内台词保留中文，语言标签 `[Chinese]` 必带） |
| `audio_mode` | 音画分离三/六字段：台词在 detailed_description 的 `<d>`；环境/动作声归 `overall_soundscape`；BGM 归 `non_diegetic_music`；画外音固定公式见 §一.10 |
| `first_last_frame` | 支持首帧/首尾帧相关模式（checkpoint `H3-Base-FL2VA`、模式 `FL2VA` / `L2VA`；具体提交槽位以平台接口为准） |
| `edit_mode_risk` | 吃图不吃复杂否定（否定词被丢弃、词根被渲染→禁负面词）；图槽顺序全局固定（省图错位 H34/越界 H36）；穿门融化（H29）；一镜一人最多两人同框（H30）；参考继承非像素锁定 |
