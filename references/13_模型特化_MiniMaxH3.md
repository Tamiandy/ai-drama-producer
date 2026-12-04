# MiniMax H3 视频生成特化规范

> 本文件是 `09_视频提示词格式规范.md` 的模型特化补充，核心约束提取自 `forest-laoli-h3 v2.1.1`。
> 通用规则（两块式结构、时间码铁律、自包含原则）见 09；本文件只写 H3 特有的格式、约束与机检。
> 适用模型：MiniMax H3（海螺 3.0 / Hailuo 3.0）
> 配置项：`target_model: minimax-h3`
> 更完整的 H3 规则见 `forest-laoli-h3 v2.1.1`（本文件是提取精要版，不替代完整包）。

---

## 一、模型定位

| 维度 | 值 |
|---|---|
| 单段时长 | **4–15 秒**（整数档：4 / 5 / 8 / 10 / 12 / 15s）超出截断或崩 |
| 参考图上限 | **≤9 张**，每张必须在 `subject_definitions` 有定义 |
| 正文语言 | **全英文**（`<d>` 内台词可含中文，`<d>` 外全英）|
| 画幅 | 推荐 `9:16`，`16:9` 实测可用；**全片一个画幅，禁 `auto`** |
| checkpoint 路由 | `H3-Base-FL2VA`（零/一/两图）→ 三字段；`H3-Base-Ref2VA`（多图参考）→ **六段式** |

---

## 二、两个 Checkpoint 与输出格式

### 2.1 路由选择

| 配置项 `model_checkpoint` | 输入图数 | 输出格式 |
|---|---|---|
| `H3-Base-FL2VA` | 0 图（T2VA）| 三字段 |
| `H3-Base-FL2VA` | 1 图首帧（I2VA）| 指令行 + 三字段 |
| `H3-Base-FL2VA` | 1 图尾帧（L2VA）| 指令行 + 三字段 |
| `H3-Base-FL2VA` | 2 图首尾帧（FL2VA）| 指令行 + 三字段 |
| `H3-Base-Ref2VA` | 多模态参考（Ref2VA）| **六段式** |

**漫剧项目推荐 `H3-Base-Ref2VA`（六段式）**：有角色三视图、场景主视角、道具图时必须用 Ref2VA。

### 2.2 三字段（`H3-Base-FL2VA`）

```
integrated_multimodal_description
overall_soundscape
non_diegetic_music
```

### 2.3 六段式（`H3-Base-Ref2VA`，顺序固定不可调换）

```
subject_definitions
summary
retention_analysis
detailed_description
overall_soundscape
non_diegetic_music
```

### 2.4 `detailed_description` 写法要点

- **全英文**
- 结构：`[Shot 1]`（无时间戳）→ 后续 `[Shot N] At MM:SS.mmm,`
- 每镜：景别 + 机位角度 + 运镜 + 画面事实
- 对白：`<d>[Chinese] 台词内容</d>`，说话人身份与语气写在 `<d>` 外
- **单镜词数：45–70 词**（>75 词警告，>100 词 FAIL，直接丢指令）
- **切镜四问**：视角/站位变 → 切；空间换 → 切；主体状态/时间跳 → 切；信息变 → 切；只是景别变化 → 不切，改运镜（`slides forward 15 cm over two seconds on a rail`）
- 切镜绑定短语（官方固定，不用其他写法）：`the camera cuts to` / `the shot cuts to` / `the shot transitions to` / `the shot changes to` / `the shot switches to`
- **运镜必须进主句**（`the camera slides forward 10 cm over two seconds`），不挂句尾当关键词

### 2.5 `overall_soundscape`

- 环境音、物理音、非语言人声（脚步、雨声、门轴、呼吸）
- **不含台词**，**不含 BGM**

### 2.6 `non_diegetic_music`

- 只放 BGM：乐器、速度、情绪、进出时机
- 无 BGM 写 `non_diegetic_music: N/A`（不写 `None.`/`无`/`-`）

### 2.7 `subject_definitions` 写法

```
<Subject 1> is the young woman in Picture 1: black shoulder-length hair, pale skin, grey linen shirt, thin silver hairpin.
```

- 只写可见外观（发式/肤色/服装/体型/标记/随身物），不写性格/心理/声纹
- **定义数 ≤9**；定义了就必须在 `detailed_description` 被引用
- **Picture 编号 = 图槽序号**，必须与实际挂图顺序完全一致

### 2.8 图槽铁律（P0-23，最高危）

**全片图槽顺序一次钉死，每段全挂、一张不换、空槽留在尾部。**

- 某段不用某图：**不能省图删槽**，必须仍然传那张图（该槽留满）
- 省图后果：后续 `Picture N` 全部错位，直接卡死或人景贴反
- 跨段同一 `Picture 3` 必须永远是同一张图

---

## 三、词根清洗（五遍，H3 最高危机制）

H3 按词根找画面，**否定词会被丢弃、词根会被渲染**。正文只能写可见事实。

**五类需清洗的词根**：

| 类型 | 示例 | 替换原则 |
|---|---|---|
| 否定词 | `no zoom` / `doesn't move` / `不要` | 删除否定，改写正向可见结果 |
| 元描述词 | `composition` / `framing` / `axis` / `frame` | 删除，改写画面事实 |
| 镜头术语 | `lens flare` / `bokeh` / `depth of field` | 删除或改写为可见光效描述 |
| 情绪结论词 | `tense` / `nervous` / `紧张` | 改写为四区肌肉（见下） |
| 声音硬根 | `her voice is hoarse` / `a sound of` | 移出正文，进 `overall_soundscape` |

**四区肌肉（情绪落地方式）**：
- 眉：`her left brow lifts two millimetres`
- 眼：`her eyes stay on his face`
- 口：`her upper lip presses flat`
- 颌：`her jaw tightens`

---

## 四、空间与站位约束

### 4.1 站位四要素

每段开头锚点卡必须包含：

```
[空间锚点]
Room: 卧室（东墙窗/北墙床/西墙门）
Positions: 角色A 画面左侧前景，角色B 画面右侧中景
Door/Window state: 西墙门 stays shut（未开门段全程）
```

### 4.2 越轴不变式（双人对话必写）

```
角色A stays camera-left; 角色B stays camera-right throughout.
```

### 4.3 防分身（P0-11，P0-23）

- 同一人物一镜内只出现一次
- 段内无走位时，依托物**严禁跳变**（Shot 1 写「在左侧书桌旁」，Shot 4 不能无走位出现在「右侧窗台旁」）
- 同框人数硬锁：**一镜最多两人**

### 4.4 门窗状态锁（P0-25）

- 未开门段所有镜行末尾：`the closed door stays shut`
- 有门状态变化的段：`retention_analysis` 里标 `partially_preserved`，不要死锁 `fully_preserved`

---

## 五、画外声隔离（P0-24，P0-22）

**画外声源动作（如门外敲门）严禁写进正文**，只能进 `overall_soundscape`：

```
# 错误
[Shot 1] Someone knocks three times on the far side of the door.

# 正确
# detailed_description 正文：写门内主角被迫反应（抬头、看向门方向）
# overall_soundscape：three knocks on the steel door, muffled through the frame.
```

**画外音台词公式（官方固定，不可改写）**：
```
<Subject 1> says in an off-screen voiceover: <d>[Chinese] 台词</d>, lips remain completely closed.
```

缺 `lips remain completely closed` 会导致画内角色张嘴。

---

## 六、高危禁区（P0-13，P0-25，P0-33）

| 禁止动作 | 后果 | 替代写法 |
|---|---|---|
| `steps out through the door` / 穿过门洞 | 人物 alpha 半透明融化蒸发 | 写「停在门内扶门」或「门自己关上，人不入画」 |
| `crouches on his heels`（全蹲） + 窄缝穿物 | 渲染卡死 76% 或成片冻帧 | 改为「单膝跪」或「弯腰（半蹲）」 |
| 段内同一人物同框两次 | 一左一右两个相同人物 | 段内不重复同一人物；走位必须写依托物 |

---

## 七、段末定格句（P0-18）

每段最后一镜必须有 1 秒定格：

```
the shot holds on her frozen expression for one second.
```

缺定格句导致尾帧截不出、段缝跳帧。

---

## 八、09 通用格式的映射与差异

| 09 通用 | H3 模式调整 |
|---|---|
| 视频提示词八段顺序 | 改为六段式字段（subject_definitions / summary / retention_analysis / detailed_description / overall_soundscape / non_diegetic_music），顺序固定 |
| 分镜图提示词（两块式第一块） | 保留，用于生成首帧参考图（Ref2VA 图槽里挂的就是这些图） |
| 时间码从 0 起算 | H3 段内不用秒数，用镜号 `[Shot 1]` / `[Shot N] At MM:SS.mmm` |
| 自包含原则 | 完全保留，每段必须可单独投喂 |
| 参考资产写法 | 改为 `Picture N`（图槽编号），格式：`<Subject N> is ... in Picture N` |

---

## 九、H1–H36 机检核心条目（必查项）

| 组 | 条目 | 级别 | 要点 |
|---|---|---|---|
| H1 | 字段完整与六段顺序 | FAIL | 六段缺一或错序即失败 |
| H3 | 时长 4–15s | FAIL | 超出截断或崩 |
| H4 | 正文全英文 | FAIL | `<d>` 外有中文即 FAIL |
| H5 | 参考图 ≤9 张 | FAIL | 超出静默丢弃 |
| H9 | 画外音公式 + 闭口证据 | FAIL | 缺 `lips remain completely closed` |
| H13 | 词根清洗 | FAIL | 否定词/元描述词/声音硬根残留 |
| H14 | 画幅全片一致 | FAIL | `auto` 或段间混用画幅 |
| H23 | 单镜 ≤100 词 | FAIL | 超 100 词丢指令 |
| H27 | 末镜定格 | WARN | 缺定格句尾帧截不出 |
| H29 | 禁穿门 | WARN | 穿门融化 |
| H30 | 同框防分身 | WARN | 同框最多两人 |
| H31 | 门窗状态锁 + 画外敲门 | WARN | 画外动作污染正文 |
| H33 | 物理死锁禁区 | WARN | 全蹲 + 窄缝卡死 76% |
| H34 | 跨段图槽一致性 | FAIL | 某段省图导致槽位错位 |
| H35 | 氛围层缺失 | WARN | 光位/空气介质/前景景深缺两类以上 |
| H36 | 图槽越界 | FAIL | 正文 `Picture N` 超出实际传图数 |

**机检命令（本地部署 `forest-laoli-h3`）**：
```bash
python scripts/h3_lint.py 稿子.md --duration 12
python scripts/h3_lint.py 稿子.md --duration 12 --aspect 16:9
python scripts/h3_lint.py 清单.json --json
```

---

## 十、生成前自检（MiniMaxH3 专项）

- [ ] checkpoint 已选：`model_checkpoint: H3-Base-Ref2VA`（有参考图）或 `H3-Base-FL2VA`
- [ ] 六段字段完整，顺序正确
- [ ] 正文（`<d>` 外）全英文
- [ ] 参考图 ≤9 张，每张在 `subject_definitions` 有定义
- [ ] 图槽全片顺序固定，每段全挂，无省图
- [ ] 单镜词数 45–70（≤100 为底线）
- [ ] 五遍词根清洗完成（否定/元描述/镜头术语/情绪结论/声音硬根）
- [ ] 画外声源动作只在 `overall_soundscape`，正文无画外动作
- [ ] 画外台词带 `lips remain completely closed`
- [ ] 双人对话写越轴不变式
- [ ] 段末有 1 秒定格句
- [ ] 未开门段所有镜行末尾：`the closed door stays shut`
- [ ] 画幅全片一致，不写 `auto`
- [ ] `non_diegetic_music` 无 BGM 写 `N/A`
- [ ] 氛围层六件套：光位 + 光质 + 色温 + 空气介质 + 前景景深 + 情绪定义

> 格式层自检（两块式、时间码、自包含）见 `09_视频提示词格式规范.md` 第七节。
> 更完整的 H3 规则与 29 个用例见 `forest-laoli-h3 v2.1.1`。
